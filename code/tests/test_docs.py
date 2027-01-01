"""Kiểm tra tài liệu VAM bằng thư viện chuẩn Python. Không chạy máy chủ."""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
QA = DOCS / "09_QA"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def document(number):
    path, = DOCS.glob(f"*/{number:02}_*.md")
    return read(path)


def examples(number, language="json"):
    return re.findall(r"^```" + language + r"\n(.*?)\n```", document(number), re.M | re.S)


def cases():
    blocks = re.split(r"^### (?=TC-)", document(22), flags=re.M)[1:]
    for block in blocks:
        code, requirements, level = block.splitlines()[0].split(" · ")[:3]
        criteria, = re.findall(r"^\*\*Đạt khi\*\* — (.+)$", block, re.M)
        criteria = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", criteria)
        yield code, requirements, level[-1], criteria.replace("`", "")


class DocumentationTests(unittest.TestCase):
    def test_index_and_local_links(self):
        self.assertEqual(len(list(DOCS.glob("*/[0-9][0-9]_*.md"))), 26)
        for i in range(1, 27):
            self.assertTrue(document(i).startswith(f"# {i:02} "), i)
        for page in [ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "code/README.md", ROOT / "code/tests/api/README.md", ROOT / "code/vam/README.md", *DOCS.rglob("*.md")]:
            body = read(page)
            self.assertEqual(body.count("```") % 2, 0, page)
            for link in re.findall(r"\]\(([^)]+)\)", re.sub(r"`[^`\n]*`", "", body)):
                if link.startswith(("http:", "https:", "mailto:")):
                    continue
                name, _, anchor = link.partition("#")
                target = page.parent / name if name else page
                self.assertTrue(target.exists(), (page, link))
                if anchor.startswith("tc-") or anchor == "xe-17":
                    self.assertIn(f'id="{anchor}"', read(target), (page, link))

    def test_xtreme1_integration_references(self):
        for term in ("frontend/main", "frontend/image-tool", "frontend/pc-tool", "Spring Boot", "MySQL"):
            self.assertIn(term, document(5))
        self.assertIn("/api/annotate/data/save", document(6))
        self.assertIn("/api/vam/v1/tasks/12/annotations", document(8))
        self.assertIn("/vam/v1/tasks/12/annotations", document(8))
        self.assertIn("a18", document(22).split("### TC-11")[1].split("### TC-12")[0])
        self.assertTrue((DOCS / "04_Frontend_2D/mockup/VAM_mockup.html").is_file())

    def test_requirements_in_both_directions(self):
        mapping = {}
        for line in document(3).splitlines():
            if line.startswith(("| FR-", "| NFR-")):
                key = line.split("|")[1].strip()
                self.assertNotIn(key, mapping)
                links = re.findall(r"\[(TC-\d+[AB]?)\]\([^)]*#(tc-\d+[ab]?)\)", line)
                # FR-17 tổng hợp kết quả của 15 yêu cầu con, không chấm lặp.
                if key == "FR-17":
                    self.assertIn("FR-23 đến FR-33 và FR-35 đến FR-38", line)
                else:
                    self.assertTrue(links, key)
                for code, anchor in links:
                    self.assertEqual(code.lower(), anchor)
                mapping[key] = {code for code, _ in links}
        self.assertEqual(len(mapping), 52)
        for i in [*range(23, 34), *range(35, 39)]:
            self.assertTrue(mapping[f"FR-{i}"])
        self.assertEqual(set.union(*mapping.values()), {code for code, *_ in cases()})
        for code, refs, *_ in cases():
            actual = {ref for ref, linked in mapping.items() if code in linked}
            self.assertEqual(set(refs.split(", ")), actual, code)

    def test_release_counts_and_form(self):
        rows = list(cases())
        self.assertEqual(len(rows), 50)
        self.assertEqual(len({r[0] for r in rows}), 50)
        self.assertEqual(sum(r[2] == "A" for r in rows), 42)
        first = {r[0] for r in rows if int(r[0][3:5]) <= 20}
        self.assertEqual(first, {f"TC-{i:02}" for i in range(1, 21) if i != 18} | {"TC-18A", "TC-18B"})
        with (QA / "Mau_nghiem_thu.csv").open(encoding="utf-8-sig", newline="") as file:
            form = list(csv.DictReader(file))
        self.assertEqual(len(form), len(rows))
        for row, (code, refs, level, criteria) in zip(form, rows):
            self.assertIn(level, ("A", "B"))
            if code in first:
                self.assertEqual(level, "A")
            self.assertEqual(row["Mốc đầu tiên"], "v0.5" if code in first else "v1.0")
            self.assertEqual(row["Mã ca"], code)
            self.assertEqual(row["Mức"], level, code)
            self.assertEqual(row["Yêu cầu"], refs, code)
            self.assertEqual(row["Tiêu chí đạt"], criteria, code)
            self.assertEqual(row["Kết quả"], "Chưa chạy", code)

    def test_manifest_and_tracks(self):
        tasks = json.loads(examples(9)[0])["tasks"]
        labels = [json.loads(x) for x in examples(9, "jsonl")[0].splitlines()]
        self.assertEqual([t["task"] for t in tasks], [12, 13, 14, 15, 16])
        self.assertEqual(len(labels), len(tasks))
        for task, label in zip(tasks, labels):
            self.assertEqual((task["task"], task["kind"]), (label["task"], label["kind"]))
            if label["kind"] not in ("box2d", "box3d"):
                continue
            self.assertEqual(task["box_mode"], "manual")
            self.assertEqual(label["data"]["excluded_frames"], [])
            keys = label["data"]["keyframes"]
            self.assertEqual([(k["frame"], k["occluded"], k["outside"]) for k in keys],
                             [(40, False, False), (42, True, False), (43, False, True)])
            for k in keys:
                self.assertTrue(task["first_idx"] <= k["frame"] <= task["last_idx"])
                if not k["outside"] and label["kind"] == "box3d":
                    self.assertEqual(len(k["rotation"]), 4)
                    self.assertAlmostEqual(sum(x*x for x in k["rotation"]), 1)
        start, end, _ = labels[0]["data"]["keyframes"]
        for fraction, expected in [(0.5, 98), (0.25, 97)]:
            self.assertEqual(start["x"] + fraction * (end["x"] - start["x"]), expected)

    def test_create_examples_and_lane_changes(self):
        samples = [json.loads(x) for x in examples(8)]
        requests = {x["client_op"]: x for x in samples if "ops" in x}
        self.assertEqual(len(requests), sum("ops" in x for x in samples))
        labels = [json.loads(x) for x in examples(9, "jsonl")[0].splitlines()]
        upload, = [x for x in samples if "upload_id" in x]
        classes, = [x["classes"] for x in samples if "classes" in x]
        for label in labels[1:]:
            request = requests[f"create-{label['task']}"]
            obj = request["ops"][0]
            self.assertEqual((obj["op"], obj["base_rev"]), ("create", 0))
            for key in ("kind", "class", "id", "source"):
                self.assertEqual(obj[key], label[key])
            self.assertTrue(any(c["key"] == obj["class"] and obj["kind"] in c["kinds"] for c in classes))
            if obj["kind"] == "mask2d":
                for key in ("width", "height", "upload_id"):
                    self.assertEqual(obj["data"][key], upload[key])
            elif obj["kind"] != "lane":
                self.assertEqual(obj["data"], label["data"])
        boundary, = [json.loads(x) for x in examples(9) if json.loads(x).get("kind") == "boundary"]
        lane, marking = requests["create-16"]["ops"]
        self.assertEqual(lane["data"]["boundaries"][0]["boundary_id"], boundary["id"])
        self.assertEqual(marking["id"], boundary["id"])
        self.assertEqual(marking["data"], boundary["data"])
        result, = [x for x in samples if x.get("client_op") == "op-901" and "changed" in x]
        self.assertEqual(requests["op-901"]["task_rev"] + 1, result["task_rev"])
        self.assertEqual({x["id"]: x["rev"] for x in result["changed"]}, {"A": 2, "B": 2, "C": 2})
        self.assertEqual([x["id"] for x in result["changed"] if x.get("deleted")], ["B"])

    def test_api_revision_chain(self):
        label = json.loads(examples(9, "jsonl")[0].splitlines()[0])
        samples = [json.loads(x) for x in examples(8)]
        requests = {x["client_op"]: x for x in samples if "ops" in x}
        responses = {x["client_op"]: x for x in samples if "changed" in x}
        patch, saved = requests["op-812"], responses["op-812"]
        delete, deleted = requests["op-813"], responses["op-813"]
        envelopes = {x["code"]: x for x in samples if "code" in x}
        self.assertEqual(envelopes["OK"]["data"], saved)
        error = envelopes["STALE_REV"]
        self.assertEqual(error["data"]["current_rev"], saved["task_rev"])
        self.assertEqual(error["data"]["label_id"], label["id"])
        self.assertTrue(error["message"] and error["data"]["request_id"])
        op = patch["ops"][0]
        self.assertEqual(op["data"]["keyframes"][0], label["data"]["keyframes"][1])
        self.assertEqual(op["base_rev"] + 1, label["rev"])
        self.assertEqual(saved["changed"][0]["rev"], label["rev"])
        self.assertEqual(patch["task_rev"] + 1, saved["task_rev"])
        self.assertEqual(delete["task_rev"], saved["task_rev"])
        removal = delete["ops"][0]
        self.assertEqual((removal["scope"], removal["frame"]), ("frame", 41))
        self.assertEqual(removal["base_rev"], label["rev"])
        self.assertEqual(deleted["changed"][0]["excluded_frames"], [41])
        self.assertEqual(deleted["changed"][0]["rev"], label["rev"] + 1)
        self.assertEqual(deleted["task_rev"], delete["task_rev"] + 1)
        self.assertNotEqual(delete["client_op"], patch["client_op"])


if __name__ == "__main__":
    unittest.main()
