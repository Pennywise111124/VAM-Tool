package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.Assign;
import ai.basic.x1.adapter.dto.vam.VamRequests.ChangePlan;
import ai.basic.x1.adapter.dto.vam.VamRequests.CreateTask;
import ai.basic.x1.adapter.dto.vam.VamRequests.TaskPlan;
import ai.basic.x1.usecase.exception.UsecaseCode;
import cn.hutool.core.util.StrUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Tasks: creating, assigning and reading them.
 */
@Service
public class VamTaskUseCase {

    static final Set<String> BOX_KINDS = Set.of("box2d", "box3d");

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamOperations operations;
    @Autowired
    private VamSequenceUseCase sequences;
    @Autowired
    private VamLeaseUseCase leases;

    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> create(CreateTask request, long userId) {
        var rows = jdbc.queryForList("SELECT project_id, status FROM vam_sequence WHERE id = :s" + ("lane".equals(request.getKind()) ? " FOR UPDATE" : ""), Map.of("s", request.getSequenceId()));
        if (rows.isEmpty()) {
            throw VamErrors.forbidden();
        }
        access.requireManager((Long) rows.get(0).get("project_id"), userId);
        if (!"ready".equals(rows.get(0).get("status"))) {
            throw VamErrors.state("The segment is not ready", Map.of("sequence_id", request.getSequenceId()));
        }
        int first = request.getFirstIdx();
        int last = request.getLastIdx();
        var frames = jdbc.queryForObject("SELECT COUNT(*) FROM vam_frame WHERE sequence_id = :s AND idx BETWEEN :f AND :l",
                Map.of("s", request.getSequenceId(), "f", first, "l", last), Long.class);
        if (first > last || frames != (long) last - first + 1) {
            throw VamErrors.param("Every frame from first_idx to last_idx must exist in the segment");
        }
        requireOnlyMap(request.getSequenceId(), request.getKind());
        String boxMode = null;
        if (BOX_KINDS.contains(request.getKind())) {
            boxMode = request.getBoxMode() == null ? "interpolate" : request.getBoxMode();
            if (!Set.of("manual", "interpolate").contains(boxMode)) {
                throw VamErrors.param("box_mode must be manual or interpolate");
            }
        } else if (request.getBoxMode() != null) {
            throw VamErrors.param("box_mode is only for box tasks");
        }
        var id = insert(planOf(request), request.getSequenceId(), request.getKind(), first, last, boxMode, userId);
        return result("task_id", id, "state", "unassigned", "task_rev", 1);
    }

    /**
     * A task for the person who opened the data. It has no reviewers yet. For callers that have checked who may do this.
     */
    long start(long sequenceId, String kind, int first, int last, long userId) {
        var id = insert(planOf(new ChangePlan()), sequenceId, kind, first, last, BOX_KINDS.contains(kind) ? "interpolate" : null, userId);
        jdbc.update("INSERT INTO vam_assignment (task_id, user_id, role, from_at) VALUES (:t, :u, 'annotator', UTC_TIMESTAMP(6))", Map.of("t", id, "u", userId));
        jdbc.update("UPDATE vam_task SET state = 'annotating', rev = 2 WHERE id = :t", Map.of("t", id));
        event(id, userId, "assign", "unassigned", "annotating", null, 2, null);
        return id;
    }

    private long insert(MapSqlParameterSource plan, long sequenceId, String kind, int first, int last, String boxMode, long userId) {
        var key = new GeneratedKeyHolder();
        jdbc.update("INSERT INTO vam_task (sequence_id, kind, first_idx, last_idx, box_mode, due_on, priority, note, created_at) VALUES (:s, :k, :f, :l, :b, :d, :p, :n, UTC_TIMESTAMP(6))",
                plan.addValue("s", sequenceId).addValue("k", kind)
                        .addValue("f", first).addValue("l", last).addValue("b", boxMode), key);
        var id = key.getKey().longValue();
        event(id, userId, "create", null, "unassigned", null, 1, null);
        return id;
    }

    /**
     * A segment has one map, so one map task. A cancelled one counts as well, because it can be restored with its labels.
     * Call it while the row of the segment is locked, so that two requests at once cannot both pass.
     * The query locks as well, so it sees tasks that were committed after this transaction began to read.
     */
    void requireOnlyMap(long sequenceId, Object kind) {
        if (!"lane".equals(kind)) {
            return;
        }
        var existing = jdbc.queryForList("SELECT id, state FROM vam_task WHERE sequence_id = :s AND kind = 'lane' ORDER BY id LIMIT 1 FOR UPDATE", Map.of("s", sequenceId));
        if (!existing.isEmpty()) {
            var id = existing.get(0).get("id");
            throw VamErrors.state("The segment already has the HD map task #" + id + ("cancelled".equals(existing.get(0).get("state")) ? ", restore it" : ""),
                    Map.of("sequence_id", sequenceId, "task_id", id));
        }
    }

