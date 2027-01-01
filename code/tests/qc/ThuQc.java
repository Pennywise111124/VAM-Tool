package ai.basic.x1.usecase.vam;

import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.File;
import java.util.*;
import java.util.stream.Collectors;

/**
 * TC-25: cài lỗi có vị trí đã biết vào hộp Waymo rồi đếm QC bắt được, bỏ sót và báo nhầm. Cách chạy ở README.md cùng thư mục.
 * Tham số: số lỗi mỗi loại, rồi từng đường dẫn doan.json. Kết quả in ra chỉ có số đếm.
 */
public class ThuQc {
    static final Map<Integer, String> TYPES = Map.of(1, "vehicle", 2, "pedestrian", 3, "sign", 4, "cyclist");
    static final VamInterpolation.Timeline time = new VamInterpolation.Timeline();
    static int last;

    @SuppressWarnings("unchecked")
    public static void main(String[] args) throws Exception {
        int wanted = Integer.parseInt(args[0]);
        if (wanted < 1 || args.length < 2) throw new IllegalArgumentException("Cần số lỗi mỗi loại và ít nhất một doan.json");
        boolean failed = false;
        for (int a = 1; a < args.length; a++) {
            var doc = new ObjectMapper().readValue(new File(args[a]), Map.class);
            time.times.clear();
            time.poses.clear();
            for (var f : (List<Map<String, Object>>) doc.get("frames")) {
                time.times.put((Integer) f.get("idx"), ((Number) f.get("timestamp_us")).longValue());
                time.poses.put((Integer) f.get("idx"), Map.of("world_from_vehicle", f.get("pose")));
            }
            last = time.times.size() - 1;
            var boxes = (List<Map<String, Object>>) doc.get("boxes");
            for (int every : new int[]{1, 5, 10, 20}) {
                System.out.printf("%n== %s, một mốc mỗi %d khung%n", new File(args[a]).getParentFile().getName(), every);
                // Ngưỡng của FR-19 là cho 10 Hz. Các mức thưa hơn chỉ để đo, không tính đạt hay không.
                failed |= run(boxes, every, wanted) && every == 1;
            }
        }
        System.out.println(failed ? "\nKHÔNG ĐẠT ở 10 Hz" : "\nĐẠT ở 10 Hz");
        System.exit(failed ? 1 : 0);
    }

    static boolean run(List<Map<String, Object>> boxes, int every, int wanted) {
        var clean = labels(boxes, every);
        long start = System.nanoTime();
        var base = VamQualityRules.check(clean, time, true, 0, last);
        long ms = (System.nanoTime() - start) / 1000000;
        long count = clean.stream().mapToLong(l -> keys(l).stream().filter(k -> !Boolean.TRUE.equals(k.get("outside"))).count()).sum();
        var noisy = base.stream().map(f -> f.get("label_id") + "|" + f.get("frame")).collect(Collectors.toSet());
        double part = 100.0 * noisy.size() / count;
        System.out.printf("Sạch: %d track, %d hộp, %d hộp báo nhầm (%.2f%%) %s, %d ms%n", clean.size(), count, noisy.size(), part,
                base.stream().collect(Collectors.groupingBy(f -> f.get("code"), TreeMap::new, Collectors.counting())), ms);
        boolean failed = !(part <= 1);
        // Lỗi thô để chấm. Lỗi sát giới hạn và nhầm mã giữa hai vật bất kỳ chỉ để biết QC còn hở ở đâu.
        for (var hard : every == 1 ? new boolean[]{false, true} : new boolean[]{false}) {
            for (var kind : List.of("size", "heading", "position", "swap", "same_place")) {
                var random = new Random(kind.hashCode() * 31L + every);
                int near = 0, exact = 0, done = 0, tries = 0;
                while (done < wanted && tries++ < wanted * 200) {
                    var label = clean.get(random.nextInt(clean.size()));
                    var made = spoil(kind, label, clean, random, hard);
                    if (made == null) continue;
                    done++;
                    var code = kind.equals("swap") ? "position" : kind;
                    // Cảnh báo đã có trên nhãn sạch không được tính là bắt được lỗi vừa cài.
                    var old = base.stream().filter(f -> f.get("code").equals(code) && f.get("label_id").equals(label.get("id"))).map(f -> f.get("frame")).collect(Collectors.toSet());
                    boolean twin = kind.equals("same_place");
                    var found = VamQualityRules.check(made.labels, time, true, twin ? made.frame : 0, twin ? made.frame : last)
                            .stream().filter(f -> f.get("code").equals(code) && (twin || !old.contains(f.get("frame")))).map(f -> (Integer) f.get("frame")).collect(Collectors.toList());
                    if (found.contains(made.frame)) exact++;
                    if (found.stream().anyMatch(f -> Math.abs(f - made.frame) <= every)) near++;
                }
                System.out.printf("  %-4s %-10s đúng khung %d/%d, tính cả mốc kề %d%s%n", hard ? "khó" : "thô", kind, exact, done, near, done < wanted ? " (đoạn này không đủ chỗ cài)" : "");
                failed |= !hard && exact != wanted;
            }
        }
        return failed;
    }

