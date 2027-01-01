package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.CreateIssue;
import ai.basic.x1.adapter.dto.vam.VamRequests.IssueStep;
import ai.basic.x1.adapter.dto.vam.VamRequests.TaskStep;
import ai.basic.x1.usecase.exception.UsecaseCode;
import cn.hutool.core.util.StrUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * The two review rounds: submitting, passing, returning, accepting and reopening a task, and the issues in between.
 * Rules are in docs/01_PM_BA/02_Nghiep_vu.md. Every step checks permission, then state, then revision.
 */
@Service
public class VamReviewUseCase {

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamLeaseUseCase leases;
    @Autowired
    private VamOperations operations;
    @Autowired
    private VamTaskUseCase tasks;
    @Autowired
    private VamLabelUseCase labels;
    @Autowired
    private VamSnapshotUseCase snapshots;
    @Autowired
    private VamQualityUseCase quality;
    @Autowired
    private VamSampleUseCase samples;

    /**
     * The annotator hands the task to the first reviewer. After a return every issue needs an answer first.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> submit(long taskId, TaskStep request, String token, long userId) {
        var task = access.requireTask(taskId, userId, true);
        var earlier = operations.find(taskId, userId, request.getClientOp(), "submit", content(request));
        if (earlier != null) {
            return earlier;
        }
        leases.requireWritable(task, request.getLeaseId(), token, userId, request.getTaskRev());
        if (assignee(taskId, "review1") == null || assignee(taskId, "review2") == null) {
            throw VamErrors.state("This task has no reviewers yet. Save your work and ask a manager to choose them", about(task));
        }
        requireNoIssue(taskId, "state = 'open'", "Answer every open issue first");
        quality.requireReason(task, request.getReason(), userId);
        return move(task, request, "submit", "review1", userId);
    }

    /**
     * The first reviewer passes the task on, the second one accepts it and freezes this revision.
     * A task that a draw left out is accepted after the first review.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> approve(long taskId, TaskStep request, long userId) throws Exception {
        var task = access.requireTask(taskId, userId, true);
        requireReviewer(task);
        var earlier = operations.find(taskId, userId, request.getClientOp(), "approve", content(request));
        if (earlier != null) {
            return earlier;
        }
        requireTurn(task);
        requireRev(task, request.getTaskRev());
        if ("review1".equals(task.getState())) {
            requireNoIssue(taskId, "(state = 'open' OR (round = 1 AND state <> 'closed'))", "Close the issues of round 1 first");
            var skipped = samples.skip(taskId);
            if (skipped == null && assignee(taskId, "review2") == null) {
                throw VamErrors.state("The second reviewer of this task has left the role. Ask a manager to choose another one", about(task));
            }
            return skipped == null ? move(task, request, "approve", "review2", userId) : move(task, request, "accept", "accepted", skipped, userId);
        }
        if (Long.valueOf(userId).equals(tasks.firstApprover(taskId))) {
            throw VamErrors.state("You passed round 1 of this task. Another person has to do round 2", about(task));
        }
        requireNoIssue(taskId, "state <> 'closed'", "Close every issue first");
        return move(task, request, "accept", "accepted", userId);
    }

    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> giveBack(long taskId, TaskStep request, long userId) throws Exception {
        var task = access.requireTask(taskId, userId, true);
        requireReviewer(task);
        var earlier = operations.find(taskId, userId, request.getClientOp(), "return", content(request));
        if (earlier != null) {
            return earlier;
        }
        requireTurn(task);
        requireRev(task, request.getTaskRev());
        requireText(request.getReason(), "reason");
        if (issues(taskId, "state = 'open' AND round = " + round(task)).isEmpty()) {
            throw VamErrors.state("Report at least one issue before returning the task", Map.of("task_id", taskId));
        }
        return move(task, request, "return", "rework", userId);
    }

    /**
     * A manager starts a new round of work on an accepted task. The accepted version stays as it is.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> reopen(long taskId, TaskStep request, long userId) throws Exception {
        var task = access.requireTask(taskId, userId, true);
        if (!task.isManager()) {
            throw VamErrors.forbidden();
        }
        var earlier = operations.find(taskId, userId, request.getClientOp(), "reopen", content(request));
        if (earlier != null) {
            return earlier;
        }
        if (!"accepted".equals(task.getState())) {
            throw VamErrors.state("Only an accepted task can be reopened", about(task));
        }
        requireRev(task, request.getTaskRev());
        requireText(request.getReason(), "reason");
        return move(task, request, "reopen", "rework", userId);
    }

    /**
     * Takes a task that is not needed out of everyone's list. Labels and history stay. An accepted task may be in an export, so it stays too.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> cancel(long taskId, TaskStep request, long userId) throws Exception {
        var task = access.requireTask(taskId, userId, true);
        if (!task.isManager()) {
            throw VamErrors.forbidden();
        }
        var earlier = operations.find(taskId, userId, request.getClientOp(), "cancel", content(request));
        if (earlier != null) {
            return earlier;
        }
        if (List.of("accepted", "cancelled").contains(task.getState())) {
            throw VamErrors.state("The task is already " + task.getState(), about(task));
        }
        requireRev(task, request.getTaskRev());
        requireText(request.getReason(), "reason");
        return move(task, request, "cancel", "cancelled", userId);
    }

    /**
     * Puts a cancelled task back at the step it was cancelled in, with the same people.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> restore(long taskId, TaskStep request, long userId) throws Exception {
        var task = access.requireTask(taskId, userId, true);
        if (!task.isManager()) {
            throw VamErrors.forbidden();
        }
        var earlier = operations.find(taskId, userId, request.getClientOp(), "restore", content(request));
        if (earlier != null) {
            return earlier;
        }
        if (!"cancelled".equals(task.getState())) {
            throw VamErrors.state("Only a cancelled task can be restored", about(task));
        }
        requireRev(task, request.getTaskRev());
        requireText(request.getReason(), "reason");
        var state = jdbc.queryForObject("SELECT old_state FROM vam_event WHERE task_id = :t AND action = 'cancel' ORDER BY id DESC LIMIT 1", Map.of("t", taskId), String.class);
        return move(task, request, "restore", state, userId);
    }

    public Map<String, Object> list(long taskId, long userId) {
        var task = access.requireTask(taskId, userId, false);
        return result("task_id", taskId, "task_rev", task.getRev(), "state", task.getState(), "issues", issues(taskId, "TRUE"));
    }

    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> report(long taskId, CreateIssue request, long userId) {
        var task = access.requireTask(taskId, userId, true);
        requireReviewer(task);
        var earlier = operations.find(taskId, userId, request.getClientOp(), "issue", request);
        if (earlier != null) {
            return earlier;
        }
        requireTurn(task);
        requireRev(task, request.getTaskRev());
        requireText(request.getBody(), "body");
        var anchor = anchor(task, request);
        var label = request.getLabelId() == null ? null
                : jdbc.queryForObject("SELECT id FROM vam_label_ref WHERE task_id = :t AND external_id = :e", Map.of("t", taskId, "e", request.getLabelId()), Long.class);
        var key = new GeneratedKeyHolder();
        jdbc.update("INSERT INTO vam_issue (task_id, label_id, anchor, round, state, author, created_at) VALUES (:t, :l, :a, :r, 'open', :u, UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("t", taskId).addValue("l", label).addValue("a", VamOperations.write(anchor))
                        .addValue("r", round(task)).addValue("u", userId), key);
        var id = key.getKey().longValue();
        message(id, userId, request.getBody());
        return record(task, id, "issue_create", "issue", request.getBody(), request.getClientOp(), request, userId);
    }

    /**
     * The task of an issue. Ask outside of the transaction that changes the issue, so that one reads the latest rows after taking the lock.
     */
    public long taskOf(long issueId) {
        return jdbc.queryForList("SELECT task_id FROM vam_issue WHERE id = :i", Map.of("i", issueId), Long.class)
                .stream().findFirst().orElseThrow(VamErrors::forbidden);
    }

    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> answer(long taskId, long issueId, IssueStep request, String token, long userId) {
        var task = access.requireTask(taskId, userId, true);
        var content = Map.<String, Object>of("issue", issueId, "body", StrUtil.nullToEmpty(request.getBody()), "task_rev", request.getTaskRev());
        var earlier = operations.find(taskId, userId, request.getClientOp(), "issue_answer", content);
        if (earlier != null) {
            return earlier;
        }
        leases.requireWritable(task, request.getLeaseId(), token, userId, request.getTaskRev());
        if (!"rework".equals(task.getState())) {
            throw VamErrors.state("Issues are answered after the task was returned", about(task));
        }
        requireText(request.getBody(), "body");
        if (!"open".equals(issue(issueId).get("state"))) {
            throw VamErrors.state("Only an open issue can be answered", about(task));
        }
        return step(task, issueId, "answered", "issue_answer", request, content, userId);
    }

