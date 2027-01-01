package ai.basic.x1.usecase.vam;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.TreeSet;
import java.util.function.IntPredicate;
import java.util.stream.Collectors;

/**
 * Finds labels that are probably wrong although they can be saved. Rules and measured limits in docs/07_AI_QC/16_Tu_dong_hoa.md.
 * Works on the labels as VamLabelUseCase.read gives them. Nothing is changed and nothing is stored.
 */
final class VamQualityRules {

    /**
     * A size may differ this much from the usual one of the object. Smaller changes than SIZE_METRES come from drawing thin objects.
     */
    static final double SIZE_PART = 0.1;
    static final double SIZE_METRES = 0.05;
    /**
     * 5 degrees between two frames at 10 Hz. More time allows a larger turn, but never one that looks like a box drawn the wrong way round.
     */
    static final double TURN_PER_SECOND = 50;
    static final double TURN_LEAST = 5;
    static final double TURN_MOST = 90;
    /**
     * People turn on the spot. In the Waymo sample they reach 27 degrees between two frames, vehicles stay below 4.
     */
    static final double PERSON_PER_SECOND = 300;
    static final double PERSON_LEAST = 30;
    /**
     * Distance from where the speed before or after would put the box, plus what braking and turning add with time
     */
    static final double MOVE_METRES = 1;
    static final double MOVE_ACCELERATION = 2;
    /**
     * Two boxes of one class are the same object when their centres are closer than this part of the shorter side.
     * Two sides of one traffic sign share a place, so thin boxes are left out.
     */
    static final double SAME_PLACE = 0.4;
    static final double THIN_METRES = 0.4;
    static final double SAME_AREA = 0.9;
    /**
     * Degrees. Image boxes turned further apart are not compared.
     */
    static final double SAME_TURN = 5;
    /**
     * Below this the front of the box points up or down, so it has no heading
     */
    private static final double FLAT = 0.1;

    /**
     * A box of a track at a key frame, in the world frame
     */
    private static class Point {
        int frame;
        double time;
        double[] center;
        /**
         * Degrees, NaN when the box has no heading
         */
        double yaw;
    }

    private final VamInterpolation.Timeline timeline;
    private final boolean interpolate;
    private final int first;
    private final int last;
    private final List<Map<String, Object>> findings = new ArrayList<>();

    private VamQualityRules(VamInterpolation.Timeline timeline, boolean interpolate, int first, int last) {
        this.timeline = timeline;
        this.interpolate = interpolate;
        this.first = first;
        this.last = last;
    }

    /**
     * @param interpolate the task shows computed boxes between key frames
     * @return code, label_id, track, camera of a 2D shape, frame, message and the measured value with its limit, by frame
     */
    static List<Map<String, Object>> check(List<Map<String, Object>> labels, VamInterpolation.Timeline timeline, boolean interpolate, int first, int last) {
        var rules = new VamQualityRules(timeline, interpolate, first, last);
        for (var label : labels) {
            if ("box3d".equals(label.get("kind"))) {
                rules.sizes(label);
                rules.motion(label);
            }
        }
        rules.classes(labels);
        rules.sameObjects(labels);
        rules.findings.sort(Comparator.comparing(item -> (Integer) item.get("frame")));
        return rules.findings;
    }

    /**
     * Frames where a 3D track has a visible key frame but heading and motion cannot be compared, because the vehicle pose is missing
     */
    static List<Integer> unchecked(List<Map<String, Object>> labels, VamInterpolation.Timeline timeline) {
        var frames = new TreeSet<Integer>();
        for (var label : labels) {
            // One box alone has nothing to be compared with.
            if ("box3d".equals(label.get("kind")) && visible(label).size() > 1) {
                visible(label).stream().map(item -> (Integer) item.get("frame")).filter(frame -> VamInterpolation.pose(timeline.poses.get(frame)) == null).forEach(frames::add);
            }
        }
        return new ArrayList<>(frames);
    }

