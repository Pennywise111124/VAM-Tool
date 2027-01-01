package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamTrackLinkRequest;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Says which object of a task is the same as an object of the task right after it. Labels, revisions and accepted versions stay
 * as they are, so a link can be made in every state of the tasks. An export has the links of the tasks it contains.
 */
@Service
public class VamTrackLinkUseCase {

    private static final String TIME = "'%Y-%m-%dT%H:%i:%s.%fZ'";
    /**
     * A map belongs to its whole segment, so its task is never split.
     */
    private static final Set<String> KINDS = Set.of("box2d", "mask2d", "box3d", "points3d");

    /**
     * Parts of a label that say nothing about where it is
     */
    private static final Set<String> NOTES = Set.of("occluded", "attributes", "z", "group");

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamLabelUseCase labels;

    /**
     * Tasks of one kind where the second begins on the frame after the first
     */
    @Transactional(readOnly = true)
    public List<Map<String, Object>> pairs(long projectId, long userId) {
        access.requireManager(projectId, userId);
        var pairs = new ArrayList<Map<String, Object>>();
        jdbc.queryForList("SELECT s.id AS sequence_id, s.source_key, a.kind, a.id AS a_id, a.first_idx AS a_first, a.last_idx AS a_last, a.state AS a_state, " +
                        "b.id AS b_id, b.first_idx AS b_first, b.last_idx AS b_last, b.state AS b_state, " +
                        "(SELECT COUNT(*) FROM vam_track_link k WHERE k.left_task = a.id AND k.right_task = b.id AND k.is_current = 1) AS linked " +
                        "FROM vam_task a JOIN vam_sequence s ON s.id = a.sequence_id JOIN vam_task b ON b.sequence_id = a.sequence_id AND b.kind = a.kind AND b.first_idx = a.last_idx + 1 " +
                        "WHERE s.project_id = :p AND a.kind IN (:k) AND a.state <> 'cancelled' AND b.state <> 'cancelled' ORDER BY s.id, a.kind, a.first_idx, a.id, b.id", Map.of("p", projectId, "k", KINDS))
                .forEach(row -> pairs.add(result("sequence_id", row.get("sequence_id"), "source_key", row.get("source_key"), "kind", row.get("kind"),
                        "left", side(row, "a"), "right", side(row, "b"), "linked", row.get("linked"))));
        return pairs;
    }

    private static Map<String, Object> side(Map<String, Object> row, String name) {
        return result("task_id", row.get(name + "_id"), "first_idx", row.get(name + "_first"), "last_idx", row.get(name + "_last"), "state", row.get(name + "_state"));
    }

    @Transactional(readOnly = true)
    public Map<String, Object> pair(long projectId, long leftId, long rightId, long userId) {
        access.requireManager(projectId, userId);
        return view(neighbours(projectId, leftId, rightId, userId), userId);
    }

    /**
     * Writes all links or none.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> link(long projectId, VamTrackLinkRequest request, long userId) {
        lock(request.getLeftTask(), request.getRightTask());
        access.requireManager(projectId, userId);
        var tasks = neighbours(projectId, request.getLeftTask(), request.getRightTask(), userId);
        add(tasks[0].getId(), tasks[1].getId(), request.getLinks().stream().map(pair -> new String[]{pair.getLeftTrack(), pair.getRightTrack()}).collect(Collectors.toList()), userId);
        return view(tasks, userId);
    }

    /**
     * Also when a task was cancelled or a track is gone since then, so that no link stays forever.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> remove(long projectId, long linkId, long userId) {
        access.requireManager(projectId, userId);
        var rows = jdbc.queryForList("SELECT k.left_task, k.right_task FROM vam_track_link k JOIN vam_task t ON t.id = k.left_task JOIN vam_sequence s ON s.id = t.sequence_id " +
                "WHERE k.id = :k AND s.project_id = :p", Map.of("k", linkId, "p", projectId));
        if (rows.isEmpty()) {
            throw VamErrors.forbidden();
        }
        jdbc.update("UPDATE vam_track_link SET removed_by = :u, removed_at = UTC_TIMESTAMP(6) WHERE id = :k AND removed_at IS NULL", Map.of("u", userId, "k", linkId));
        return view(new VamTask[]{task(rows.get(0).get("left_task"), userId), task(rows.get(0).get("right_task"), userId)}, userId);
    }

    /**
     * Links that hold between the accepted versions of an export.
     *
     * @param classes class of every object by task and object id, as they were accepted
     */
    List<Map<String, Object>> among(Map<Long, Map<String, Object>> classes) {
        var links = new ArrayList<Map<String, Object>>();
        jdbc.queryForList("SELECT left_task, left_track, right_task, right_track FROM vam_track_link WHERE left_task IN (:t) AND right_task IN (:t) AND is_current = 1 ORDER BY left_task, right_task, id",
                Map.of("t", classes.keySet())).forEach(row -> {
            var left = classes.get((Long) row.get("left_task")).get(row.get("left_track"));
            if (left != null && left.equals(classes.get((Long) row.get("right_task")).get(row.get("right_track")))) {
                links.add(result("left", result("task", row.get("left_task"), "track", row.get("left_track")), "right", result("task", row.get("right_task"), "track", row.get("right_track"))));
            }
        });
        return links;
    }

