package ai.basic.x1.usecase.vam;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Datasets that people label straight from the Datasets page. Each has a project of its own, made when the first person opened it.
 * Such a dataset stays on the Datasets page for everyone, unlike one that a manager put into a project.
 */
@Component
public class VamOpenDatasets {

    /**
     * Marks these datasets in vam_dataset_binding.source_version. A manager cannot use this version.
     */
    public static final String VERSION = "datasets-page";
    /**
     * Datasets that are closed to the original pages
     */
    public static final String CLOSED = "SELECT dataset_id FROM vam_dataset_binding WHERE source_version <> '" + VERSION + "'";

    /**
     * Rows that somebody made on purpose. The rows are locked, so that the answer is the latest one.
     */
    private static final List<String> USED = List.of(
            "SELECT 1 FROM vam_label_ref WHERE task_id IN (:t)",
            "SELECT 1 FROM vam_upload WHERE task_id IN (:t)",
            "SELECT 1 FROM vam_issue WHERE task_id IN (:t)",
            "SELECT 1 FROM vam_snapshot WHERE task_id IN (:t)",
            "SELECT 1 FROM vam_event WHERE task_id IN (:t) AND action NOT IN ('create', 'assign', 'cancel', 'restore')",
            "SELECT 1 FROM vam_assignment WHERE task_id IN (:t) AND role <> 'annotator'",
            "SELECT 1 FROM vam_sample WHERE project_id = :p",
            "SELECT 1 FROM vam_project_tag WHERE project_id = :p",
            "SELECT 1 FROM vam_class_attribute WHERE project_id = :p",
            "SELECT 1 FROM vam_dataset_binding WHERE project_id = :p AND source_version <> '" + VERSION + "'");

    private static final List<String> EMPTY = List.of(
            "DELETE FROM vam_operation WHERE task_id IN (:t)",
            "DELETE FROM vam_event WHERE task_id IN (:t)",
            "DELETE FROM vam_assignment WHERE task_id IN (:t)",
            "DELETE FROM vam_task WHERE id IN (:t)",
            "DELETE a FROM vam_frame_asset a JOIN vam_sequence s ON s.id = a.sequence_id WHERE s.project_id = :p",
            "DELETE f FROM vam_frame f JOIN vam_sequence s ON s.id = f.sequence_id WHERE s.project_id = :p",
            "DELETE FROM vam_sequence WHERE project_id = :p",
            "DELETE m FROM vam_class_mapping m JOIN vam_dataset_binding b ON b.id = m.binding_id WHERE b.project_id = :p",
            "DELETE FROM vam_dataset_binding WHERE project_id = :p",
            "DELETE FROM vam_background_job WHERE project_id = :p",
            "DELETE FROM vam_member WHERE project_id = :p",
            "DELETE FROM vam_project WHERE id = :p");

    @Autowired
    private NamedParameterJdbcTemplate jdbc;

    /**
     * Takes a dataset out of its own project while nothing was saved there and nobody has it open.
     * So opening a dataset only to look at it does not keep anyone from deleting it or putting it into a real project.
     */
    @Transactional(rollbackFor = Throwable.class)
    public void release(long datasetId) {
        jdbc.queryForList("SELECT id FROM dataset WHERE id = :d FOR UPDATE", Map.of("d", datasetId));
        var projects = jdbc.queryForList("SELECT project_id FROM vam_dataset_binding WHERE dataset_id = :d AND source_version = :v FOR UPDATE",
                Map.of("d", datasetId, "v", VERSION), Long.class);
        if (projects.isEmpty()) {
            return;
        }
        // The project before its tasks, the order in which a change of members locks them
        jdbc.queryForList("SELECT id FROM vam_project WHERE id = :p FOR UPDATE", Map.of("p", projects.get(0)));
        var tasks = jdbc.queryForList("SELECT t.id, (t.lease_until > UTC_TIMESTAMP(6)) AS alive FROM vam_task t JOIN vam_sequence s ON s.id = t.sequence_id WHERE s.project_id = :p FOR UPDATE",
                Map.of("p", projects.get(0)));
        if (tasks.stream().anyMatch(task -> task.get("alive") != null && ((Number) task.get("alive")).intValue() == 1)) {
            return;
        }
        // 0 is no task, and keeps the list from being empty
        var ids = new ArrayList<Object>(List.of(0L));
        tasks.forEach(task -> ids.add(task.get("id")));
        var params = Map.of("p", projects.get(0), "t", ids);
        if (USED.stream().anyMatch(sql -> !jdbc.queryForList(sql + " LIMIT 1 FOR UPDATE", params).isEmpty())) {
            return;
        }
        EMPTY.forEach(sql -> jdbc.update(sql, params));
    }
}
