package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.exception.ApiException;
import ai.basic.x1.usecase.exception.UsecaseCode;
import org.springframework.http.HttpStatus;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Checks the geometry and flags of one key frame, as documented in docs/03_Data/09_Du_lieu.md.
 */
final class VamGeometry {

    /**
     * Rounding of the drawing tool may put an edge this far outside the image, in pixels
     */
    private static final double EDGE = 0.01;
    private static final double UNIT = 0.000001;

    private static final int MAX_POINTS = 5000;
    /**
     * Geometry of each kind. The first field tells whether a key frame outside the scene still has geometry.
     */
    private static final Map<String, List<String>> FIELDS = Map.of(
            "box2d", List.of("x", "y", "w", "h", "rotation"),
            "box3d", List.of("center", "rotation", "size"),
            "polygon2d", List.of("points", "holes"),
            "polyline2d", List.of("points"),
            "points2d", List.of("points"),
            "cuboid2d", List.of("points"),
            "ellipse2d", List.of("cx", "cy", "rx", "ry", "rotation"),
            "tag2d", List.of());

    private VamGeometry() {
    }

    static ApiException invalid(String labelId, String field, Integer frame, String message) {
        var data = new LinkedHashMap<String, Object>();
        data.put("label_id", labelId);
        data.put("field", field);
        if (frame != null) {
            data.put("frame", frame);
        }
        return new ApiException(HttpStatus.UNPROCESSABLE_ENTITY, UsecaseCode.INVALID_LABEL, message, data);
    }

    /**
     * @param imageSize width and height for shapes on an image, null for 3D
     * @return the key frame with only the documented fields
     */
    static Map<String, Object> keyframe(String kind, String labelId, Map<String, Object> raw, int[] imageSize) {
        var frame = frame(labelId, raw.get("frame"));
        var fields = FIELDS.get(kind);
        raw.keySet().stream().filter(key -> !fields.contains(key) && !Set.of("frame", "occluded", "outside").contains(key)).findFirst().ifPresent(key -> {
            throw invalid(labelId, key, frame, "Unknown field");
        });
        for (var flag : List.of("occluded", "outside")) {
            if (!(raw.get(flag) instanceof Boolean)) {
                throw invalid(labelId, flag, frame, "The flag must be true or false");
            }
        }
        var outside = (Boolean) raw.get("outside");
        if (outside && (Boolean) raw.get("occluded")) {
            throw invalid(labelId, "occluded", frame, "A key frame cannot be both occluded and outside");
        }
        var result = new LinkedHashMap<String, Object>();
        result.put("frame", frame);
        var hasGeometry = !fields.isEmpty() && raw.containsKey(fields.get(0));
        if (!outside || hasGeometry) {
            switch (kind) {
                case "box2d":
                    box2d(labelId, frame, raw, imageSize, result);
                    break;
                case "box3d":
                    box3d(labelId, frame, raw, result);
                    break;
                case "ellipse2d":
                    ellipse(labelId, frame, raw, imageSize, result);
                    break;
                case "tag2d":
                    break;
                default:
                    points(kind, labelId, frame, raw, imageSize, result);
            }
        }
        result.put("occluded", raw.get("occluded"));
        result.put("outside", outside);
        return result;
    }

    static int frame(String labelId, Object value) {
        if (!(value instanceof Integer)) {
            throw invalid(labelId, "frame", null, "The frame must be a whole number");
        }
        return (Integer) value;
    }

