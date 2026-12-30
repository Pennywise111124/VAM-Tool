package ai.basic.x1.usecase.vam;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * What a track shows at a frame. Rules in docs/03_Data/09_Du_lieu.md, formulas in docs/06_Geometry_HDMap/10_Hinh_hoc.md.
 * A computed box is never a key frame until a person changes it.
 */
final class VamInterpolation {

    private static final List<String> KINDS = List.of("box2d", "box3d");
    /**
     * Largest change of a neighbour that still counts as the same shape, in pixels, metres or quaternion parts
     */
    private static final double SAME = 0.000001;
    private static final double[][] STILL = {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}, {0, 0, 0, 1}};

    /**
     * Sensor times and poses of the frames of a task
     */
    static class Timeline {
        final Map<Integer, Long> times = new LinkedHashMap<>();
        final Map<Integer, Object> poses = new LinkedHashMap<>();
    }

    static class Shown {
        final String state;
        /**
         * Null in the states without a box
         */
        final Map<String, Object> keyframe;
        /**
         * Why there is no computed shape: no_keyframe, or kind for a tag, which belongs to its own frame
         */
        final String reason;

        Shown(String state, Map<String, Object> keyframe, String reason) {
            this.state = state;
            this.keyframe = keyframe;
            this.reason = reason;
        }

        boolean visible() {
            return keyframe != null;
        }
    }

    private VamInterpolation() {
    }

    /**
     * A track is on every frame from its first key frame until it is marked as outside: computed between two key frames,
     * kept as it was after the last one.
     *
     * @param timeline null for a task in manual mode and for a shape of a single frame
     */
    static Shown at(String kind, Map<String, Object> data, int frame, Timeline timeline) {
        if (((List<?>) data.get("excluded_frames")).contains(frame)) {
            return new Shown("excluded", null, null);
        }
        Map<String, Object> before = null;
        Map<String, Object> after = null;
        for (var item : (List<?>) data.get("keyframes")) {
            @SuppressWarnings("unchecked") var keyframe = (Map<String, Object>) item;
            if ((Integer) keyframe.get("frame") <= frame) {
                before = keyframe;
            } else {
                after = keyframe;
                break;
            }
        }
        if (before != null && isOutside(before)) {
            return new Shown("outside", null, null);
        }
        if (before != null && before.get("frame").equals(frame)) {
            return new Shown("keyframe", before, null);
        }
        if (timeline == null) {
            return new Shown("unlabeled", null, null);
        }
        if ("tag2d".equals(kind)) {
            return new Shown("unlabeled", null, "kind");
        }
        if (before == null) {
            return new Shown("unlabeled", null, "no_keyframe");
        }
        if ("box3d".equals(kind)) {
            return new Shown("interpolated", cloud(data, before, after == null || isOutside(after) ? before : after, frame, timeline), null);
        }
        boolean hold = after == null || isOutside(after) || !KINDS.contains(kind);
        return new Shown("interpolated", hold ? keep(before, frame) : image(before, after, frame, timeline), null);
    }

    /**
     * True when a person would see no difference. A box that became a key frame is still the same box.
     */
    static boolean same(Shown one, Shown other) {
        if (one.visible() != other.visible()) {
            return false;
        }
        if (!one.visible()) {
            return one.state.equals(other.state);
        }
        if (!VamLabelUseCase.CARRIED.stream().allMatch(key -> Objects.equals(one.keyframe.get(key), other.keyframe.get(key)))) {
            return false;
        }
        return one.keyframe.get("occluded").equals(other.keyframe.get("occluded")) && sameGeometry(one.keyframe, other.keyframe);
    }

    private static boolean sameGeometry(Map<String, Object> one, Map<String, Object> other) {
        for (var key : List.of("x", "y", "w", "h")) {
            if (one.containsKey(key) && Math.abs(number(one.get(key)) - number(other.get(key))) > SAME) {
                return false;
            }
        }
        if (one.containsKey("x")) {
            return Math.abs(turn(degrees(one), degrees(other))) <= SAME;
        }
        for (var key : List.of("center", "size")) {
            if (one.containsKey(key) && other.containsKey(key)) {
                var a = vector(one.get(key));
                var b = vector(other.get(key));
                for (int i = 0; i < a.length; i++) {
                    if (Math.abs(a[i] - b[i]) > SAME) {
                        return false;
                    }
                }
            }
        }
        return !one.containsKey("rotation") || 1 - Math.abs(dot(vector(one.get("rotation")), vector(other.get("rotation")))) <= SAME * SAME * 100;
    }

    private static Map<String, Object> image(Map<String, Object> before, Map<String, Object> after, int frame, Timeline timeline) {
        double part = part(before, after, frame, timeline);
        var box = start(frame);
        for (var key : List.of("x", "y", "w", "h")) {
            box.put(key, mix(number(before.get(key)), number(after.get(key)), part));
        }
        double rotation = degrees(before) + part * turn(degrees(before), degrees(after));
        rotation = (rotation % 360 + 360) % 360;
        if (rotation != 0) {
            box.put("rotation", rotation);
        }
        return finish(box, before);
    }

    private static Map<String, Object> cloud(Map<String, Object> data, Map<String, Object> before, Map<String, Object> after, int frame, Timeline timeline) {
        var first = pose(timeline.poses.get((Integer) before.get("frame")));
        var last = pose(timeline.poses.get((Integer) after.get("frame")));
        var here = pose(timeline.poses.get(frame));
        if (first == null || last == null || here == null) {
            // Without the poses the box moves in a straight line next to the vehicle. The editor asks to check these frames.
            first = last = here = STILL;
        }
        double part = before == after ? 0 : part(before, after, frame, timeline);
        var from = toWorld(first, vector(before.get("center")));
        var to = toWorld(last, vector(after.get("center")));
        var world = new double[3];
        for (int i = 0; i < 3; i++) {
            world[i] = mix(from[i], to[i], part);
        }
        var rotation = slerp(times(quaternion(first), vector(before.get("rotation"))), times(quaternion(last), vector(after.get("rotation"))), part);
        var turned = quaternion(here);
        var box = start(frame);
        box.put("center", list(toVehicle(here, world)));
        box.put("rotation", list(unit(times(new double[]{turned[0], -turned[1], -turned[2], -turned[3]}, rotation))));
        var sizeBefore = vector(before.getOrDefault("size", data.get("size")));
        var sizeAfter = vector(after.getOrDefault("size", data.get("size")));
        if (before.containsKey("size") || after.containsKey("size")) {
            var size = new double[3];
            for (int i = 0; i < 3; i++) {
                size[i] = mix(sizeBefore[i], sizeAfter[i], part);
            }
            box.put("size", list(size));
        }
        return finish(box, before);
    }

    private static Map<String, Object> keep(Map<String, Object> before, int frame) {
        var shape = new LinkedHashMap<>(before);
        shape.put("frame", frame);
        return shape;
    }

    private static Map<String, Object> start(int frame) {
        var box = new LinkedHashMap<String, Object>();
        box.put("frame", frame);
        return box;
    }

    private static Map<String, Object> finish(Map<String, Object> box, Map<String, Object> before) {
        box.put("occluded", before.get("occluded"));
        box.put("outside", false);
        VamLabelUseCase.CARRIED.stream().filter(before::containsKey).forEach(key -> box.put(key, before.get(key)));
        return box;
    }

    /**
     * Share of the sensor time between the two key frames. The frame number says nothing about time.
     */
    private static double part(Map<String, Object> before, Map<String, Object> after, int frame, Timeline timeline) {
        long start = timeline.times.get((Integer) before.get("frame"));
        long end = timeline.times.get((Integer) after.get("frame"));
        return (double) (timeline.times.get(frame) - start) / (end - start);
    }

    /**
     * @return rows of the 4 x 4 matrix world_from_vehicle, null when it is missing or is not a rotation with a shift
     */
    private static double[][] pose(Object value) {
        var rows = value instanceof Map ? ((Map<?, ?>) value).get("world_from_vehicle") : null;
        if (!(rows instanceof List) || ((List<?>) rows).size() != 4) {
            return null;
        }
        var pose = new double[4][];
        for (int i = 0; i < 4; i++) {
            var row = ((List<?>) rows).get(i);
            if (!(row instanceof List) || ((List<?>) row).size() != 4 || !((List<?>) row).stream().allMatch(n -> n instanceof Number)) {
                return null;
            }
            pose[i] = vector(row);
        }
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j <= i; j++) {
                double product = pose[i][0] * pose[j][0] + pose[i][1] * pose[j][1] + pose[i][2] * pose[j][2];
                if (Math.abs(product - (i == j ? 1 : 0)) > 0.001) {
                    return null;
                }
            }
        }
        return pose;
    }

    private static double[] toWorld(double[][] pose, double[] point) {
        var world = new double[3];
        for (int i = 0; i < 3; i++) {
            world[i] = pose[i][0] * point[0] + pose[i][1] * point[1] + pose[i][2] * point[2] + pose[i][3];
        }
        return world;
    }

    private static double[] toVehicle(double[][] pose, double[] world) {
        var point = new double[3];
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j < 3; j++) {
                point[i] += pose[j][i] * (world[j] - pose[j][3]);
            }
        }
        return point;
    }

    /**
     * [w, x, y, z] of the rotation, from its largest part so that nothing is divided by a value near 0
     */
    private static double[] quaternion(double[][] m) {
        var squares = new double[]{1 + m[0][0] + m[1][1] + m[2][2], 1 + m[0][0] - m[1][1] - m[2][2], 1 - m[0][0] + m[1][1] - m[2][2], 1 - m[0][0] - m[1][1] + m[2][2]};
        int largest = 0;
        for (int i = 1; i < 4; i++) {
            if (squares[i] > squares[largest]) {
                largest = i;
            }
        }
        double wx = m[2][1] - m[1][2], wy = m[0][2] - m[2][0], wz = m[1][0] - m[0][1];
        double xy = m[0][1] + m[1][0], xz = m[0][2] + m[2][0], yz = m[1][2] + m[2][1];
        double s = squares[largest];
        switch (largest) {
            case 0:
                return unit(new double[]{s, wx, wy, wz});
            case 1:
                return unit(new double[]{wx, s, xy, xz});
            case 2:
                return unit(new double[]{wy, xy, s, yz});
            default:
                return unit(new double[]{wz, xz, yz, s});
        }
    }

    private static double[] times(double[] a, double[] b) {
        return new double[]{
                a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
                a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
                a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1],
                a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0]};
    }

    private static double[] slerp(double[] from, double[] to, double part) {
        double cos = dot(from, to);
        double sign = cos < 0 ? -1 : 1;
        cos = Math.min(1, Math.abs(cos));
        double first = 1 - part;
        double second = part;
        if (cos < 0.9999995) {
            double angle = Math.acos(cos);
            first = Math.sin((1 - part) * angle) / Math.sin(angle);
            second = Math.sin(part * angle) / Math.sin(angle);
        }
        var result = new double[4];
        for (int i = 0; i < 4; i++) {
            result[i] = first * from[i] + second * sign * to[i];
        }
        return unit(result);
    }

    private static double[] unit(double[] q) {
        double length = Math.sqrt(dot(q, q));
        return new double[]{q[0] / length, q[1] / length, q[2] / length, q[3] / length};
    }

    private static double dot(double[] a, double[] b) {
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
    }

    private static double degrees(Map<String, Object> keyframe) {
        return keyframe.get("rotation") == null ? 0 : number(keyframe.get("rotation"));
    }

    /**
     * Shortest turn from one angle to the other, from -180 to below 180 degrees
     */
    private static double turn(double from, double to) {
        return ((to - from + 180) % 360 + 360) % 360 - 180;
    }

    private static double mix(double from, double to, double part) {
        return from + (to - from) * part;
    }

    private static boolean isOutside(Map<String, Object> keyframe) {
        return Boolean.TRUE.equals(keyframe.get("outside"));
    }

    private static double number(Object value) {
        return ((Number) value).doubleValue();
    }

    private static double[] vector(Object value) {
        return ((List<?>) value).stream().mapToDouble(VamInterpolation::number).toArray();
    }

    private static List<Double> list(double[] values) {
        var list = new ArrayList<Double>();
        for (var value : values) {
            list.add(value);
        }
        return list;
    }
}
