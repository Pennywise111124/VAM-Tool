package ai.basic.x1.usecase.vam;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Projects, members, class catalogue and the datasets a project may use.
 */
@Service
public class VamProjectUseCase {

    private static final Set<String> ROLES = Set.of("manager", "annotator", "review1", "review2");

    /**
     * Label kinds that each Xtreme1 tool can stand for
     */
    static final Map<String, Set<String>> TOOL_KINDS = Map.of(
            "BOUNDING_BOX", Set.of("box2d", "ellipse2d", "cuboid2d", "tag2d"),
            "CUBOID", Set.of("box3d", "points3d"),
            "POLYGON", Set.of("mask2d", "polygon2d"),
            "POLYLINE", Set.of("polyline2d"),
            "KEY_POINT", Set.of("points2d"),
            "SEGMENTATION", Set.of("mask2d", "points3d"));

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamAttributeUseCase attributes;
    @Autowired
    private VamTagUseCase tags;
    @Autowired
    private VamOpenDatasets openDatasets;

    public List<Map<String, Object>> projects(long userId) {
        var projects = new LinkedHashMap<Object, Map<String, Object>>();
        jdbc.queryForList("SELECT p.id, p.name, p.class_version, m.role FROM vam_project p JOIN vam_member m ON m.project_id = p.id " +
                "WHERE m.user_id = :u AND m.active = 1 ORDER BY p.id, m.role", Map.of("u", userId)).forEach(row -> {
            var project = projects.computeIfAbsent(row.get("id"), id -> {
                var item = new LinkedHashMap<String, Object>();
                item.put("project_id", id);
                item.put("name", row.get("name"));
                item.put("class_version", row.get("class_version"));
                item.put("roles", new ArrayList<>());
                return item;
            });
            @SuppressWarnings("unchecked") var roles = (List<Object>) project.get("roles");
            roles.add(row.get("role"));
        });
        return new ArrayList<>(projects.values());
    }

    /**
     * Leads only. The creator becomes the manager and may hand the project to someone else.
     * This opens no data by itself, see {@link #bindDataset}.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> create(String name, String classVersion, long userId) {
        access.requireLead(userId);
        requireClassVersion(classVersion);
        var key = new GeneratedKeyHolder();
        jdbc.update("INSERT INTO vam_project (name, class_version, created_by, created_at) VALUES (:n, :v, :u, UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("n", name).addValue("v", classVersion).addValue("u", userId), key);
        var id = key.getKey().longValue();
        jdbc.update("INSERT INTO vam_member (project_id, user_id, role) VALUES (:p, :u, 'manager')", Map.of("p", id, "u", userId));
        return result("project_id", id, "name", name, "class_version", classVersion, "roles", List.of("manager"));
    }

    public List<Map<String, Object>> members(long projectId, long userId) {
        access.requireManager(projectId, userId);
        return jdbc.queryForList("SELECT m.user_id, u.username, u.nickname, m.role, m.active FROM vam_member m JOIN `user` u ON u.id = m.user_id " +
                "WHERE m.project_id = :p ORDER BY m.user_id, m.role", Map.of("p", projectId));
    }

    /**
     * Adds a role or, with active = false, takes it away and ends the edit locks held in the project.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> setMember(long projectId, long memberId, String role, boolean active, long userId) {
        // Serialises changes, so two managers cannot remove each other at the same moment.
        jdbc.queryForList("SELECT id FROM vam_project WHERE id = :p FOR UPDATE", Map.of("p", projectId));
        access.requireManager(projectId, userId);
        if (!ROLES.contains(role)) {
            throw VamErrors.param("role must be one of manager, annotator, review1, review2");
        }
        var params = Map.of("p", projectId, "u", memberId, "r", role, "a", active);
        if (count("SELECT COUNT(*) FROM `user` WHERE id = :u", params) == 0) {
            throw VamErrors.param("user_id does not exist");
        }
        jdbc.update("INSERT INTO vam_member (project_id, user_id, role, active) VALUES (:p, :u, :r, :a) ON DUPLICATE KEY UPDATE active = :a", params);
        if (count("SELECT COUNT(*) FROM vam_member WHERE project_id = :p AND role = 'manager' AND active = 1", params) == 0) {
            throw VamErrors.state("The project needs at least one manager", Map.of("project_id", projectId));
        }
        if (!active && "annotator".equals(role)) {
            jdbc.update("UPDATE vam_task t JOIN vam_sequence s ON s.id = t.sequence_id SET t.lease_owner = NULL, t.lease_until = NULL, " +
                    "t.lease_id = NULL, t.session_ref = NULL, t.tab_id = NULL WHERE s.project_id = :p AND t.lease_owner = :u", params);
        }
        return result("project_id", projectId, "user_id", memberId, "role", role, "active", active);
    }

    public Map<String, Object> classes(long projectId, String classVersion, long userId) {
        access.requireMember(projectId, userId);
        var version = classVersion == null ? projectVersion(projectId) : classVersion;
        requireClassVersion(version);
        var mappings = jdbc.queryForList("SELECT m.class_key, m.class_id, b.dataset_id, c.tool_type FROM vam_class_mapping m JOIN vam_dataset_binding b ON b.id = m.binding_id " +
                "JOIN dataset_class c ON c.id = m.class_id WHERE b.project_id = :p ORDER BY b.dataset_id, m.class_id", Map.of("p", projectId));
        var declared = attributes.all(projectId);
        var classes = new ArrayList<Map<String, Object>>();
        for (var row : jdbc.queryForList("SELECT class_key, name, kinds, code, counted FROM vam_class WHERE class_version = :v ORDER BY position", Map.of("v", version))) {
            var own = new ArrayList<Map<String, Object>>();
            mappings.stream().filter(m -> m.get("class_key").equals(row.get("class_key")))
                    .forEach(m -> own.add(result("dataset_id", m.get("dataset_id"), "class_id", m.get("class_id"), "tool_type", m.get("tool_type"))));
            var item = result("key", row.get("class_key"), "name", row.get("name"), "kinds", List.of(((String) row.get("kinds")).split(",")), "attributes", declared.getOrDefault(row.get("class_key"), List.of()), "mappings", own);
            addCode(item, row);
            classes.add(item);
        }
        return result("class_version", version, "classes", classes, "tags", tags.withAttributes(projectId));
    }

    /**
     * The number that stands for a class in point files, only for classes that points can have
     */
    static void addCode(Map<String, Object> item, Map<String, Object> row) {
        if (row.get("code") != null) {
            item.put("code", row.get("code"));
            item.put("counted", row.get("counted"));
        }
    }

