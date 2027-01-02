package ai.basic.x1.usecase.vam;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.LinkedHashMap;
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
     * One saved label with the time of all its changes. ms is null when at least one change was not measured.
     */
    static final class Row {
        final String object;
        final String kind;
        final String source;
        final boolean deleted;
        final Long ms;

        Row(String object, String kind, String source, boolean deleted, Long ms) {
            this.object = object;
            this.kind = kind;
            this.source = source;
            this.deleted = deleted;
            this.ms = ms;
        }
    }

    /**
     * Repainting a mask deletes its label and creates another one, so the time of both belongs to the mask that stays.
     * An object with no label left is discarded work and counts in no median.
     *
     * @param rows in the order the labels were created
     */
    static Map<String, Object> summary(Collection<Row> rows) {
        var objects = new LinkedHashMap<String, List<Row>>();
        rows.forEach(row -> objects.computeIfAbsent(row.object, key -> new ArrayList<>()).add(row));
        var groups = new TreeMap<String, Map<String, Object>>();
        var times = new TreeMap<String, List<Long>>();
        int discarded = 0;
        int discardedUnmeasured = 0;
        long discardedMs = 0;
        for (var parts : objects.values()) {
            var kept = parts.stream().filter(row -> !row.deleted).reduce((first, last) -> last).orElse(null);
            boolean measured = parts.stream().allMatch(row -> row.ms != null);
            long ms = parts.stream().mapToLong(row -> row.ms == null ? 0 : row.ms).sum();
            if (kept == null) {
                discarded++;
                discardedUnmeasured += measured ? 0 : 1;
                discardedMs += ms;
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
                "discarded", result("labels", discarded, "unmeasured", discardedUnmeasured, "total_ms", discardedMs));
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