    /**
     * Sets the annotator and both reviewers. Changing people later needs a reason and ends the current edit lock.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> assign(long taskId, Assign request, long userId) {
        var task = access.requireTask(taskId, userId, true);
        if (!task.isManager()) {
            throw VamErrors.forbidden();
        }
        var earlier = operations.find(taskId, userId, request.getClientOp(), "assign", request);
        if (earlier != null) {
            return earlier;
        }
        var about = Map.<String, Object>of("task_id", taskId);
        if ("accepted".equals(task.getState())) {
            throw VamErrors.locked(UsecaseCode.TASK_ACCEPTED, about);
        }
        if ("cancelled".equals(task.getState())) {
            throw VamErrors.state("Restore the task before you change its people", about);
        }
        if (task.getRev() != request.getTaskRev()) {
            throw VamErrors.conflict(UsecaseCode.STALE_REV, Map.of("task_id", taskId, "current_rev", task.getRev()));
        }
        var wanted = new LinkedHashMap<String, Long>();
        wanted.put("annotator", request.getAnnotator());
        wanted.put("review1", request.getReviewer1());
        wanted.put("review2", request.getReviewer2());
        if (Set.copyOf(wanted.values()).size() != 3) {
            throw VamErrors.state("The annotator and the two reviewers must be three different people", about);
        }
        wanted.forEach((role, person) -> {
            if (!access.roles(task.getProjectId(), person).contains(role)) {
                throw VamErrors.state("User " + person + " does not have the role " + role + " in this project", about);
            }
            if (!"annotator".equals(role) && hasEditedLabels(taskId, person)) {
                throw VamErrors.state("User " + person + " has edited labels of this task and cannot review it", about);
            }
        });
        if ("review2".equals(task.getState()) && request.getReviewer2().equals(firstApprover(taskId))) {
            throw VamErrors.state("User " + request.getReviewer2() + " passed round 1 and cannot do round 2 as well", about);
        }
        var first = "unassigned".equals(task.getState());
        // Only rows that change are touched, by key. Searching for missing rows with a write would lock the gaps that other tasks insert into.
        var held = new LinkedHashMap<String, Map<String, Object>>();
        jdbc.queryForList("SELECT id, role, user_id FROM vam_assignment WHERE task_id = :t AND is_current = 1", Map.of("t", taskId))
                .forEach(row -> held.put((String) row.get("role"), row));
        // Giving a task its first reviewers changes nobody.
        var replaced = held.entrySet().stream().anyMatch(entry -> !entry.getValue().get("user_id").equals(wanted.get(entry.getKey())));
        if (replaced && StrUtil.isBlank(request.getReason())) {
            throw VamErrors.param("reason is required when changing people");
        }
        var changing = new LinkedHashMap<>(wanted);
        changing.entrySet().removeIf(entry -> held.containsKey(entry.getKey()) && entry.getValue().equals(held.get(entry.getKey()).get("user_id")));
        // Close every row that changes before adding new ones, so that two people can swap roles.
        changing.keySet().stream().filter(held::containsKey)
                .forEach(role -> jdbc.update("UPDATE vam_assignment SET to_at = UTC_TIMESTAMP(6) WHERE id = :i", Map.of("i", held.get(role).get("id"))));
        changing.forEach((role, person) -> jdbc.update("INSERT INTO vam_assignment (task_id, user_id, role, from_at) VALUES (:t, :u, :r, UTC_TIMESTAMP(6))",
                Map.of("t", taskId, "r", role, "u", person)));
        var state = first ? "annotating" : task.getState();
        // The annotator of a task without reviewers may be drawing now, and can go on.
        var rev = first || replaced ? task.getRev() + 1 : task.getRev();
        if (first || replaced) {
            jdbc.update("UPDATE vam_task SET state = :s, rev = :v, lease_owner = NULL, lease_until = NULL, lease_id = NULL, session_ref = NULL, tab_id = NULL WHERE id = :t",
                    Map.of("s", state, "v", rev, "t", taskId));
        }
        // The history only tells what happened: the same people again leaves no line.
        if (first || !changing.isEmpty()) {
            event(taskId, userId, first || !replaced ? "assign" : "reassign", task.getState(), state, request.getReason(), rev, request.getClientOp());
        }
        var result = result("task_id", taskId, "task_rev", rev, "client_op", request.getClientOp(), "state", state,
                "annotator", request.getAnnotator(), "reviewer1", request.getReviewer1(), "reviewer2", request.getReviewer2());
        operations.save(taskId, userId, request.getClientOp(), "assign", request, result);
        return result;
    }

    /**
     * Sets the due date, priority and note. The revision stays, so an annotator who has the task open can go on saving.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> plan(long taskId, ChangePlan request, long userId) {
        var task = access.requireTask(taskId, userId, true);
        if (!task.isManager()) {
            throw VamErrors.forbidden();
        }
        var values = planOf(request);
        if (request.getOnly() != null) {
            var now = jdbc.queryForMap("SELECT CAST(due_on AS CHAR) AS due_on, priority, note FROM vam_task WHERE id = :t", Map.of("t", taskId));
            Map.of("due_on", "d", "priority", "p", "note", "n").forEach((field, name) -> {
                if (!request.getOnly().contains(field)) {
                    values.addValue(name, now.get(field));
                }
            });
        }
        var changed = jdbc.queryForObject("SELECT NOT (due_on <=> :d AND priority = :p AND note <=> :n) FROM vam_task WHERE id = :t", values.addValue("t", taskId), Boolean.class);
        if (Boolean.TRUE.equals(changed)) {
            jdbc.update("UPDATE vam_task SET due_on = :d, priority = :p, note = :n WHERE id = :t", values);
            event(taskId, userId, "plan", task.getState(), task.getState(),
                    "Due " + (values.getValue("d") == null ? "not set" : values.getValue("d")) + ", priority " + values.getValue("p"), task.getRev(), null);
        }
        return result("task_id", taskId, "task_rev", task.getRev(), "due_on", values.getValue("d"),
                "priority", values.getValue("p"), "note", values.getValue("n"));
    }

    private static MapSqlParameterSource planOf(TaskPlan plan) {
        return new MapSqlParameterSource().addValue("d", plan.getDueOn() == null ? null : plan.getDueOn().toString())
                .addValue("p", plan.getPriority() == null ? "normal" : plan.getPriority()).addValue("n", StrUtil.trimToNull(plan.getNote()));
    }

    /**
     * @param mine true for tasks assigned to the person, false for all tasks of the projects they manage
     */
    public Map<String, Object> list(boolean mine, long cursor, int limit, long userId) {
        int size = Math.max(1, Math.min(limit, 100));
        var tasks = jdbc.queryForList("SELECT t.id AS task_id, s.project_id, p.name AS project_name, t.sequence_id, s.source_key, t.kind, t.first_idx, t.last_idx, t.state, t.rev AS task_rev, DATE_FORMAT(t.due_on, '%Y-%m-%d') AS due_on, t.priority, t.note" +
                (mine ? ", a.role FROM vam_task t JOIN vam_assignment a ON a.task_id = t.id AND a.is_current = 1 AND a.user_id = :u" : ", m.role FROM vam_task t") +
                " JOIN vam_sequence s ON s.id = t.sequence_id JOIN vam_project p ON p.id = s.project_id" +
                " JOIN vam_member m ON m.project_id = s.project_id AND m.user_id = :u AND m.active = 1 AND m.role = " + (mine ? "a.role" : "'manager'") +
                " WHERE t.id > :c" + (mine ? " AND t.state <> 'cancelled'" : "") + " ORDER BY t.id LIMIT :l", Map.of("u", userId, "c", cursor, "l", size + 1));
        var more = tasks.size() > size;
        var page = more ? tasks.subList(0, size) : tasks;
        if (!mine && !page.isEmpty()) {
            addPeople(page);
        }
        if (!page.isEmpty()) {
            addProgress(page);
        }
        return result("items", page, "next_cursor", more ? page.get(size - 1).get("task_id") : null);
    }

