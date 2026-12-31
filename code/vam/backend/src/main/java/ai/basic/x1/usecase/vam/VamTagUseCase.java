package ai.basic.x1.usecase.vam;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Tags for whole frames, as the labels of type tag in CVAT. They are apart from the object classes, so they have attributes of their own.
 */
@Service
public class VamTagUseCase {

    static final String KIND = "tag2d";
    private static final int MAX_TAGS = 100;

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamAttributeUseCase attributes;

    /**
     * @return key, name and active of each tag in order, removed ones last
     */
    List<Map<String, Object>> of(long projectId) {
        return jdbc.queryForList("SELECT tag_key, name, active FROM vam_project_tag WHERE project_id = :p ORDER BY active DESC, position, tag_key", Map.of("p", projectId)).stream()
                .map(row -> result("key", row.get("tag_key"), "name", row.get("name"), "active", isTrue(row.get("active"))))
                .collect(Collectors.toList());
    }

    /**
     * The same with the attributes of each tag
     */
    List<Map<String, Object>> withAttributes(long projectId) {
        var declared = attributes.all(projectId);
        var tags = of(projectId);
        tags.forEach(tag -> tag.put("attributes", declared.getOrDefault(tag.get("key"), List.of())));
        return tags;
    }

    boolean has(long projectId, String key) {
        return count("SELECT COUNT(*) FROM vam_project_tag WHERE project_id = :p AND tag_key = :k", Map.of("p", projectId, "k", key)) > 0;
    }

    /**
     * Replaces the list. A tag that is left out is hidden, not deleted, because frames may have it.
     *
     * @param base the list the change started from, or null to replace whatever is there
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> replace(long projectId, List<Map<String, Object>> tags, List<Map<String, Object>> base, long userId) {
        jdbc.queryForList("SELECT id FROM vam_project WHERE id = :p FOR UPDATE", Map.of("p", projectId));
        access.requireManager(projectId, userId);
        if (tags == null || tags.size() > MAX_TAGS) {
            throw VamErrors.param("Send a list of at most " + MAX_TAGS + " tags");
        }
        if (base != null && !VamAttributeUseCase.same(base, of(projectId))) {
            throw VamErrors.state("The list was changed by somebody else after it was read", Map.of("project_id", projectId));
        }
        jdbc.update("UPDATE vam_project_tag SET active = 0 WHERE project_id = :p", Map.of("p", projectId));
        var keys = new HashSet<Object>();
        var names = new HashSet<Object>();
        int position = 0;
        for (var tag : tags) {
            var active = !Boolean.FALSE.equals(tag.get("active"));
            var name = put(projectId, tag.get("key"), tag.get("name"), position++, active, false);
            if (!keys.add(tag.get("key")) || active && !names.add(name.toLowerCase())) {
                throw VamErrors.param("The tag " + name + " appears twice");
            }
        }
        return result("project_id", projectId, "tags", withAttributes(projectId));
    }

    /**
     * Adds a tag that a package brings along. One that the project already has stays as it is.
     */
    void merge(long projectId, Object key, Object name) {
        if (!(key instanceof String) || !has(projectId, (String) key)) {
            put(projectId, key, name, of(projectId).size(), true, true);
        }
    }

    private String put(long projectId, Object key, Object name, int position, boolean active, boolean packed) {
        if (!(key instanceof String) || !((String) key).matches("[a-z][a-z0-9_]{0,31}")) {
            throw VamErrors.param("A tag key has 1 to 32 lower case letters, digits or underscores and starts with a letter");
        }
        var shown = name instanceof String ? ((String) name).trim() : "";
        if (shown.isEmpty() || shown.length() > 100) {
            throw VamErrors.param("The tag " + key + " needs a name of 1 to 100 characters");
        }
        // One key leads to one list of attributes, so a new tag cannot share it with an object class. A tag that is older than
        // the class stays, here and in a package, as long as the class has no 2D labels or boxes.
        var older = packed || has(projectId, (String) key);
        if (count("SELECT COUNT(*) FROM vam_class WHERE class_key = :k" + (older ? " AND (FIND_IN_SET('box2d', kinds) OR FIND_IN_SET('mask2d', kinds) OR FIND_IN_SET('box3d', kinds))" : ""), Map.of("k", key)) > 0) {
            throw VamErrors.param("The key " + key + " belongs to an object class");
        }
        jdbc.update("INSERT INTO vam_project_tag (project_id, tag_key, name, position, active) VALUES (:p, :k, :n, :i, :a) ON DUPLICATE KEY UPDATE name = :n, position = :i, active = :a",
                Map.of("p", projectId, "k", key, "n", shown, "i", position, "a", active));
        return shown;
    }

    private long count(String sql, Map<String, ?> params) {
        return jdbc.queryForObject(sql, params, Long.class);
    }

    private static boolean isTrue(Object value) {
        return Boolean.TRUE.equals(value) || value instanceof Number && ((Number) value).intValue() != 0;
    }
}
