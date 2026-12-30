"""Kiểm tra nguồn VAM sau khi nhập, không cần khởi động dịch vụ."""
import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "vam"
FRONT = APP / "frontend"


def read(file):
    return file.read_text(encoding="utf-8")


class VamSourceTests(unittest.TestCase):
    def test_layout_and_build(self):
        self.assertFalse((APP / ".git").exists())
        self.assertTrue((APP / "LICENSE.txt").is_file())
        compose = read(APP / "docker-compose.yml")
        self.assertIn("name: vam\n", compose)
        for service in ("frontend", "backend"):
            self.assertTrue((APP / service / "Dockerfile").is_file())
            self.assertIn(f"image: vam-{service}:dev\n    build: ./{service}", compose)
        pom = ET.parse(APP / "backend/pom.xml")
        self.assertEqual(pom.findtext("{*}artifactId"), "vam-backend")

    def test_brand_and_packages(self):
        for name in ("main", "image-tool", "pc-tool", "text-tool"):
            with self.subTest(name=name):
                folder = FRONT / name
                html = read(folder / "index.html")
                self.assertRegex(html, r"<title>[^<]*VAM</title>")
                self.assertIn('href="/vam.svg"', html)
                ET.parse(folder / "public/vam.svg")
                package = json.loads(read(folder / "package.json"))
                lock = json.loads(read(folder / "package-lock.json"))
                self.assertEqual(package["name"], "vam-" + name)
                self.assertEqual(package["name"], lock["name"])
                self.assertEqual(package["name"], lock["packages"][""]["name"])
        ET.parse(FRONT / "main/src/assets/images/vam.svg")
        self.assertIn("VITE_GLOB_APP_TITLE = VAM", read(FRONT / "main/.env"))

    def test_format_identifiers(self):
        components = FRONT / "main/src/views/datasets/datasetContent/components"
        for rel in ("ExportModal.vue", "upload/UploadContent.vue"):
            values = re.findall(r"value:\s*'([^']+)'", read(components / rel))
            self.assertIn("XTREME1", values)
            self.assertNotIn("VAM", values)