    /**
     * Link of a package. The caller has just created both tasks.
     */
    void restore(VamTask left, String leftTrack, VamTask right, String rightTrack, long userId) {
        requireNeighbours(left, right);
        add(left.getId(), right.getId(), List.<String[]>of(new String[]{leftTrack, rightTrack}), userId);
    }

    /**
     * What is at the ends of a task before a save. Empty when no object of the task is linked, as in most tasks.
     *
     * @return labels at the first and at the last frame, by the column of the link that names their object
     */
    Map<String, List<Map<String, Object>>> linked(VamTask task, long userId) {
        var ends = new LinkedHashMap<String, List<Map<String, Object>>>();
        for (var side : List.of("left", "right")) {
            if (!jdbc.queryForList("SELECT 1 FROM vam_track_link WHERE " + side + "_task = :t AND is_current = 1 LIMIT 1", Map.of("t", task.getId())).isEmpty()) {
                ends.put(side, visible(task, "left".equals(side) ? task.getLastIdx() : task.getFirstIdx(), userId));
            }
        }
        return ends;
    }

    /**
     * After a save: an object that was split or merged has another id at the end of the task, so its link goes to that id.
     * It has to be at the same place there as before, and nothing is guessed when there are two such objects.
     */
    void follow(VamTask task, Map<String, List<Map<String, Object>>> ends, long userId) {
        var moves = new TreeMap<Long, Map<String, Object>>();
        ends.forEach((side, before) -> {
            var after = visible(task, "left".equals(side) ? task.getLastIdx() : task.getFirstIdx(), userId);
            var now = after.stream().map(label -> label.get("track")).collect(Collectors.toSet());
            var taken = new HashSet<Object>();
            var then = before.stream().map(label -> label.get("track")).collect(Collectors.toSet());
            for (var old : before) {
                if (now.contains(old.get("track"))) {
                    continue;
                }
                var next = after.stream().filter(label -> !then.contains(label.get("track")) && isSame(old, label)).map(label -> label.get("track")).distinct().collect(Collectors.toList());
                // Two objects at the same place that became one: only the first keeps its link, an object has one link to a task.
                if (next.size() == 1 && taken.add(next.get(0))) {
                    held(side, task.getId(), old.get("track"), next.get(0)).forEach(link -> moves.computeIfAbsent(link, key -> new LinkedHashMap<>()).put(side, next.get(0)));
                }
            }
        });
        // By id, the same order for both tasks of a pair. The row is changed in place: a new one would wait for the other task, whose annotator may be saving as well.
        moves.forEach((link, tracks) -> tracks.forEach((side, track) ->
                jdbc.update("UPDATE vam_track_link SET " + side + "_track = :n WHERE id = :k AND is_current = 1", Map.of("n", track, "k", link))));
    }