    private static void box2d(String labelId, int frame, Map<String, Object> raw, int[] imageSize, Map<String, Object> result) {
        for (var key : List.of("x", "y", "w", "h")) {
            result.put(key, number(labelId, key, frame, raw.get(key)));
        }
        double x = value(result, "x"), y = value(result, "y"), w = value(result, "w"), h = value(result, "h");
        if (w <= 0 || h <= 0) {
            throw invalid(labelId, w <= 0 ? "w" : "h", frame, "The box needs a positive size");
        }
        if (rotation(labelId, frame, raw, result) != 0) {
            // The corners of a turned box may leave the image, as in both source tools. Its middle may not.
            requireInside(labelId, "x", frame, x + w / 2, y + h / 2, imageSize);
            return;
        }
        if (x < -EDGE || y < -EDGE || x + w > imageSize[0] + EDGE || y + h > imageSize[1] + EDGE) {
            throw invalid(labelId, x < -EDGE || x + w > imageSize[0] + EDGE ? "x" : "y", frame, "The box is outside the image");
        }
    }

    /**
     * Degrees, clockwise on the image around the middle of the shape. Left out when it is 0.
     */
    private static double rotation(String labelId, int frame, Map<String, Object> raw, Map<String, Object> result) {
        if (!raw.containsKey("rotation")) {
            return 0;
        }
        var rotation = number(labelId, "rotation", frame, raw.get("rotation"));
        if (rotation.doubleValue() < 0 || rotation.doubleValue() >= 360) {
            throw invalid(labelId, "rotation", frame, "The rotation must be from 0 to below 360 degrees");
        }
        if (rotation.doubleValue() != 0) {
            result.put("rotation", rotation);
        }
        return rotation.doubleValue();
    }

    private static void requireInside(String labelId, String field, int frame, double x, double y, int[] imageSize) {
        if (x < -EDGE || y < -EDGE || x > imageSize[0] + EDGE || y > imageSize[1] + EDGE) {
            throw invalid(labelId, field, frame, "The shape is outside the image");
        }
    }

    private static void ellipse(String labelId, int frame, Map<String, Object> raw, int[] imageSize, Map<String, Object> result) {
        for (var key : List.of("cx", "cy", "rx", "ry")) {
            result.put(key, number(labelId, key, frame, raw.get(key)));
        }
        for (var key : List.of("rx", "ry")) {
            if (value(result, key) <= 0) {
                throw invalid(labelId, key, frame, "The ellipse needs a positive size");
            }
        }
        requireInside(labelId, "cx", frame, value(result, "cx"), value(result, "cy"), imageSize);
        rotation(labelId, frame, raw, result);
    }

    private static void points(String kind, String labelId, int frame, Map<String, Object> raw, int[] imageSize, Map<String, Object> result) {
        var isCuboid = "cuboid2d".equals(kind);
        int least = isCuboid ? 8 : "polygon2d".equals(kind) ? 3 : "polyline2d".equals(kind) ? 2 : 1;
        var points = ring(labelId, "points", frame, raw.get("points"), least, isCuboid ? null : imageSize);
        if (isCuboid) {
            if (points.size() != 8) {
                throw invalid(labelId, "points", frame, "The cuboid needs exactly 8 corners");
            }
            // Corners behind the edge of the image are normal here, but the middle must be on it.
            var middle = middle(Map.of("points", points));
            requireInside(labelId, "points", frame, middle[0], middle[1], imageSize);
        }
        result.put("points", points);
        if ("polygon2d".equals(kind)) {
            requireArea(labelId, "points", frame, points);
            var holes = raw.get("holes") == null ? List.of() : raw.get("holes");
            if (!(holes instanceof List) || ((List<?>) holes).size() > MAX_POINTS) {
                throw invalid(labelId, "holes", frame, "Expected a list of holes");
            }
            var stored = new ArrayList<List<List<Number>>>();
            for (var hole : (List<?>) holes) {
                var ring = ring(labelId, "holes", frame, hole, 3, imageSize);
                requireArea(labelId, "holes", frame, ring);
                stored.add(ring);
            }
            if (!stored.isEmpty()) {
                result.put("holes", stored);
            }
        }
    }

