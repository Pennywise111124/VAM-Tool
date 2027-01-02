package ai.basic.x1.usecase.vam;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Numbers of a project for its managers: tasks by state and working time by source. It only reads.
 */
@Component
public class VamStatsUseCase {

    /**
     * Deleting a label writes a row without a time, which is no missing measurement. Masks of one object on one image share a key.
     */
    private static final String LABELS = "SELECT l.id, l.kind, l.source, l.deleted_at IS NOT NULL AS deleted, " +
            "IF(l.kind = 'mask2d' AND l.track_id IS NOT NULL, CONCAT(l.task_id, ' ', MIN(e.frame), ' ', " +
            "(SELECT JSON_UNQUOTE(JSON_EXTRACT(v.payload, '$.data.camera')) FROM vam_label_version v WHERE v.label_id = l.id ORDER BY v.rev LIMIT 1), ' ', l.track_id), l.id) AS object, " +
            "MIN(e.event_id) AS begun, MAX(e.event_id) AS ended, " +
            "COALESCE(SUM(e.active_ms), 0) AS ms, " +
            "COALESCE(SUM(e.active_ms IS NULL AND NOT (l.deleted_at IS NOT NULL AND e.rev = l.rev)), 0) AS unmeasured " +
            "FROM vam_label_ref l JOIN vam_task t ON t.id = l.task_id JOIN vam_sequence s ON s.id = t.sequence_id " +
            "JOIN vam_event_label e ON e.label_id = l.id WHERE s.project_id = :p AND t.state = 'accepted' GROUP BY l.id ORDER BY l.id";

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;

    @Transactional(readOnly = true)
    public Map<String, Object> stats(long projectId, long userId) {
        access.requireManager(projectId, userId);
        var project = Map.of("p", projectId);
        var tasks = new LinkedHashMap<String, Object>();
        jdbc.queryForList("SELECT t.state, COUNT(*) AS n FROM vam_task t JOIN vam_sequence s ON s.id = t.sequence_id WHERE s.project_id = :p GROUP BY t.state ORDER BY t.state", project)
                .forEach(row -> tasks.put((String) row.get("state"), row.get("n")));
        var rows = jdbc.queryForList(LABELS, project).stream().map(row -> new VamWorkTimes.Row(String.valueOf(row.get("object")),
                (String) row.get("kind"), (String) row.get("source"), number(row.get("begun")), number(row.get("deleted")) != 0 ? number(row.get("ended")) : null,
                number(row.get("unmeasured")) > 0 ? null : number(row.get("ms")))).collect(Collectors.toList());
        var answer = VamProjectUseCase.result("project_id", projectId, "tasks", tasks);
        answer.putAll(VamWorkTimes.summary(rows));
        return answer;
    }

    private static long number(Object value) {
        return ((Number) value).longValue();
    }
}
