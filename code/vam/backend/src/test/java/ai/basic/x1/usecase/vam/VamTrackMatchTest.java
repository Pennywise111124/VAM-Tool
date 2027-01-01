package ai.basic.x1.usecase.vam;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class VamTrackMatchTest {

    private static VamTrackMatch.Place cloud(String track, String classKey, double x) {
        return new VamTrackMatch.Place(track, classKey, "box3d", null, new double[]{x, 0, 0});
    }

    private static VamTrackMatch.Place image(String track, String camera, double x) {
        return new VamTrackMatch.Place(track, "vehicle", "box2d", camera, new double[]{x, 0, x + 10, 10});
    }

    private static List<String> pairs(List<VamTrackMatch.Place> left, List<VamTrackMatch.Place> right) {
        return VamTrackMatch.match(left, right).stream().map(match -> match.left + match.right).collect(Collectors.toList());
    }

    @Test
    void takesTheNearestPairFirstAndEachObjectOnce() {
        assertEquals(List.of("bB", "aA"), pairs(List.of(cloud("a", "vehicle", 0), cloud("b", "vehicle", 1.5)), List.of(cloud("A", "vehicle", 0.4), cloud("B", "vehicle", 1.6))));
        assertEquals(List.of("bA"), pairs(List.of(cloud("a", "vehicle", 0), cloud("b", "vehicle", 1)), List.of(cloud("A", "vehicle", 1))));
    }

    @Test
    void needsTheSameClassAndAtMostTwoMetres() {
        assertEquals(List.of("aA"), pairs(List.of(cloud("a", "vehicle", 0)), List.of(cloud("A", "vehicle", 2))));
        assertEquals(List.of(), pairs(List.of(cloud("a", "vehicle", 0)), List.of(cloud("A", "vehicle", 2.01))));
        assertEquals(List.of(), pairs(List.of(cloud("a", "vehicle", 0)), List.of(cloud("A", "pedestrian", 0))));
    }

    @Test
    void comparesBoxesOfOneCameraByTheirSharedPart() {
        assertEquals(List.of("aB"), pairs(List.of(image("a", "FRONT", 0)), List.of(image("A", "FRONT", 4), image("B", "FRONT", 1))));
        assertEquals(List.of(), pairs(List.of(image("a", "FRONT", 0)), List.of(image("A", "FRONT", 6))));
        assertEquals(List.of(), pairs(List.of(image("a", "FRONT", 0)), List.of(image("A", "SIDE_LEFT", 0))));
    }

    @Test
    void movesAnObjectOnByItsLastStep() {
        assertArrayEquals(new double[]{6, 0, 0}, VamTrackMatch.ahead(new double[]{0, 0, 0}, 0, new double[]{2, 0, 0}, 100, 300));
        assertArrayEquals(new double[]{2, 0, 0}, VamTrackMatch.ahead(null, 0, new double[]{2, 0, 0}, 100, 300));
    }

    @Test
    void boundsHoldTheWholeShape() {
        assertArrayEquals(new double[]{10, 20, 30, 60}, VamTrackMatch.bounds(Map.of("x", 10, "y", 20, "w", 20, "h", 40)), 1e-9);
        assertArrayEquals(new double[]{0, 30, 40, 50}, VamTrackMatch.bounds(Map.of("x", 10, "y", 20, "w", 20, "h", 40, "rotation", 90)), 1e-9);
        assertArrayEquals(new double[]{2, 5, 18, 15}, VamTrackMatch.bounds(Map.of("cx", 10, "cy", 10, "rx", 5, "ry", 8, "rotation", 90)), 1e-9);
        assertArrayEquals(new double[]{1, 2, 9, 7}, VamTrackMatch.bounds(Map.of("points", List.of(List.of(1, 7), List.of(9, 2), List.of(3, 3)))), 1e-9);
        assertNull(VamTrackMatch.bounds(Map.of()));
    }
}