    static class Made {
        List<Map<String, Object>> labels;
        int frame;
    }

    /** Một lỗi thô như người gán hay mắc: kéo sai một cạnh, quay ngược hoặc lệch hộp, kéo hộp sang chỗ khác, nhận nhầm mã giữa hai vật, vẽ hai hộp cho một vật. */
    static Made spoil(String kind, Map<String, Object> from, List<Map<String, Object>> all, Random random, boolean hard) {
        var label = copy(from);
        var keys = keys(label);
        var shown = keys.stream().filter(k -> k.get("outside") != Boolean.TRUE).collect(Collectors.toList());
        int least = kind.equals("position") || kind.equals("swap") ? hard ? 3 : 4 : kind.equals("same_place") ? 1 : 2;
        if (shown.size() < least) return null;
        int at = random.nextInt(shown.size());
        var key = shown.get(at);
        var made = new Made();
        made.frame = (Integer) key.get("frame");
        made.labels = new ArrayList<>(List.of(label));
        var size = VamInterpolation.vector(data(label).get("size"));
        switch (kind) {
            case "size": {
                int axis = random.nextInt(3);
                if (size[axis] < (hard ? 0.05 : 0.6)) return null;
                size[axis] *= hard ? 1.1 + random.nextDouble() * .05 : random.nextBoolean() ? 1.15 + random.nextDouble() * .85 : .85 - random.nextDouble() * .35;
                key.put("size", list(size));
                return made;
            }
            case "heading": {
                // Lệch nhỏ hơn giới hạn thì không phải lỗi thô. Giới hạn tăng theo khoảng thời gian.
                double gap = 0;
                for (int i : new int[]{at - 1, at + 1}) if (i >= 0 && i < shown.size()) gap = Math.max(gap, Math.abs((time.times.get(shown.get(i).get("frame")) - time.times.get(made.frame)) / 1e6));
                boolean person = "pedestrian".equals(from.get("class"));
                double small = Math.min(130, person ? 300 * gap + 30 : 50 * gap + 15), turn = random.nextInt(3) == 0 ? 180 : (small + random.nextDouble() * (180 - small)) * (random.nextBoolean() ? 1 : -1);
                if (hard) turn = (person ? 30 : 5) * (1 + random.nextDouble()) * (random.nextBoolean() ? 1 : -1);
                key.put("rotation", list(VamInterpolation.times(yaw(Math.toRadians(turn)), VamInterpolation.vector(key.get("rotation")))));
                return made;
            }
            case "position": {
                double gap = 0;
                for (int i : new int[]{at - 1, at + 1}) if (i >= 0 && i < shown.size()) gap = Math.max(gap, Math.abs((time.times.get(shown.get(i).get("frame")) - time.times.get(made.frame)) / 1e6));
                double away = (1.5 + 6 * gap * gap) * (1 + random.nextDouble() * 3), angle = random.nextDouble() * 2 * Math.PI;
                if (hard) away = 1 + random.nextDouble() * .5;
                var c = VamInterpolation.vector(key.get("center"));
                key.put("center", list(c[0] + away * Math.cos(angle), c[1] + away * Math.sin(angle), c[2]));
                return made;
            }
            case "swap": {
                // Từ khung này trở đi mã của vật nằm trên một vật khác cùng lớp.
                var other = all.get(random.nextInt(all.size()));
                if (other == from || !other.get("class").equals(from.get("class")) || at < (hard ? 1 : 2) || at > shown.size() - (hard ? 1 : 2)) return null;
                var theirs = keys(other).stream().filter(k -> (Integer) k.get("frame") >= made.frame).collect(Collectors.toList());
                if (theirs.isEmpty() || !theirs.get(0).get("frame").equals(made.frame) || theirs.get(0).get("outside") == Boolean.TRUE) return null;
                var a = VamInterpolation.vector(key.get("center"));
                var b = VamInterpolation.vector(theirs.get(0).get("center"));
                double gap = (time.times.get(made.frame) - time.times.get(shown.get(at - 1).get("frame"))) / 1e6;
                if (!hard && Math.hypot(a[0] - b[0], a[1] - b[1]) < 1.5 + 6 * gap * gap) return null;
                keys.removeIf(k -> (Integer) k.get("frame") >= made.frame);
                theirs.forEach(k -> keys.add(new LinkedHashMap<>(k)));
                return made;
            }
            default: {
                if (!hard && Math.min(size[0], size[1]) < VamQualityRules.THIN_METRES) return null;
                var twin = copy(from);
                twin.put("id", "twin");
                twin.put("track", "twin");
                double off = (hard ? .2 + random.nextDouble() * .2 : random.nextDouble() * .2) * Math.min(size[0], size[1]);
                var own = keys(twin).stream().filter(k -> k.get("frame").equals(made.frame)).findFirst().orElseThrow();
                var c = VamInterpolation.vector(own.get("center"));
                own.put("center", list(c[0] + off, c[1], c[2]));
                data(twin).put("keyframes", new ArrayList<>(List.of(own)));
                made.labels.add(twin);
                return made;
            }
        }
    }