    /**
     * Closing and reopening belong to the reviewer of the round that reported the issue, during that round.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> decide(long taskId, long issueId, boolean close, IssueStep request, long userId) {
        var task = access.requireTask(taskId, userId, true);
        var issue = issue(issueId);
        if (!("review" + issue.get("round")).equals(task.getRole())) {
            throw VamErrors.forbidden();
        }
        var action = close ? "issue_close" : "issue_reopen";
        var content = Map.<String, Object>of("issue", issueId, "body", StrUtil.nullToEmpty(request.getBody()), "task_rev", request.getTaskRev());
        var earlier = operations.find(taskId, userId, request.getClientOp(), action, content);
        if (earlier != null) {
            return earlier;
        }
        requireTurn(task);
        requireRev(task, request.getTaskRev());
        if (close ? "closed".equals(issue.get("state")) : "open".equals(issue.get("state"))) {
            throw VamErrors.state("The issue is already " + issue.get("state"), about(task));
        }
        if (!close) {
            requireText(request.getBody(), "body");
        }
        return step(task, issueId, close ? "closed" : "open", action, request, content, userId);
    }

    private Map<String, Object> step(VamTask task, long issueId, String state, String action, IssueStep request, Map<String, Object> content, long userId) {
        jdbc.update("UPDATE vam_issue SET state = :s WHERE id = :i", Map.of("s", state, "i", issueId));
        if (StrUtil.isNotBlank(request.getBody())) {
            message(issueId, userId, request.getBody());
        }
        return record(task, issueId, action, action, request.getBody(), request.getClientOp(), content, userId);
    }

    private Map<String, Object> record(VamTask task, long issueId, String event, String operation, String body, String clientOp, Object content, long userId) {
        var rev = task.getRev() + 1;
        jdbc.update("UPDATE vam_task SET rev = :v WHERE id = :t", Map.of("v", rev, "t", task.getId()));
        tasks.event(task.getId(), userId, event, task.getState(), task.getState(), "#" + issueId + (StrUtil.isBlank(body) ? "" : ": " + body), rev, clientOp);
        var answer = result("task_id", task.getId(), "task_rev", rev, "client_op", clientOp, "issue", issues(task.getId(), "id = " + issueId).get(0));
        operations.save(task.getId(), userId, clientOp, operation, content, answer);
        return answer;
    }

    private Map<String, Object> move(VamTask task, TaskStep request, String action, String state, long userId) {
        return move(task, request, action, state, request.getReason(), userId);
    }

    private Map<String, Object> move(VamTask task, TaskStep request, String action, String state, String reason, long userId) {
        var rev = task.getRev() + 1;
        jdbc.update("UPDATE vam_task SET state = :s, rev = :v, lease_owner = NULL, lease_until = NULL, lease_id = NULL, session_ref = NULL, tab_id = NULL WHERE id = :t",
                Map.of("s", state, "v", rev, "t", task.getId()));
        tasks.event(task.getId(), userId, action, task.getState(), state, reason, rev, request.getClientOp());
        var answer = result("task_id", task.getId(), "task_rev", rev, "client_op", request.getClientOp(), "state", state, "assignee", assignee(task.getId(), state));
        if ("accepted".equals(state)) {
            answer.put("snapshot", snapshots.freeze(task, rev, userId));
        }
        operations.save(task.getId(), userId, request.getClientOp(), "accept".equals(action) ? "approve" : action, content(request), answer);
        return answer;
    }

    /**
     * Nobody when the person has lost the role in the project, because then the task is not in anybody's list.
     */
    private Long assignee(long taskId, String state) {
        var role = List.of("rework", "annotating").contains(state) ? "annotator" : state;
        return jdbc.queryForList("SELECT a.user_id FROM vam_assignment a JOIN vam_task t ON t.id = a.task_id JOIN vam_sequence s ON s.id = t.sequence_id " +
                        "JOIN vam_member m ON m.project_id = s.project_id AND m.user_id = a.user_id AND m.role = a.role AND m.active = 1 WHERE a.task_id = :t AND a.is_current = 1 AND a.role = :r",
                Map.of("t", taskId, "r", List.of("accepted", "cancelled", "unassigned").contains(role) ? "" : role), Long.class).stream().findFirst().orElse(null);
    }