    private void sizes(Map<String, Object> label) {
        var shown = visible(label);
        if (shown.size() < 2) {
            return;
        }
        var sizes = new ArrayList<double[]>();
        shown.forEach(item -> sizes.add(VamInterpolation.vector(item.getOrDefault("size", data(label).get("size")))));
        var names = List.of("length", "width", "height");
        var usual = new double[3];
        for (int i = 0; i < 3; i++) {
            int axis = i;
            var sorted = sizes.stream().mapToDouble(size -> size[axis]).sorted().toArray();
            // Of two key frames nobody knows which one is wrong. The second one is told, with both sizes.
            usual[i] = shown.size() == 2 ? sizes.get(0)[i] : sorted[(sorted.length - 1) / 2];
        }
        for (int k = 0; k < shown.size(); k++) {
            int worst = -1;
            double most = SIZE_PART;
            for (int i = 0; i < 3; i++) {
                double off = Math.abs(sizes.get(k)[i] - usual[i]);
                if (off > SIZE_METRES && off / usual[i] > most) {
                    most = off / usual[i];
                    worst = i;
                }
            }
            if (worst >= 0) {
                add("size", label, (Integer) shown.get(k).get("frame"), most, SIZE_PART,
                        shown.size() == 2 ? text("The %s is %.2f m on frame %d, but %.2f m on frame %d", names.get(worst), usual[worst], shown.get(0).get("frame"), sizes.get(k)[worst], shown.get(k).get("frame"))
                                : text("The %s is %.2f m, but usually %.2f m for this object", names.get(worst), sizes.get(k)[worst], usual[worst]));
            }
        }
    }

    /**
     * Heading and place between key frames. A computed box adds nothing, it lies between them by design.
     */
    private void motion(Map<String, Object> label) {
        var points = new ArrayList<Point>();
        for (var keyframe : keyframes(label)) {
            if (VamInterpolation.isOutside(keyframe)) {
                compare(label, points);
                points.clear();
                continue;
            }
            var point = new Point();
            point.frame = (Integer) keyframe.get("frame");
            var pose = VamInterpolation.pose(timeline.poses.get(point.frame));
            var q = VamInterpolation.vector(keyframe.get("rotation"));
            if (pose != null) {
                q = VamInterpolation.times(VamInterpolation.quaternion(pose), q);
            }
            double x = 1 - 2 * (q[2] * q[2] + q[3] * q[3]);
            double y = 2 * (q[1] * q[2] + q[0] * q[3]);
            point.yaw = Math.hypot(x, y) < FLAT ? Double.NaN : Math.toDegrees(Math.atan2(y, x));
            if (Double.isNaN(point.yaw)) {
                add("no_heading", label, point.frame, null, null, "The front of the box points up or down, so it has no heading");
            }
            if (pose == null) {
                compare(label, points);
                points.clear();
                continue;
            }
            point.time = timeline.times.get(point.frame) / 1e6;
            point.center = VamInterpolation.toWorld(pose, VamInterpolation.vector(keyframe.get("center")));
            points.add(point);
        }
        compare(label, points);
    }

    private void compare(Map<String, Object> label, List<Point> points) {
        boolean person = "pedestrian".equals(label.get("class"));
        blame(points.size(), step -> turned(points.get(step), points.get(step + 1), person), step -> !turned(points.get(step), points.get(step + 2), person), (step, at) -> {
            var from = points.get(step);
            var to = points.get(step + 1);
            double turn = Math.abs(VamInterpolation.turn(from.yaw, to.yaw));
            add("heading", label, points.get(at).frame, turn, turnLimit(from, to, person),
                    text("The heading turns %.0f° between frames %d and %d", turn, from.frame, to.frame));
        });
        if (points.size() < 3) {
            return;
        }
        if (points.size() == 3) {
            // Two steps that do not fit each other tell nothing about which of the three boxes is wrong.
            if (jumped(points, 0, 1)) {
                add("position", label, points.get(1).frame, off(points, 0, 1), moveLimit(points, 0, 1),
                        text("The boxes on frames %d, %d and %d are not on one path. One of them is about %.1f m off", points.get(0).frame, points.get(1).frame, points.get(2).frame, off(points, 0, 1)));
            }
            return;
        }
        blame(points.size(), step -> jumped(points, step, step + 1), step -> !jumped(points, step, step + 2), (step, at) -> {
            double off = off(points, step, step + 1);
            add("position", label, points.get(at).frame, off, moveLimit(points, step, step + 1),
                    text("The box is %.1f m away from the path of this object between frames %d and %d. Check the place and the object number", off, points.get(step).frame, points.get(step + 1).frame));
        });
    }

    private interface Found {
        void at(int step, int index);
    }

