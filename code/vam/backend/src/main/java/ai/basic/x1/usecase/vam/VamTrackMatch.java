package ai.basic.x1.usecase.vam;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Map;

/**
 * Proposes which objects on both sides of a split are the same one, from where they are on the two frames next to it.
 * A person confirms every proposal.
 */
final class VamTrackMatch {

    /**
     * Metres between where an object should be on the next frame and where the other one is
     */
    private static final double FAR = 2;
    /**
     * Least shared part of two boxes on one image, intersection over union
     */
    private static final double SHARED = 0.3;

    /**
     * An object at the edge of its task: a point in the world for 3D, or left, top, right and bottom on an image
     */
    static class Place {
        final String track;
        final String classKey;
        final String kind;
        final String camera;
        final double[] at;

        Place(String track, String classKey, String kind, String camera, double[] at) {
            this.track = track;
            this.classKey = classKey;
            this.kind = kind;
            this.camera = camera;
            this.at = at;
        }

        boolean isCloud() {
            return at.length == 3;
        }
    }

    static class Match {
        final String left;
        final String right;
        /**
         * Metres in 3D, shared part on an image
         */
        final double value;
        final boolean cloud;

        Match(Place left, Place right, double value) {
            this.left = left.track;
            this.right = right.track;
            this.value = value;
            cloud = left.isCloud();
        }
    }

    private VamTrackMatch() {
    }

    /**
     * Best pairs first, each object in at most one of them.
     */
    static List<Match> match(List<Place> left, List<Place> right) {
        var all = new ArrayList<Match>();
        for (var one : left) {
            for (var other : right) {
                if (!one.classKey.equals(other.classKey) || !one.kind.equals(other.kind) || one.camera != null && !one.camera.equals(other.camera)) {
                    continue;
                }
                double value = one.isCloud() ? distance(one.at, other.at) : shared(one.at, other.at);
                if (one.isCloud() ? value <= FAR : value >= SHARED) {
                    all.add(new Match(one, other, value));
                }
            }
        }
        all.sort(Comparator.comparingDouble(match -> match.cloud ? match.value : -match.value));
        var usedLeft = new HashSet<String>();
        var usedRight = new HashSet<String>();
        var best = new ArrayList<Match>();
        for (var match : all) {
            if (!usedLeft.contains(match.left) && !usedRight.contains(match.right)) {
                usedLeft.add(match.left);
                usedRight.add(match.right);
                best.add(match);
            }
        }
        return best;
    }

    /**
     * Where an object will be when it goes on as it did between the two times. Without an earlier place it stays.
     */
    static double[] ahead(double[] before, long beforeAt, double[] last, long lastAt, long nextAt) {
        if (before == null || lastAt <= beforeAt) {
            return last;
        }
        double part = (double) (nextAt - lastAt) / (lastAt - beforeAt);
        var next = new double[last.length];
        for (int i = 0; i < last.length; i++) {
            next[i] = last[i] + (last[i] - before[i]) * part;
        }
        return next;
    }

    /**
     * Left, top, right and bottom of a shape on an image, null for a tag. The bounds of a turned shape hold all of it.
     */
    static double[] bounds(Map<String, Object> shape) {
        if (shape.get("points") != null) {
            var box = new double[]{Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
            for (var item : (List<?>) shape.get("points")) {
                var point = VamInterpolation.vector(item);
                for (int i = 0; i < 2; i++) {
                    box[i] = Math.min(box[i], point[i]);
                    box[i + 2] = Math.max(box[i + 2], point[i]);
                }
            }
            return box;
        }
        var middle = VamGeometry.middle(shape);
        if (middle == null) {
            return null;
        }
        boolean isEllipse = shape.get("cx") != null;
        double halfWidth = isEllipse ? number(shape, "rx") : number(shape, "w") / 2;
        double halfHeight = isEllipse ? number(shape, "ry") : number(shape, "h") / 2;
        double angle = shape.get("rotation") == null ? 0 : Math.toRadians(number(shape, "rotation"));
        double cos = Math.abs(Math.cos(angle));
        double sin = Math.abs(Math.sin(angle));
        double x = isEllipse ? Math.hypot(halfWidth * cos, halfHeight * sin) : halfWidth * cos + halfHeight * sin;
        double y = isEllipse ? Math.hypot(halfWidth * sin, halfHeight * cos) : halfWidth * sin + halfHeight * cos;
        return new double[]{middle[0] - x, middle[1] - y, middle[0] + x, middle[1] + y};
    }

    private static double distance(double[] a, double[] b) {
        return Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]));
    }

    private static double shared(double[] a, double[] b) {
        double both = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
        double all = area(a) + area(b) - both;
        return all <= 0 ? 0 : both / all;
    }

    private static double area(double[] box) {
        return (box[2] - box[0]) * (box[3] - box[1]);
    }

    private static double number(Map<String, Object> shape, String key) {
        return ((Number) shape.get(key)).doubleValue();
    }
}