    /**
     * Who holds each role now, so that a manager sees it in the list. Empty for a task without people.
     */
    private void addPeople(List<Map<String, Object>> tasks) {
        var people = new LinkedHashMap<Object, Map<String, Object>>();
        tasks.forEach(task -> people.put(task.get("task_id"), result()));
        jdbc.queryForList("SELECT a.task_id, a.role, a.user_id, u.nickname FROM vam_assignment a JOIN `user` u ON u.id = a.user_id WHERE a.task_id IN (:ids) AND a.is_current = 1", Map.of("ids", people.keySet()))
                .forEach(row -> people.get(row.get("task_id")).put((String) row.get("role"), result("user_id", row.get("user_id"), "nickname", row.get("nickname"))));
        tasks.forEach(task -> task.put("people", people.get(task.get("task_id"))));
    }

    /**
     * What has been saved so far. With interpolation a person draws only some of the frames, so this is no percentage of finished work.
     */
    private void addProgress(List<Map<String, Object>> tasks) {
        var progress = new LinkedHashMap<Object, Map<String, Object>>();
        tasks.forEach(task -> progress.put(task.get("task_id"), result("edited_frames", 0, "objects", 0, "saved_at", null)));
        var ids = Map.of("ids", progress.keySet());
        jdbc.queryForList("SELECT e.task_id, COUNT(DISTINCT l.frame) AS frames, DATE_FORMAT(MAX(e.at), '%Y-%m-%dT%H:%i:%s.%fZ') AS saved_at " +
                        "FROM vam_event e JOIN vam_event_label l ON l.event_id = e.id WHERE e.task_id IN (:ids) GROUP BY e.task_id", ids)
                .forEach(row -> {
                    progress.get(row.get("task_id")).put("edited_frames", row.get("frames"));
                    progress.get(row.get("task_id")).put("saved_at", row.get("saved_at"));
                });
        jdbc.queryForList("SELECT task_id, COUNT(DISTINCT COALESCE(track_id, external_id)) AS objects FROM vam_label_ref WHERE task_id IN (:ids) AND deleted_at IS NULL GROUP BY task_id", ids)
                .forEach(row -> progress.get(row.get("task_id")).put("objects", row.get("objects")));
        tasks.forEach(task -> task.put("progress", progress.get(task.get("task_id"))));
    }