    private Map<String, Object> anchor(VamTask task, CreateIssue request) {
        var frame = request.getFrame();
        if (frame == null || frame < task.getFirstIdx() || frame > task.getLastIdx()) {
            throw VamGeometry.invalid(request.getLabelId(), "frame", frame, "The frame is outside the task");
        }
        var position = request.getPosition();
        if (position != null && (!position.containsKey("x") || !position.containsKey("y")
                || !position.values().stream().allMatch(value -> value != null && Double.isFinite(value)))) {
            throw VamGeometry.invalid(request.getLabelId(), "position", frame, "position needs finite x and y");
        }
        var anchor = new LinkedHashMap<String, Object>(result("frame", frame, "camera", request.getCamera(), "position", position));
        if (request.getLabelId() != null) {
            labels.place(task, request.getLabelId(), frame).forEach((key, value) -> anchor.merge(key, value, (given, found) -> given));
        } else if (position == null) {
            throw VamGeometry.invalid(null, "position", frame, "Name a label or give the position of the missing object");
        }
        return anchor;
    }

    private Map<String, Object> issue(long issueId) {
        return jdbc.queryForMap("SELECT round, state FROM vam_issue WHERE id = :i", Map.of("i", issueId));
    }

    private List<Map<String, Object>> issues(long taskId, String where) {
        var messages = new LinkedHashMap<Object, List<Object>>();
        jdbc.queryForList("SELECT m.issue_id, m.author, m.body, DATE_FORMAT(m.created_at, '%Y-%m-%dT%H:%i:%s.%fZ') AS at FROM vam_message m JOIN vam_issue i ON i.id = m.issue_id WHERE i.task_id = :t ORDER BY m.id", Map.of("t", taskId))
                .forEach(row -> messages.computeIfAbsent(row.get("issue_id"), key -> new ArrayList<>()).add(result("author", row.get("author"), "body", row.get("body"), "at", row.get("at"))));
        var issues = new ArrayList<Map<String, Object>>();
        jdbc.queryForList("SELECT id, anchor, round, state, author FROM vam_issue WHERE task_id = :t AND " + where + " ORDER BY id", Map.of("t", taskId))
                .forEach(row -> issues.add(result("issue_id", row.get("id"), "round", row.get("round"), "state", row.get("state"), "author", row.get("author"),
                        "anchor", VamOperations.parse(row.get("anchor")), "messages", messages.getOrDefault(row.get("id"), List.of()))));
        return issues;
    }

