package ai.basic.x1.usecase.vam;

import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Edges of the rules. Rates on real tracks are measured by code/tests/qc.
 */
class VamQualityRulesTest {

    private static final int LAST = 9;

    @Test
    void acceptsASteadyDriveSeenFromATurningVehicle() {
        var timeline = timeline();
        // The vehicle turns 10 degrees a frame, so the box turns in its frame and stands still in the world.
        var label = track("a", "vehicle");
        for (int f = 0; f <= LAST; f++) {
            timeline.poses.put(f, Map.of("world_from_vehicle", turned(10 * f)));
            var back = Math.toRadians(-10 * f);
            key(label, f, 10 * Math.cos(back), 10 * Math.sin(back), -10 * f);
        }
        assertEquals(List.of(), told(List.of(label), timeline, true));
    }

    @Test
    void namesTheOneBoxThatDoesNotFit() {
        assertEquals(List.of("heading 4"), told(List.of(drive("a", f -> 0., f -> f == 4 ? 180. : 0)), timeline(), true));
        assertEquals(List.of("heading 0"), told(List.of(drive("a", f -> 0., f -> f == 0 ? 180. : 0)), timeline(), true));
        assertEquals(List.of("position 4"), told(List.of(drive("a", f -> f == 4 ? 3. : 0, f -> 0.)), timeline(), true));
        // From frame 6 on the number belongs to another object.
        assertEquals(List.of("position 6"), told(List.of(drive("a", f -> f >= 6 ? 8. : 0, f -> 0.)), timeline(), true));
    }

    @Test
    void takesTheShortWayAroundTheCircle() {
        assertEquals(List.of(), told(List.of(drive("a", f -> 0., f -> f % 2 == 0 ? 179. : -179)), timeline(), true));
    }

    @Test
    void doesNotCompareAcrossATimeOutsideTheScene() {
        var label = drive("a", f -> f >= 6 ? 30. : 0, f -> f >= 6 ? 90. : 0);
        keys(label).set(5, new LinkedHashMap<>(Map.of("frame", 5, "outside", true, "occluded", false)));
        assertEquals(List.of(), told(List.of(label), timeline(), true));
    }

    @Test
    void tellsWhatItCouldNotCheck() {
        var timeline = timeline();
        timeline.poses.put(3, null);
        var label = drive("a", f -> 0., f -> 0.);
        assertEquals(List.of(3), VamQualityRules.unchecked(List.of(label), timeline));
        assertEquals(List.of(), told(List.of(label), timeline, true));
        keys(label).get(7).put("rotation", List.of(Math.sqrt(.5), 0., -Math.sqrt(.5), 0.));
        assertEquals(List.of("no_heading 7"), told(List.of(label), timeline, true));
        // The heading of one box can be read without the pose.
        timeline.poses.put(7, null);
        assertEquals(List.of("no_heading 7"), told(List.of(label), timeline, true));
        // A frame where the object is out of the scene has nothing to check.
        keys(label).set(3, new LinkedHashMap<>(Map.of("frame", 3, "outside", true, "occluded", false)));
        assertEquals(List.of(7), VamQualityRules.unchecked(List.of(label), timeline));
    }

    @Test
    void comparesSizesWithTheUsualOne() {
        var label = drive("a", f -> 0., f -> 0.);
        keys(label).get(2).put("size", List.of(4.5, 2.3, 1.5));
        assertEquals(List.of("size 2"), told(List.of(label), timeline(), true));
        // Just under 10 percent is accepted, and so are a few centimetres of a thin object.
        keys(label).get(2).put("size", List.of(4.94, 2., 1.5));
        assertEquals(List.of(), told(List.of(label), timeline(), true));
        data(label).put("size", List.of(.1, 2., 1.5));
        keys(label).get(2).put("size", List.of(.14, 2., 1.5));
        assertEquals(List.of(), told(List.of(label), timeline(), true));
    }

    @Test
    void findsOneObjectWithTwoNumbers() {
        var one = drive("a", f -> 0., f -> 0.);
        var other = track("b", "vehicle");
        key(other, 6, 16.2, 0, 0);
        assertEquals(List.of("same_place 6"), told(List.of(one, other), timeline(), false));
        // Kept after its last key frame, it is left behind by the first one.
        assertEquals(List.of("same_place 6"), told(List.of(one, other), timeline(), true));
        other.put("class", "sign");
        assertEquals(List.of(), told(List.of(one, other), timeline(), true));
    }

    @Test
    void comparesImageBoxesOnOneCameraOnly() {
        var one = image("a", "FRONT", 100);
        assertEquals(List.of("same_place 1"), told(List.of(one, image("b", "FRONT", 101)), timeline(), false));
        assertEquals(List.of(), told(List.of(one, image("b", "SIDE_LEFT", 101)), timeline(), false));
        assertEquals(List.of(), told(List.of(one, image("b", "FRONT", 120)), timeline(), false));
        // A number stays with one class on every camera.
        var same = image("a", "SIDE_LEFT", 100);
        same.put("class", "cyclist");
        assertEquals(List.of("class 1"), told(List.of(one, same), timeline(), false));
    }

