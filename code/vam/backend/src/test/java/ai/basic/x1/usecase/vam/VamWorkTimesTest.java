package ai.basic.x1.usecase.vam;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class VamWorkTimesTest {

    private static VamWorkTimes.Row row(String object, String source, long begun, Long ended, Long ms) {
        return new VamWorkTimes.Row(object, "mask2d", source, begun, ended, ms);
    }

    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> groups(VamWorkTimes.Row... rows) {
        return (List<Map<String, Object>>) VamWorkTimes.summary(List.of(rows)).get("groups");
    }

    @Test
    void medianOfOddEvenAndNoValues() {
        assertEquals(4000L, VamWorkTimes.median(List.of(2000L, 6000L, 4000L)));
        assertEquals(4000L, VamWorkTimes.median(List.of(2000L, 6000L)));
        assertNull(VamWorkTimes.median(List.of()));
    }

    @Test
    void unmeasuredLabelsAreCountedButNotAsZero() {
        var group = groups(row("a", "manual", 1, null, 2000L), row("b", "manual", 1, null, null), row("c", "ai", 1, null, null));
        assertEquals(Map.of("kind", "mask2d", "source", "manual", "labels", 2, "measured", 1, "median_ms", 2000L, "total_ms", 2000L), group.get(1));
        assertEquals(1, group.get(0).get("labels"));
        assertNull(group.get(0).get("median_ms"));
        assertNull(group.get(0).get("total_ms"));
    }

    @Test
    void repaintedMaskKeepsItsEarlierTime() {
        var group = groups(row("a", "ai", 1, 2L, 3000L), row("a", "manual", 2, 3L, 500L), row("a", "manual", 3, null, 500L));
        assertEquals(1, group.size());
        assertEquals("manual", group.get(0).get("source"));
        assertEquals(4000L, group.get(0).get("median_ms"));
    }

    @Test
    void deletedWorkIsApart() {
        var all = VamWorkTimes.summary(List.of(row("a", "manual", 1, 2L, 5000L), row("b", "manual", 1, 2L, null), row("c", "manual", 1, 2L, 3000L), row("c", "manual", 2, 3L, null)));
        assertEquals(List.of(), all.get("groups"));
        assertEquals(Map.of("labels", 3, "unmeasured", 2, "total_ms", 5000L), all.get("discarded"));
    }

    @Test
    void deletedWorkWithoutATimeIsNotZero() {
        var apart = (Map<?, ?>) VamWorkTimes.summary(List.of(row("a", "manual", 1, 2L, null), row("b", "manual", 1, 2L, null))).get("discarded");
        assertEquals(2, apart.get("unmeasured"));
        assertNull(apart.get("total_ms"));
    }

    @SuppressWarnings("unchecked")
    @Test
    void maskDrawnAgainInALaterSaveIsNewWork() {
        var all = VamWorkTimes.summary(List.of(row("a", "manual", 1, 2L, 3000L), row("a", "manual", 5, null, 1000L)));
        assertEquals(1000L, ((List<Map<String, Object>>) all.get("groups")).get(0).get("median_ms"));
        assertEquals(Map.of("labels", 1, "unmeasured", 0, "total_ms", 3000L), all.get("discarded"));
    }
}