    /**
     * Finds the key frame behind each jump: one box that both neighbours disagree with, or else the first box after the jump.
     *
     * @param jump   whether key frame i and the next one do not fit
     * @param agrees whether key frame i and the second next one fit
     */
    private static void blame(int count, IntPredicate jump, IntPredicate agrees, Found found) {
        for (int i = 0; i + 1 < count; i++) {
            if (!jump.test(i)) {
                continue;
            }
            boolean next = i + 2 < count && jump.test(i + 1);
            if (i == 0 && i + 2 < count && !next) {
                found.at(i, 0);
            } else {
                found.at(i, i + 1);
                if (next && agrees.test(i)) {
                    i++;
                }
            }
        }
    }

    private static boolean turned(Point from, Point to, boolean person) {
        // Without a heading the turn is not a number and the comparison is false.
        return Math.abs(VamInterpolation.turn(from.yaw, to.yaw)) > turnLimit(from, to, person);
    }

    private static double turnLimit(Point from, Point to, boolean person) {
        // Sensor times are a little apart from 0.1 s, so the limit never falls below that of one frame.
        return Math.min(TURN_MOST, Math.max(person ? PERSON_LEAST : TURN_LEAST, (person ? PERSON_PER_SECOND : TURN_PER_SECOND) * (to.time - from.time)));
    }

    /**
     * True when the way from one box to another fits neither the speed before it nor the speed after it
     */
    private static boolean jumped(List<Point> points, int from, int to) {
        var before = step(points, from, to, from - 1, from);
        var after = step(points, from, to, to, to + 1);
        return (before != null || after != null) && (before == null || before[0] > before[1]) && (after == null || after[0] > after[1]);
    }

    private static double off(List<Point> points, int from, int to) {
        return closest(points, from, to)[0];
    }

    private static double moveLimit(List<Point> points, int from, int to) {
        return closest(points, from, to)[1];
    }

    private static double[] closest(List<Point> points, int from, int to) {
        var before = step(points, from, to, from - 1, from);
        var after = step(points, from, to, to, to + 1);
        return before == null || after != null && after[0] < before[0] ? after : before;
    }

    /**
     * @return distance from the place expected with the speed between two other key frames, and its limit
     */
    private static double[] step(List<Point> points, int from, int to, int start, int end) {
        if (start < 0 || end >= points.size()) {
            return null;
        }
        double time = points.get(to).time - points.get(from).time;
        double known = points.get(end).time - points.get(start).time;
        double sum = 0;
        for (int i = 0; i < 3; i++) {
            double speed = (points.get(end).center[i] - points.get(start).center[i]) / known;
            double off = points.get(to).center[i] - points.get(from).center[i] - speed * time;
            sum += off * off;
        }
        return new double[]{Math.sqrt(sum), MOVE_METRES + MOVE_ACCELERATION * time * (time + known) / 2};
    }

    /**
     * Shapes of one object on several cameras or of several kinds have to be of one class.
     */
    private void classes(List<Map<String, Object>> labels) {
        var known = new LinkedHashMap<Object, Map<String, Object>>();
        for (var label : labels) {
            var track = label.get("track");
            var earlier = track == null ? null : known.putIfAbsent(track, label);
            if (earlier != null && !Objects.equals(earlier.get("class"), label.get("class"))) {
                var frame = data(label).get("frame");
                if (frame == null) {
                    frame = keyframes(label).stream().filter(item -> !VamInterpolation.isOutside(item)).map(item -> item.get("frame")).findFirst().orElse(first);
                }
                add("class", label, (Integer) frame, null, null, text("This object is %s here and %s on another shape with the same number", label.get("class"), earlier.get("class")));
            }
        }
    }