    @Test
    void doesNotBlameOneOfThreeBoxes() {
        var label = track("a", "vehicle");
        key(label, 0, 10, 0, 0);
        key(label, 1, 10, 0, 0);
        key(label, 2, 13, 0, 0);
        var found = VamQualityRules.check(List.of(label), timeline(), true, 0, LAST);
        assertEquals(1, found.size());
        assertEquals("The boxes on frames 0, 1 and 2 are not on one path. One of them is about 3.0 m off", found.get(0).get("message"));
    }

    @Test
    void givesBothSizesOfTwoKeyFrames() {
        var label = track("a", "vehicle");
        key(label, 0, 10, 0, 0);
        key(label, 5, 10, 0, 0);
        keys(label).get(1).put("size", List.of(3., 2., 1.5));
        assertEquals("The length is 4.50 m on frame 0, but 3.00 m on frame 5", VamQualityRules.check(List.of(label), timeline(), true, 0, LAST).get(0).get("message"));
    }

    @Test
    void looksAtTheTurnOfImageBoxes() {
        // 80 x 60 around (140, 130). A quarter turn of a 60 x 80 box is the same shape.
        var one = image("a", "FRONT", 100);
        assertEquals(List.of(), told(List.of(one, turnedImage(100, 100, 80, 60, 90)), timeline(), false));
        assertEquals(List.of("same_place 1"), told(List.of(one, turnedImage(110, 90, 60, 80, 90)), timeline(), false));
        assertEquals(List.of("same_place 1"), told(List.of(one, turnedImage(100, 100, 80, 60, 180)), timeline(), false));
    }

    private static Map<String, Object> turnedImage(int x, int y, int w, int h, int degrees) {
        var label = image("b", "FRONT", 0);
        data(label).put("keyframes", List.of(Map.of("frame", 1, "x", x, "y", y, "w", w, "h", h, "rotation", degrees, "outside", false, "occluded", false)));
        return label;
    }

    private interface At {
        double at(int frame);
    }

    /**
     * 10 m/s ahead of a vehicle that stands still
     */
    private static Map<String, Object> drive(String id, At aside, At heading) {
        var label = track(id, "vehicle");
        for (int f = 0; f <= LAST; f++) {
            key(label, f, 10 + f, aside.at(f), heading.at(f));
        }
        return label;
    }

    private static List<String> told(List<Map<String, Object>> labels, VamInterpolation.Timeline timeline, boolean interpolate) {
        return VamQualityRules.check(labels, timeline, interpolate, 0, LAST).stream().map(item -> item.get("code") + " " + item.get("frame")).collect(Collectors.toList());
    }

    private static VamInterpolation.Timeline timeline() {
        var timeline = new VamInterpolation.Timeline();
        for (int f = 0; f <= LAST; f++) {
            timeline.times.put(f, 1000000L + f * 100000L);
            timeline.poses.put(f, Map.of("world_from_vehicle", turned(0)));
        }
        return timeline;
    }

    private static List<List<Double>> turned(double degrees) {
        double c = Math.cos(Math.toRadians(degrees)), s = Math.sin(Math.toRadians(degrees));
        return List.of(List.of(c, -s, 0., 0.), List.of(s, c, 0., 0.), List.of(0., 0., 1., 0.), List.of(0., 0., 0., 1.));
    }

    private static Map<String, Object> track(String id, String name) {
        return label(id, name, "box3d", new LinkedHashMap<>(Map.of("size", List.of(4.5, 2., 1.5), "keyframes", new ArrayList<>(), "excluded_frames", List.of())));
    }

    private static Map<String, Object> image(String id, String camera, int x) {
        var shape = Map.of("frame", 1, "x", x, "y", 100, "w", 80, "h", 60, "outside", false, "occluded", false);
        return label(id, "vehicle", "box2d", new LinkedHashMap<>(Map.of("camera", camera, "keyframes", List.of(shape), "excluded_frames", List.of())));
    }

    private static Map<String, Object> label(String id, String name, String kind, Map<String, Object> data) {
        return new LinkedHashMap<>(Map.of("id", id + data.get("camera"), "track", id, "class", name, "kind", kind, "data", data));
    }

    private static void key(Map<String, Object> label, int frame, double x, double y, double degrees) {
        double half = Math.toRadians(degrees) / 2;
        keys(label).add(new LinkedHashMap<>(Map.of("frame", frame, "center", List.of(x, y, 1.), "rotation", List.of(Math.cos(half), 0., 0., Math.sin(half)), "outside", false, "occluded", false)));
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> data(Map<String, Object> label) {
        return (Map<String, Object>) label.get("data");
    }

    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> keys(Map<String, Object> label) {
        return (List<Map<String, Object>>) data(label).get("keyframes");
    }
}
