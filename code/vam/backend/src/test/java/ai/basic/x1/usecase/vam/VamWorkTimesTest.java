package ai.basic.x1.usecase.vam;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class VamWorkTimesTest {

    private static VamWorkTimes.Row row(String object, String source, boolean deleted, Long ms) {
        return new VamWorkTimes.Row(object, "mask2d", source, deleted, ms);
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
        var group = groups(row("a", "manual", false, 2000L), row("b", "manual", false, null), row("c", "ai", false, null));
        assertEquals(Map.of("kind", "mask2d", "source", "manual", "labels", 2, "measured", 1, "median_ms", 2000L, "total_ms", 2000L), group.get(1));
        assertEquals(1, group.get(0).get("labels"));
        assertNull(group.get(0).get("median_ms"));
        assertNull(group.get(0).get("total_ms"));
    }

    @Test
    void repaintedMaskKeepsItsEarlierTime() {
        var group = groups(row("a", "ai", true, 3000L), row("a", "manual", false, 1000L));
        assertEquals(1, group.size());
        assertEquals("manual", group.get(0).get("source"));
        assertEquals(4000L, group.get(0).get("median_ms"));
    }

    @Test
    void deletedWorkIsApart() {
        var all = VamWorkTimes.summary(List.of(row("a", "manual", true, 5000L), row("b", "manual", true, null)));
        assertEquals(List.of(), all.get("groups"));
        assertEquals(Map.of("labels", 2, "unmeasured", 1, "total_ms", 5000L), all.get("discarded"));
    }
}