    static List<Map<String, Object>> labels(List<Map<String, Object>> boxes, int every) {
        var tracks = new LinkedHashMap<String, List<Map<String, Object>>>();
        boxes.stream().sorted(Comparator.comparing(b -> (Integer) b.get("idx"))).forEach(b -> tracks.computeIfAbsent((String) b.get("id"), k -> new ArrayList<>()).add(b));
        var labels = new ArrayList<Map<String, Object>>();
        tracks.forEach((id, own) -> {
            var keys = new ArrayList<Map<String, Object>>();
            int before = -1;
            for (int i = 0; i < own.size(); i++) {
                var b = own.get(i);
                int frame = (Integer) b.get("idx");
                boolean start = before < 0 || frame > before + 1, end = i + 1 == own.size() || (Integer) own.get(i + 1).get("idx") > frame + 1;
                if (start || end || frame % every == 0) {
                    var key = new LinkedHashMap<String, Object>();
                    key.put("frame", frame);
                    key.put("center", b.get("center"));
                    key.put("rotation", list(yaw(((Number) b.get("heading")).doubleValue())));
                    key.put("size", b.get("size"));
                    key.put("outside", false);
                    key.put("occluded", false);
                    keys.add(key);
                }
                if (end && frame < last) keys.add(new LinkedHashMap<>(Map.of("frame", frame + 1, "outside", true, "occluded", false)));
                before = frame;
            }
            var label = new LinkedHashMap<String, Object>(Map.of("id", id, "track", id, "kind", "box3d", "class", TYPES.get(own.get(0).get("type"))));
            label.put("data", new LinkedHashMap<>(Map.of("size", own.get(0).get("size"), "keyframes", keys, "excluded_frames", List.of())));
            labels.add(label);
        });
        return labels;
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> data(Map<String, Object> label) { return (Map<String, Object>) label.get("data"); }

    @SuppressWarnings("unchecked")
    static List<Map<String, Object>> keys(Map<String, Object> label) { return (List<Map<String, Object>>) data(label).get("keyframes"); }

    static Map<String, Object> copy(Map<String, Object> label) {
        var copy = new LinkedHashMap<>(label);
        var data = new LinkedHashMap<>(data(label));
        data.put("keyframes", keys(label).stream().map(LinkedHashMap::new).collect(Collectors.toCollection(ArrayList::new)));
        copy.put("data", data);
        return copy;
    }

    static double[] yaw(double angle) { return new double[]{Math.cos(angle / 2), 0, 0, Math.sin(angle / 2)}; }

    static List<Double> list(double... values) { return Arrays.stream(values).boxed().collect(Collectors.toList()); }
}