    /**
     * Links of an object, without those to a task that the new object is already linked to. That one keeps its own link.
     */
    private List<Long> held(String side, long taskId, Object from, Object to) {
        var other = "left".equals(side) ? "right_task" : "left_task";
        return jdbc.queryForList("SELECT k.id FROM vam_track_link k WHERE k." + side + "_task = :t AND k." + side + "_track = :f AND k.is_current = 1 AND NOT EXISTS " +
                "(SELECT 1 FROM vam_track_link o WHERE o." + side + "_task = :t AND o." + side + "_track = :n AND o." + other + " = k." + other + " AND o.is_current = 1) ORDER BY k.id",
                Map.of("t", taskId, "f", from, "n", to), Long.class);
    }

    private static boolean isSame(Map<String, Object> one, Map<String, Object> other) {
        var shape = new HashSet<>(map(one.get("data")).keySet());
        shape.addAll(map(other.get("data")).keySet());
        shape.removeAll(NOTES);
        return List.of("kind", "class", "camera").stream().allMatch(key -> Objects.equals(one.get(key), other.get(key)))
                && shape.stream().allMatch(key -> isNear(map(one.get("data")).get(key), map(other.get("data")).get(key)));
    }

    /**
     * A box that was computed is rounded when it becomes a key frame.
     */
    private static boolean isNear(Object one, Object other) {
        if (one instanceof List && other instanceof List) {
            var a = (List<?>) one;
            var b = (List<?>) other;
            return a.size() == b.size() && IntStream.range(0, a.size()).allMatch(i -> isNear(a.get(i), b.get(i)));
        }
        return one instanceof Number && other instanceof Number ? Math.abs(((Number) one).doubleValue() - ((Number) other).doubleValue()) < 0.02 : Objects.equals(one, other);
    }

    private void lock(long left, long right) {
        jdbc.queryForList("SELECT id FROM vam_task WHERE id IN (:t) ORDER BY id FOR UPDATE", Map.of("t", new TreeSet<>(List.of(left, right))));
    }

    private void add(long left, long right, List<String[]> pairs, long userId) {
        var known = List.of(classes(left), classes(right));
        var taken = List.of(new HashSet<String>(), new HashSet<String>());
        links(left, right).forEach(row -> {
            taken.get(0).add((String) row.get("left_track"));
            taken.get(1).add((String) row.get("right_track"));
        });
        for (var pair : pairs) {
            var where = result("left_track", pair[0], "right_track", pair[1]);
            for (int i = 0; i < 2; i++) {
                if (!known.get(i).containsKey(pair[i])) {
                    throw VamErrors.state("The object " + pair[i] + " is not in task " + (i == 0 ? left : right), where);
                }
                if (!taken.get(i).add(pair[i])) {
                    throw VamErrors.state("The object " + pair[i] + " of task " + (i == 0 ? left : right) + " is already linked", where);
                }
            }
            if (!known.get(0).get(pair[0]).equals(known.get(1).get(pair[1]))) {
                throw VamErrors.state("The objects " + pair[0] + " and " + pair[1] + " have different classes", where);
            }
        }
        jdbc.batchUpdate("INSERT INTO vam_track_link (left_task, left_track, right_task, right_track, created_by, created_at) VALUES (:l, :lt, :r, :rt, :u, UTC_TIMESTAMP(6))",
                pairs.stream().map(pair -> new MapSqlParameterSource().addValue("l", left).addValue("lt", pair[0]).addValue("r", right).addValue("rt", pair[1]).addValue("u", userId)).toArray(MapSqlParameterSource[]::new));
    }

    private VamTask task(Object id, long userId) {
        return access.requireTask((Long) id, userId, false);
    }

    private VamTask[] neighbours(long projectId, long leftId, long rightId, long userId) {
        var left = task(leftId, userId);
        var right = task(rightId, userId);
        if (left.getProjectId() != projectId || right.getProjectId() != projectId) {
            throw VamErrors.forbidden();
        }
        requireNeighbours(left, right);
        return new VamTask[]{left, right};
    }