    private void requireNoIssue(long taskId, String where, String message) {
        var blocking = issues(taskId, where);
        if (!blocking.isEmpty()) {
            var ids = new ArrayList<Object>();
            blocking.forEach(issue -> ids.add(issue.get("issue_id")));
            throw VamErrors.state(message, Map.of("task_id", taskId, "issues", ids));
        }
    }

    private void message(long issueId, long author, String body) {
        jdbc.update("INSERT INTO vam_message (issue_id, author, body, created_at) VALUES (:i, :u, :b, UTC_TIMESTAMP(6))", Map.of("i", issueId, "u", author, "b", body));
    }

    private static void requireReviewer(VamTask task) {
        if (task.getRole() == null || "annotator".equals(task.getRole())) {
            throw VamErrors.forbidden();
        }
    }

    private static void requireTurn(VamTask task) {
        if (!task.getState().equals(task.getRole())) {
            throw VamErrors.state("It is not the turn of this reviewer", about(task));
        }
    }

    private static void requireRev(VamTask task, long rev) {
        if (task.getRev() != rev) {
            throw VamErrors.conflict(UsecaseCode.STALE_REV, Map.of("task_id", task.getId(), "current_rev", task.getRev()));
        }
    }

    private static void requireText(String text, String field) {
        if (StrUtil.isBlank(text)) {
            throw VamErrors.param(field + " is required");
        }
    }

    private static Map<String, Object> about(VamTask task) {
        return Map.of("task_id", task.getId(), "state", task.getState());
    }

    private static int round(VamTask task) {
        return "review1".equals(task.getState()) ? 1 : 2;
    }

    /**
     * The lease may be a new one when a lost answer is asked for again, so it is not part of the content.
     */
    private static Map<String, Object> content(TaskStep request) {
        return Map.of("task_rev", request.getTaskRev(), "reason", StrUtil.nullToEmpty(request.getReason()));
    }
}