    /**
     * Two boxes of one class at one place on a frame: one object drawn twice, or a track that goes on under another number.
     * A pair is told once, at its first frame.
     */
    private void sameObjects(List<Map<String, Object>> labels) {
        // By place in the list, since a label is a large map to compare.
        var pairs = new LinkedHashMap<List<Integer>, int[]>();
        for (int frame = first; frame <= last; frame++) {
            var groups = new LinkedHashMap<List<Object>, List<Placed>>();
            for (int n = 0; n < labels.size(); n++) {
                var label = labels.get(n);
                if (!List.of("box2d", "box3d").contains(label.get("kind"))) {
                    continue;
                }
                var box = VamInterpolation.at((String) label.get("kind"), data(label), frame, interpolate && label.get("track") != null ? timeline : null).keyframe;
                if (box != null) {
                    groups.computeIfAbsent(Arrays.asList(label.get("kind"), label.get("class"), data(label).get("camera")), key -> new ArrayList<>()).add(new Placed(n, data(label), box));
                }
            }
            for (var group : groups.values()) {
                for (int i = 0; i < group.size(); i++) {
                    for (int j = i + 1; j < group.size(); j++) {
                        if (group.get(i).covers(group.get(j))) {
                            int at = frame;
                            pairs.computeIfAbsent(List.of(group.get(i).label, group.get(j).label), key -> new int[]{at, 0})[1]++;
                        }
                    }
                }
            }
        }
        pairs.forEach((pair, seen) -> {
            var one = labels.get(pair.get(0));
            var other = labels.get(pair.get(1));
            add("same_place", other, seen[0], null, null, "Another box of the same class is at this place on " + (seen[1] == 1 ? "1 frame" : seen[1] + " frames") + ". It may be one object with two numbers");
            var item = findings.get(findings.size() - 1);
            item.put("other_label_id", one.get("id"));
            item.put("other_track", one.get("track"));
        });
    }

    /**
     * A box on one frame with its numbers taken out of the label once, since it is compared with every other box
     */
    private static class Placed {
        final int label;
        final boolean flat;
        /**
         * Middle and sides. An image box has two of each.
         */
        final double[] center;
        final double[] size;
        final double turn;

        Placed(int label, Map<String, Object> data, Map<String, Object> box) {
            this.label = label;
            flat = box.containsKey("x");
            if (flat) {
                var v = VamInterpolation.vector(List.of(box.get("x"), box.get("y"), box.get("w"), box.get("h")));
                size = new double[]{v[2], v[3]};
                center = new double[]{v[0] + v[2] / 2, v[1] + v[3] / 2};
                turn = box.get("rotation") == null ? 0 : ((Number) box.get("rotation")).doubleValue();
            } else {
                center = VamInterpolation.vector(box.get("center"));
                size = VamInterpolation.vector(box.getOrDefault("size", data.get("size")));
                turn = 0;
            }
        }

        boolean covers(Placed other) {
            double x = other.center[0] - center[0];
            double y = other.center[1] - center[1];
            if (!flat) {
                double side = Math.min(Math.min(size[0], size[1]), Math.min(other.size[0], other.size[1]));
                return side >= THIN_METRES && Math.hypot(x, y) < SAME_PLACE * side && Math.abs(other.center[2] - center[2]) < Math.min(size[2], other.size[2]) / 2;
            }
            double angle = VamInterpolation.turn(turn, other.turn);
            long quarters = Math.round(angle / 90);
            if (Math.abs(angle - 90 * quarters) > SAME_TURN) {
                return false;
            }
            boolean crossed = quarters % 2 != 0;
            double w = other.size[crossed ? 1 : 0];
            double h = other.size[crossed ? 0 : 1];
            double cos = Math.cos(Math.toRadians(turn));
            double sin = Math.sin(Math.toRadians(turn));
            double shared = overlap(size[0], w, x * cos + y * sin) * overlap(size[1], h, y * cos - x * sin);
            return shared / (size[0] * size[1] + w * h - shared) >= SAME_AREA;
        }

        private static double overlap(double one, double other, double apart) {
            return Math.max(0, Math.min(Math.min(one, other), (one + other) / 2 - Math.abs(apart)));
        }
    }

    private void add(String code, Map<String, Object> label, int frame, Double value, Double limit, String message) {
        var item = new LinkedHashMap<String, Object>();
        item.put("code", code);
        item.put("label_id", label.get("id"));
        item.put("track", label.get("track"));
        item.put("camera", data(label).get("camera"));
        item.put("frame", frame);
        item.put("value", value);
        item.put("limit", limit);
        item.put("message", message);
        findings.add(item);
    }

    private static String text(String pattern, Object... values) {
        return String.format(Locale.ROOT, pattern, values);
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> data(Map<String, Object> label) {
        return (Map<String, Object>) label.get("data");
    }

    private static List<Map<String, Object>> visible(Map<String, Object> label) {
        return keyframes(label).stream().filter(item -> !VamInterpolation.isOutside(item)).collect(Collectors.toList());
    }

    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> keyframes(Map<String, Object> label) {
        return (List<Map<String, Object>>) data(label).getOrDefault("keyframes", List.of());
    }
}