    private static void requireNeighbours(VamTask left, VamTask right) {
        if (left.getSequenceId() != right.getSequenceId() || !left.getKind().equals(right.getKind()) || !KINDS.contains(left.getKind())
                || right.getFirstIdx() != left.getLastIdx() + 1 || "cancelled".equals(left.getState()) || "cancelled".equals(right.getState())) {
            throw VamErrors.state("The second task must have the same kind and begin on the frame after the first", Map.of("left_task", left.getId(), "right_task", right.getId()));
        }
    }

    private List<Map<String, Object>> links(long left, long right) {
        return jdbc.queryForList("SELECT k.id AS link_id, k.left_track, k.right_track, k.created_by, u.nickname AS created_by_name, DATE_FORMAT(k.created_at, " + TIME + ") AS created_at " +
                "FROM vam_track_link k LEFT JOIN `user` u ON u.id = k.created_by WHERE k.left_task = :l AND k.right_task = :r AND k.is_current = 1 ORDER BY k.id", Map.of("l", left, "r", right));
    }

    /**
     * Class of every object of a task by its id
     */
    private Map<String, Object> classes(long taskId) {
        var classes = new LinkedHashMap<String, Object>();
        jdbc.queryForList("SELECT track_id, class_key FROM vam_label_ref WHERE task_id = :t AND track_id IS NOT NULL AND deleted_at IS NULL ORDER BY id", Map.of("t", taskId))
                .forEach(row -> classes.putIfAbsent((String) row.get("track_id"), row.get("class_key")));
        return classes;
    }

    private Map<String, Object> view(VamTask[] tasks, long userId) {
        var left = tasks[0];
        var right = tasks[1];
        var leftEdge = visible(left, left.getLastIdx(), userId);
        var rightEdge = visible(right, right.getFirstIdx(), userId);
        var leftTracks = tracks(left, leftEdge);
        var rightTracks = tracks(right, rightEdge);
        var links = links(left.getId(), right.getId());
        var usedLeft = new HashSet<Object>();
        var usedRight = new HashSet<Object>();
        for (var link : links) {
            usedLeft.add(link.get("left_track"));
            usedRight.add(link.get("right_track"));
            var one = leftTracks.get((String) link.get("left_track"));
            var other = rightTracks.get((String) link.get("right_track"));
            link.put("problem", one == null || other == null ? "missing" : one.get("class").equals(other.get("class")) ? null : "class");
        }
        var suggestions = new ArrayList<Map<String, Object>>();
        for (var match : VamTrackMatch.match(free(expected(left, leftEdge, right.getFirstIdx(), userId), usedLeft), free(places(right, rightEdge, right.getFirstIdx()), usedRight))) {
            suggestions.add(result("left_track", match.left, "right_track", match.right, "distance_m", match.cloud ? match.value : null, "overlap", match.cloud ? null : match.value));
        }
        return result("kind", left.getKind(),
                "left", result("task_id", left.getId(), "frame", left.getLastIdx(), "tracks", new ArrayList<>(leftTracks.values())),
                "right", result("task_id", right.getId(), "frame", right.getFirstIdx(), "tracks", new ArrayList<>(rightTracks.values())),
                "links", links, "suggestions", suggestions);
    }

    private static List<VamTrackMatch.Place> free(List<VamTrackMatch.Place> places, Set<Object> used) {
        return places.stream().filter(place -> !used.contains(place.track)).collect(Collectors.toList());
    }

    /**
     * Labels with an object id that can be seen on a frame, each with its camera
     */
    private List<Map<String, Object>> visible(VamTask task, int frame, long userId) {
        var seen = new ArrayList<Map<String, Object>>();
        var cameras = new HashMap<Object, Object>();
        jdbc.queryForList("SELECT l.external_id, JSON_UNQUOTE(JSON_EXTRACT(v.payload, '$.data.camera')) AS camera FROM vam_label_ref l " +
                        "JOIN vam_label_version v ON v.label_id = l.id AND v.rev = l.rev WHERE l.task_id = :t AND l.track_id IS NOT NULL AND l.deleted_at IS NULL", Map.of("t", task.getId()))
                .forEach(row -> cameras.put(row.get("external_id"), row.get("camera")));
        for (var item : (List<?>) labels.read(task.getId(), frame, false, userId).get("labels")) {
            var label = map(item);
            if (label.get("track") != null && label.get("data") != null) {
                label.put("camera", cameras.get(label.get("id")));
                seen.add(label);
            }
        }
        return seen;
    }

