package ai.basic.x1.usecase.vam;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Working time of accepted labels by kind and source (FR-34). Plain calculation, so it can be checked without a database.
 */
final class VamWorkTimes {

    private VamWorkTimes() {
    }

    /**
     * One saved label with the time of all its changes. begun and ended are the events that created and deleted it, ended is null
     * for a label that is still there. ms is null when at least one change was not measured.
     */
    static final class Row {
        final String object;
        final String kind;
        final String source;
        final long begun;
        final Long ended;
        final Long ms;

        Row(String object, String kind, String source, long begun, Long ended, Long ms) {
            this.object = object;
            this.kind = kind;
            this.source = source;
            this.begun = begun;
            this.ended = ended;
            this.ms = ms;
        }
    }

    /**
     * Repainting a mask deletes its label and creates another one in the same save, so the time of both belongs to the mask that stays.
     * A mask that is drawn again in a later save is new work, and the deleted one is discarded.
     * An object with no label left is discarded work and counts in no median.
     *
     * @param rows in the order the labels were created
     */
    static Map<String, Object> summary(Collection<Row> rows) {
        var objects = new ArrayList<List<Row>>();
        // What was deleted, by object and event, until the label that took its place is found.
        var replaced = new HashMap<String, List<Row>>();
        for (var row : rows) {
            var parts = replaced.remove(row.object + " " + row.begun);
            if (parts == null) {
                parts = new ArrayList<>();
                objects.add(parts);
            }
            parts.add(row);
            if (row.ended != null) {
                replaced.put(row.object + " " + row.ended, parts);
            }
        }
        var groups = new TreeMap<String, Map<String, Object>>();
        var times = new TreeMap<String, List<Long>>();
        int discarded = 0;
        int discardedUnmeasured = 0;
        long discardedMs = 0;
        for (var parts : objects) {
            var kept = parts.get(parts.size() - 1);
            boolean measured = parts.stream().allMatch(row -> row.ms != null);
            long ms = parts.stream().mapToLong(row -> row.ms == null ? 0 : row.ms).sum();
            if (kept.ended != null) {
                discarded++;
                discardedUnmeasured += measured ? 0 : 1;
                discardedMs += measured ? ms : 0;
                continue;
            }
            var key = kept.kind + " " + kept.source;
            var group = groups.computeIfAbsent(key, k -> result("kind", kept.kind, "source", kept.source, "labels", 0));
            group.merge("labels", 1, (a, b) -> (Integer) a + (Integer) b);
            var measuredTimes = times.computeIfAbsent(key, k -> new ArrayList<>());
            if (measured) {
                measuredTimes.add(ms);
            }
        }
        groups.forEach((key, group) -> {
            var measured = times.get(key);
            group.put("measured", measured.size());
            group.put("median_ms", median(measured));
            group.put("total_ms", measured.isEmpty() ? null : measured.stream().mapToLong(Long::longValue).sum());
        });
        return result("groups", new ArrayList<>(groups.values()),
                "discarded", result("labels", discarded, "unmeasured", discardedUnmeasured, "total_ms", discarded > discardedUnmeasured ? discardedMs : null));
    }

    /**
     * @return the middle value, the mean of the two middle ones for an even count, null without values
     */
    static Long median(List<Long> values) {
        if (values.isEmpty()) {
            return null;
        }
        var sorted = new ArrayList<>(values);
        Collections.sort(sorted);
        int half = sorted.size() / 2;
        return sorted.size() % 2 == 1 ? sorted.get(half) : Math.round((sorted.get(half - 1) + sorted.get(half)) / 2.0);
    }
}