    public Map<String, Object> detail(long taskId, long userId) {
        var task = access.requireTask(taskId, userId, false);
        var people = result();
        jdbc.queryForList("SELECT a.role, a.user_id, u.nickname FROM vam_assignment a JOIN `user` u ON u.id = a.user_id WHERE a.task_id = :t AND a.is_current = 1 ORDER BY a.role", Map.of("t", taskId))
                .forEach(row -> people.put((String) row.get("role"), result("user_id", row.get("user_id"), "nickname", row.get("nickname"))));
        var range = Map.<String, Object>of("kind", task.getKind(), "first_idx", task.getFirstIdx(), "last_idx", task.getLastIdx());
        var detail = result("task_id", taskId, "project_id", task.getProjectId(), "sequence_id", task.getSequenceId(), "kind", task.getKind(),
                "first_idx", task.getFirstIdx(), "last_idx", task.getLastIdx(), "state", task.getState(), "task_rev", task.getRev(),
                "class_version", task.getClassVersion(),
                "permission", result("role", task.getRole(), "manager", task.isManager(), "can_edit", "annotator".equals(task.getRole()) && task.isEditableState()),
                "people", people);
        detail.putAll(jdbc.queryForMap("SELECT p.name AS project_name, s.source_key, DATE_FORMAT(t.due_on, '%Y-%m-%d') AS due_on, t.priority, t.note " +
                "FROM vam_task t JOIN vam_sequence s ON s.id = t.sequence_id JOIN vam_project p ON p.id = s.project_id WHERE t.id = :t", Map.of("t", taskId)));
        addProgress(List.of(detail));
        var holder = leases.holder(taskId);
        for (var field : List.of("lease_owner", "lease_owner_name", "lease_expires_at")) {
            detail.put(field, holder.get(field));
        }
        if (task.getBoxMode() != null) {
            detail.put("box_mode", task.getBoxMode());
        }
        detail.put("frames", sequences.frames(task.getSequenceId(), List.of(range)));
        return detail;
    }

    public List<Map<String, Object>> events(long taskId, long userId) {
        access.requireTask(taskId, userId, false);
        return jdbc.queryForList("SELECT e.id, e.actor, u.nickname AS actor_name, e.action, e.old_state, e.new_state, e.reason, DATE_FORMAT(e.at, '%Y-%m-%dT%H:%i:%s.%fZ') AS at, e.task_rev, e.client_op " +
                "FROM vam_event e LEFT JOIN `user` u ON u.id = e.actor WHERE e.task_id = :t ORDER BY e.id", Map.of("t", taskId));
    }

    /**
     * Who passed round 1 last. In state review2 this is the pass that brought the task there, whoever holds the roles now.
     */
    Long firstApprover(long taskId) {
        return jdbc.queryForList("SELECT actor FROM vam_event WHERE task_id = :t AND action = 'approve' ORDER BY id DESC LIMIT 1", Map.of("t", taskId), Long.class)
                .stream().findFirst().orElse(null);
    }

    private boolean hasEditedLabels(long taskId, long person) {
        return jdbc.queryForObject("SELECT COUNT(*) FROM vam_event e JOIN vam_event_label l ON l.event_id = e.id WHERE e.task_id = :t AND e.actor = :u",
                Map.of("t", taskId, "u", person), Long.class) > 0;
    }

    long event(long taskId, long actor, String action, String oldState, String newState, String reason, long rev, String clientOp) {
        var key = new GeneratedKeyHolder();
        jdbc.update("INSERT INTO vam_event (task_id, actor, action, old_state, new_state, reason, at, task_rev, client_op) VALUES (:t, :u, :a, :o, :n, :r, UTC_TIMESTAMP(6), :v, :c)",
                new MapSqlParameterSource().addValue("t", taskId).addValue("u", actor).addValue("a", action).addValue("o", oldState)
                        .addValue("n", newState).addValue("r", reason).addValue("v", rev).addValue("c", clientOp), key);
        return key.getKey().longValue();
    }
}
