package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamSampleRequest;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.TreeSet;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Sends a part of the tasks to review 2, FR-11. A task that was not drawn is accepted when it passes review 1.
 * Every task has both reviews unless a lead draws. Annotators and reviewers are not told which tasks were drawn, only managers are.
 */
@Service
public class VamSampleUseCase {

    private static final String TIME = "'%Y-%m-%dT%H:%i:%s.%fZ'";
    /**
     * True for a task that was in review 2 or accepted before. Such a task keeps both reviews.
     */
    private static final String SEEN = "EXISTS (SELECT 1 FROM vam_event e WHERE e.task_id = t.id AND e.new_state IN ('review2', 'accepted'))";

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;

    /**
     * Newest first, with the tasks of each draw
     */
    @Transactional(readOnly = true)
    public List<Map<String, Object>> list(long projectId, long userId) {
        access.requireManager(projectId, userId);
        return samples(projectId, null);
    }

    /**
     * Draws once and keeps the list. A task is drawn once, even when its draw was stopped, so nobody can draw again until the list looks better.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> draw(long projectId, VamSampleRequest request, long userId) {
        var ids = new ArrayList<>(new TreeSet<>(request.getTaskIds()));
        // The project before its tasks, the order in which a dataset is taken out of its own project.
        jdbc.queryForList("SELECT id FROM vam_project WHERE id = :p LOCK IN SHARE MODE", Map.of("p", projectId));
        // Lock first and read afterwards, so that a task cannot pass review 1 or enter another draw in between.
        jdbc.queryForList("SELECT id FROM vam_task WHERE id IN (:t) ORDER BY id FOR UPDATE", Map.of("t", ids));
        access.requireManager(projectId, userId);
        access.requireLead(userId);
        var free = jdbc.queryForList("SELECT t.id FROM vam_task t JOIN vam_sequence s ON s.id = t.sequence_id WHERE t.id IN (:t) AND s.project_id = :p " +
                "AND t.state NOT IN ('review2', 'accepted', 'cancelled') AND NOT " + SEEN +
                " AND NOT EXISTS (SELECT 1 FROM vam_sample_task m WHERE m.task_id = t.id)",
                Map.of("t", ids, "p", projectId), Long.class);
        var refused = new ArrayList<>(ids);
        refused.removeAll(new HashSet<>(free));
        if (!refused.isEmpty()) {
            throw VamErrors.state("Only tasks of this project that have not reached review 2 and were never drawn before can be drawn", Map.of("task_ids", refused));
        }
        var key = new GeneratedKeyHolder();
        jdbc.update("INSERT INTO vam_sample (project_id, percent, reason, created_by, created_at) VALUES (:p, :n, :r, :u, UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("p", projectId).addValue("n", request.getPercent()).addValue("r", request.getReason().trim()).addValue("u", userId), key);
        var id = key.getKey().longValue();
        var picked = pick(ids, request.getPercent(), new SecureRandom());
        jdbc.batchUpdate("INSERT INTO vam_sample_task (sample_id, task_id, picked) VALUES (:s, :t, :k)",
                ids.stream().map(task -> new MapSqlParameterSource().addValue("s", id).addValue("t", task).addValue("k", picked.contains(task))).toArray(MapSqlParameterSource[]::new));
        return samples(projectId, id).get(0);
    }

    /**
     * Back to two reviews for the tasks of a draw that are not accepted yet
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> stop(long projectId, long sampleId, long userId) {
        access.requireManager(projectId, userId);
        access.requireLead(userId);
        if (samples(projectId, sampleId).isEmpty()) {
            throw VamErrors.forbidden();
        }
        jdbc.update("UPDATE vam_sample SET stopped_by = :u, stopped_at = UTC_TIMESTAMP(6) WHERE id = :s AND stopped_at IS NULL", Map.of("u", userId, "s", sampleId));
        return samples(projectId, sampleId).get(0);
    }

    /**
     * Ask with the task locked. The draw is locked as well, so that nobody stops it before the task is accepted.
     *
     * @return what the history says when the task is accepted without review 2, null when it needs review 2
     */
    String skip(long taskId) {
        return jdbc.queryForList("SELECT d.id, d.percent, d.reason, (SELECT COUNT(*) FROM vam_sample_task a WHERE a.sample_id = d.id) AS total, " +
                        "(SELECT COUNT(*) FROM vam_sample_task a WHERE a.sample_id = d.id AND a.picked = 1) AS picked " +
                        "FROM vam_sample_task m JOIN vam_sample d ON d.id = m.sample_id JOIN vam_task t ON t.id = m.task_id " +
                        "WHERE m.task_id = :t AND m.picked = 0 AND d.stopped_at IS NULL AND NOT " + SEEN + " LOCK IN SHARE MODE", Map.of("t", taskId)).stream().findFirst()
                .map(row -> "Without review 2: draw " + row.get("id") + " sent " + row.get("picked") + " of " + row.get("total") + " tasks to review 2, not this one. " + row.get("reason")).orElse(null);
    }

    /**
     * The nearest whole number of tasks, but at least one
     */
    static Set<Long> pick(List<Long> ids, int percent, Random random) {
        var shuffled = new ArrayList<>(ids);
        Collections.shuffle(shuffled, random);
        return new HashSet<>(shuffled.subList(0, (int) Math.max(1, Math.round(ids.size() * percent / 100.0))));
    }

    private List<Map<String, Object>> samples(long projectId, Long only) {
        var samples = jdbc.queryForList("SELECT id AS sample_id, percent, reason, created_by, DATE_FORMAT(created_at, " + TIME + ") AS created_at, stopped_by, DATE_FORMAT(stopped_at, " + TIME + ") AS stopped_at " +
                "FROM vam_sample WHERE project_id = :p AND (:s IS NULL OR id = :s) ORDER BY id DESC", new MapSqlParameterSource().addValue("p", projectId).addValue("s", only));
        for (var sample : samples) {
            var tasks = new ArrayList<Map<String, Object>>();
            jdbc.queryForList("SELECT m.task_id, m.picked, t.state FROM vam_sample_task m JOIN vam_task t ON t.id = m.task_id WHERE m.sample_id = :s ORDER BY m.task_id", Map.of("s", sample.get("sample_id")))
                    .forEach(row -> tasks.add(result("task_id", row.get("task_id"), "picked", Boolean.TRUE.equals(row.get("picked")) || Integer.valueOf(1).equals(row.get("picked")), "state", row.get("state"))));
            sample.put("tasks", tasks);
        }
        return samples;
    }
}