    /**
     * Hands a dataset over to the project. From then on the original Xtreme1 operations refuse it.
     * Only the person who created the dataset may do this, so managing a project gives no way to take over the data of others.
     *
     * @param classes class id of the dataset to class key of the catalogue
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> bindDataset(long projectId, long datasetId, String sourceVersion, Map<Long, String> classes, long userId) {
        access.requireManager(projectId, userId);
        var dataset = Map.of("d", datasetId, "u", userId);
        if (jdbc.queryForList("SELECT id FROM dataset WHERE id = :d AND created_by = :u AND is_deleted = 0 FOR UPDATE", dataset).isEmpty()) {
            throw VamErrors.forbidden();
        }
        if (VamOpenDatasets.VERSION.equalsIgnoreCase(sourceVersion.trim())) {
            throw VamErrors.param("source_version is reserved");
        }
        openDatasets.release(datasetId);
        if (count("SELECT COUNT(*) FROM data_edit WHERE dataset_id = :d", dataset) > 0) {
            throw VamErrors.state("Someone is still editing this dataset outside VAM", Map.of("dataset_id", datasetId));
        }
        if (count("SELECT COUNT(*) FROM model_run_record WHERE dataset_id = :d AND is_deleted = 0 AND status IN ('STARTED', 'RUNNING')", dataset) > 0) {
            throw VamErrors.state("A model is still running on this dataset", Map.of("dataset_id", datasetId));
        }
        return bind(projectId, datasetId, sourceVersion, classes);
    }

    /**
     * For callers that have checked who may do this and have locked the dataset.
     */
    Map<String, Object> bind(long projectId, long datasetId, String sourceVersion, Map<Long, String> classes) {
        var key = new GeneratedKeyHolder();
        try {
            jdbc.update("INSERT INTO vam_dataset_binding (project_id, dataset_id, source_version, created_at) VALUES (:p, :d, :v, UTC_TIMESTAMP(6))",
                    new MapSqlParameterSource().addValue("p", projectId).addValue("d", datasetId).addValue("v", sourceVersion), key);
        } catch (DuplicateKeyException e) {
            throw VamErrors.state("The dataset already belongs to a project", Map.of("dataset_id", datasetId));
        }
        var bindingId = key.getKey().longValue();
        var version = projectVersion(projectId);
        for (var entry : classes.entrySet()) {
            var tools = jdbc.queryForList("SELECT tool_type FROM dataset_class WHERE id = :c AND dataset_id = :d",
                    Map.of("c", entry.getKey(), "d", datasetId), String.class);
            var kinds = jdbc.queryForList("SELECT kinds FROM vam_class WHERE class_version = :v AND class_key = :k",
                    Map.of("v", version, "k", entry.getValue()), String.class);
            if (tools.isEmpty() || kinds.isEmpty()) {
                throw VamErrors.param("Unknown class: class_id " + entry.getKey() + ", key " + entry.getValue());
            }
            var allowed = new HashSet<>(Arrays.asList(kinds.get(0).split(",")));
            if (TOOL_KINDS.getOrDefault(tools.get(0), Set.of()).stream().noneMatch(allowed::contains)) {
                throw VamErrors.param("Class " + entry.getValue() + " does not accept the tool " + tools.get(0));
            }
            jdbc.update("INSERT INTO vam_class_mapping (binding_id, class_id, class_key) VALUES (:b, :c, :k)",
                    Map.of("b", bindingId, "c", entry.getKey(), "k", entry.getValue()));
        }
        return result("binding_id", bindingId, "project_id", projectId, "dataset_id", datasetId, "source_version", sourceVersion);
    }

    private void requireClassVersion(String version) {
        if (count("SELECT COUNT(*) FROM vam_class WHERE class_version = :v", Map.of("v", version)) == 0) {
            throw VamErrors.param("class_version is not registered");
        }
    }

    private String projectVersion(long projectId) {
        return jdbc.queryForObject("SELECT class_version FROM vam_project WHERE id = :p", Map.of("p", projectId), String.class);
    }

    private long count(String sql, Map<String, ?> params) {
        return jdbc.queryForObject(sql, params, Long.class);
    }

    static Map<String, Object> result(Object... pairs) {
        var map = new LinkedHashMap<String, Object>();
        for (int i = 0; i < pairs.length; i += 2) {
            map.put((String) pairs[i], pairs[i + 1]);
        }
        return map;
    }
}