    private static List<List<Number>> ring(String labelId, String field, int frame, Object value, int least, int[] imageSize) {
        if (!(value instanceof List) || ((List<?>) value).size() > MAX_POINTS) {
            throw invalid(labelId, field, frame, "Expected a list of at most " + MAX_POINTS + " points");
        }
        var points = new ArrayList<List<Number>>();
        var distinct = new HashSet<List<Double>>();
        for (var item : (List<?>) value) {
            var point = vector(labelId, field, frame, item, 2);
            double x = point.get(0).doubleValue(), y = point.get(1).doubleValue();
            if (imageSize != null) {
                requireInside(labelId, field, frame, x, y, imageSize);
            }
            distinct.add(List.of(x, y));
            points.add(point);
        }
        if (distinct.size() < least) {
            throw invalid(labelId, field, frame, "At least " + least + " different points are required");
        }
        return points;
    }

    private static void requireArea(String labelId, String field, int frame, List<List<Number>> ring) {
        double area = 0;
        var last = ring.get(ring.size() - 1);
        for (var point : ring) {
            area += last.get(0).doubleValue() * point.get(1).doubleValue() - point.get(0).doubleValue() * last.get(1).doubleValue();
            last = point;
        }
        if (Math.abs(area) / 2 < UNIT) {
            throw invalid(labelId, field, frame, "The polygon has no area");
        }
    }

    /**
     * Middle of a shape on an image, null for 3D and for a tag.
     */
    static double[] middle(Map<String, Object> keyframe) {
        if (keyframe.get("cx") != null) {
            return new double[]{value(keyframe, "cx"), value(keyframe, "cy")};
        }
        if (keyframe.get("x") != null) {
            return new double[]{value(keyframe, "x") + value(keyframe, "w") / 2, value(keyframe, "y") + value(keyframe, "h") / 2};
        }
        if (keyframe.get("points") == null) {
            return null;
        }
        var middle = new double[2];
        for (int i = 0; i < 2; i++) {
            int axis = i;
            middle[i] = ((List<?>) keyframe.get("points")).stream().mapToDouble(point -> ((Number) ((List<?>) point).get(axis)).doubleValue()).average().orElse(0);
        }
        return middle;
    }

    private static void box3d(String labelId, int frame, Map<String, Object> raw, Map<String, Object> result) {
        result.put("center", vector(labelId, "center", frame, raw.get("center"), 3));
        var rotation = vector(labelId, "rotation", frame, raw.get("rotation"), 4);
        var norm = Math.sqrt(rotation.stream().mapToDouble(n -> n.doubleValue() * n.doubleValue()).sum());
        if (Math.abs(norm - 1) > UNIT) {
            throw invalid(labelId, "rotation", frame, "The quaternion [w, x, y, z] must have length 1");
        }
        result.put("rotation", rotation);
        if (raw.containsKey("size")) {
            result.put("size", size(labelId, frame, raw.get("size")));
        }
    }

    static List<Number> size(String labelId, Integer frame, Object value) {
        var size = vector(labelId, "size", frame, value, 3);
        if (size.stream().anyMatch(n -> n.doubleValue() <= 0)) {
            throw invalid(labelId, "size", frame, "The box needs a positive size");
        }
        return size;
    }

    private static List<Number> vector(String labelId, String field, Integer frame, Object value, int length) {
        if (!(value instanceof List) || ((List<?>) value).size() != length) {
            throw invalid(labelId, field, frame, "Expected " + length + " numbers");
        }
        var numbers = new ArrayList<Number>();
        ((List<?>) value).forEach(item -> numbers.add(number(labelId, field, frame, item)));
        return numbers;
    }

    private static Number number(String labelId, String field, Integer frame, Object value) {
        if (!(value instanceof Number) || !Double.isFinite(((Number) value).doubleValue())) {
            throw invalid(labelId, field, frame, "Expected a finite number");
        }
        return (Number) value;
    }

    private static double value(Map<String, Object> map, String key) {
        return ((Number) map.get(key)).doubleValue();
    }
}