    private Map<String, Map<String, Object>> tracks(VamTask task, List<Map<String, Object>> edge) {
        var tracks = new LinkedHashMap<String, Map<String, Object>>();
        jdbc.queryForList("SELECT external_id, track_id, class_key FROM vam_label_ref WHERE task_id = :t AND track_id IS NOT NULL AND deleted_at IS NULL ORDER BY id", Map.of("t", task.getId()))
                .forEach(row -> tracks.computeIfAbsent((String) row.get("track_id"), track -> result("track", track, "class", row.get("class_key"),
                        "label_id", row.get("external_id"), "camera", null, "at_edge", false)));
        for (var label : edge) {
            var track = tracks.get((String) label.get("track"));
            if (track != null && Boolean.FALSE.equals(track.get("at_edge"))) {
                track.put("label_id", label.get("id"));
                track.put("camera", label.get("camera"));
                track.put("at_edge", true);
            }
        }
        return tracks;
    }

    /**
     * Places of the left side moved on to the first frame of the right side. Masks and points have no place without reading their files.
     */
    private List<VamTrackMatch.Place> expected(VamTask task, List<Map<String, Object>> edge, int next, long userId) {
        var places = places(task, edge, next);
        int last = task.getLastIdx();
        if (!"box3d".equals(task.getKind()) || last == task.getFirstIdx() || places.isEmpty()) {
            return places;
        }
        var times = new HashMap<Integer, Long>();
        jdbc.queryForList("SELECT idx, timestamp_us FROM vam_frame WHERE sequence_id = :s AND idx BETWEEN :f AND :n", Map.of("s", task.getSequenceId(), "f", last - 1, "n", next))
                .forEach(row -> times.put((Integer) row.get("idx"), (Long) row.get("timestamp_us")));
        var before = new HashMap<String, double[]>();
        places(task, visible(task, last - 1, userId), next).forEach(place -> before.put(place.track, place.at));
        return places.stream().map(place -> new VamTrackMatch.Place(place.track, place.classKey, place.kind, place.camera,
                VamTrackMatch.ahead(before.get(place.track), times.get(last - 1), place.at, times.get(last), times.get(next)))).collect(Collectors.toList());
    }

    /**
     * @param split first frame of the right side. Both sides use poses only when all frames around it have one.
     */
    private List<VamTrackMatch.Place> places(VamTask task, List<Map<String, Object>> seen, int split) {
        var places = new ArrayList<VamTrackMatch.Place>();
        if (!VamTaskUseCase.BOX_KINDS.contains(task.getKind()) || seen.isEmpty()) {
            return places;
        }
        var poses = new HashMap<Integer, double[][]>();
        if ("box3d".equals(task.getKind())) {
            jdbc.queryForList("SELECT idx, pose FROM vam_frame WHERE sequence_id = :s AND idx BETWEEN :f AND :l", Map.of("s", task.getSequenceId(), "f", split - 2, "l", split))
                    .forEach(row -> poses.put((Integer) row.get("idx"), row.get("pose") == null ? null : VamInterpolation.pose(VamOperations.parse(row.get("pose")))));
        }
        boolean isWorld = poses.values().stream().allMatch(Objects::nonNull);
        for (var label : seen) {
            var shape = map(label.get("data"));
            double[] at;
            if ("box3d".equals(task.getKind())) {
                at = VamInterpolation.vector(shape.get("center"));
                at = isWorld ? VamInterpolation.toWorld(poses.get((Integer) label.get("frame")), at) : at;
            } else {
                at = VamTrackMatch.bounds(shape);
            }
            if (at != null) {
                places.add(new VamTrackMatch.Place((String) label.get("track"), (String) label.get("class"), (String) label.get("kind"), (String) label.get("camera"), at));
            }
        }
        return places;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> map(Object value) {
        return (Map<String, Object>) value;
    }
}
