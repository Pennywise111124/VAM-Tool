package ai.basic.x1.usecase.vam;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.stream.IntStream;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Attributes that a project declares for its classes, and the check of their values. Definitions only grow:
 * the type is fixed, choices are added, and a removed attribute is hidden, so stored labels always stay valid.
 */
@Service
public class VamAttributeUseCase {

    private static final Set<String> CHOICE = Set.of("select", "radio");
    private static final Set<String> TYPES = Set.of("select", "radio", "checkbox", "number", "text");
    private static final Set<String> FIELDS = Set.of("key", "name", "type", "mutable", "options", "default", "active");
    private static final int MAX_TEXT = 1000;
    private static final int MAX_ATTRIBUTES = 50;
    private static final int MAX_OPTIONS = 200;

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;

    /**
     * @return class key to its attributes in order, hidden ones included
     */
    Map<String, List<Map<String, Object>>> all(long projectId) {
        var all = new LinkedHashMap<String, List<Map<String, Object>>>();
        // Defaults and options are wrapped, because a JSON column may hold a plain value.
        jdbc.queryForList("SELECT class_key, attr_key, name, type, mutable, active, JSON_OBJECT('options', options, 'default', default_value) AS rest FROM vam_class_attribute " +
                "WHERE project_id = :p ORDER BY class_key, active DESC, position, attr_key", Map.of("p", projectId)).forEach(row -> {
            var rest = VamOperations.parse(row.get("rest"));
            all.computeIfAbsent((String) row.get("class_key"), key -> new ArrayList<>()).add(result("key", row.get("attr_key"), "name", row.get("name"), "type", row.get("type"),
                    "mutable", isTrue(row.get("mutable")), "options", rest.get("options"), "default", rest.get("default"), "active", isTrue(row.get("active"))));
        });
        return all;
    }

    List<Map<String, Object>> of(long projectId, String classKey) {
        return all(projectId).getOrDefault(classKey, List.of());
    }

    private static boolean isTrue(Object value) {
        return Boolean.TRUE.equals(value) || value instanceof Number && ((Number) value).intValue() != 0;
    }

    /**
     * Replaces the list of a class. An attribute that is left out is hidden, not deleted.
     *
     * @param base the list the change started from, or null to replace whatever is there
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> replace(long projectId, String classKey, List<Map<String, Object>> attributes, List<Map<String, Object>> base, long userId) {
        jdbc.queryForList("SELECT id FROM vam_project WHERE id = :p FOR UPDATE", Map.of("p", projectId));
        access.requireManager(projectId, userId);
        if (base != null && !same(base, of(projectId, classKey))) {
            throw VamErrors.state("The list was changed by somebody else after it was read", Map.of("project_id", projectId));
        }
        write(projectId, classKey, attributes, true);
        return result("project_id", projectId, "class", classKey, "attributes", of(projectId, classKey));
    }

    /**
     * Compares what JSON says. A browser sends 1.0 back as 1, so the Java types of numbers do not count.
     */
    static boolean same(Object a, Object b) {
        if (a instanceof Number && b instanceof Number) {
            return ((Number) a).doubleValue() == ((Number) b).doubleValue();
        }
        if (a instanceof List && b instanceof List) {
            var left = (List<?>) a;
            var right = (List<?>) b;
            return left.size() == right.size() && IntStream.range(0, left.size()).allMatch(i -> same(left.get(i), right.get(i)));
        }
        if (a instanceof Map && b instanceof Map) {
            var left = (Map<?, ?>) a;
            var right = (Map<?, ?>) b;
            return left.keySet().equals(right.keySet()) && left.keySet().stream().allMatch(key -> same(left.get(key), right.get(key)));
        }
        return Objects.equals(a, b);
    }

    /**
     * Adds what a package brings along. Attributes that the project already has must be of the same kind.
     */
    void merge(long projectId, String classKey, List<Map<String, Object>> attributes) {
        write(projectId, classKey, attributes, false);
    }

    private void write(long projectId, String classKey, List<Map<String, Object>> attributes, boolean replace) {
        var registered = jdbc.queryForObject("SELECT (SELECT COUNT(*) FROM vam_class c JOIN vam_project p ON p.class_version = c.class_version WHERE p.id = :p AND c.class_key = :k) " +
                        "+ (SELECT COUNT(*) FROM vam_project_tag WHERE project_id = :p AND tag_key = :k)",
                Map.of("p", projectId, "k", classKey), Long.class);
        if (registered == 0) {
            throw VamErrors.param("The class " + classKey + " is neither in the catalogue nor a tag of the project");
        }
        if (attributes == null || attributes.size() > MAX_ATTRIBUTES) {
            throw VamErrors.param("Send a list of at most " + MAX_ATTRIBUTES + " attributes");
        }
        var known = new LinkedHashMap<Object, Map<String, Object>>();
        of(projectId, classKey).forEach(item -> known.put(item.get("key"), item));
        if (replace) {
            jdbc.update("UPDATE vam_class_attribute SET active = 0 WHERE project_id = :p AND class_key = :k", Map.of("p", projectId, "k", classKey));
        }
        var keys = new HashSet<Object>();
        var names = new HashSet<Object>();
        int position = replace ? 0 : known.size();
        for (var raw : attributes) {
            var attribute = checked(raw);
            var key = attribute.get("key");
            var active = !Boolean.FALSE.equals(raw.get("active"));
            if (!keys.add(key) || active && !names.add(((String) attribute.get("name")).toLowerCase())) {
                throw VamErrors.param("The attribute " + key + " appears twice");
            }
            var before = known.get(key);
            if (before != null) {
                requireGrown(before, attribute, replace);
                if (!replace) {
                    continue;
                }
            }
            jdbc.update("INSERT INTO vam_class_attribute (project_id, class_key, attr_key, name, type, mutable, options, default_value, position, active) VALUES (:p, :c, :k, :n, :t, :m, :o, :d, :i, :a) " +
                            "ON DUPLICATE KEY UPDATE name = :n, options = :o, default_value = :d, position = :i, active = :a",
                    new MapSqlParameterSource().addValue("p", projectId).addValue("c", classKey).addValue("k", key).addValue("n", attribute.get("name")).addValue("t", attribute.get("type"))
                            .addValue("m", attribute.get("mutable")).addValue("o", attribute.get("options") == null ? null : VamOperations.write(attribute.get("options")))
                            .addValue("d", VamOperations.write(attribute.get("default"))).addValue("i", position++).addValue("a", active));
        }
    }

    private static Map<String, Object> checked(Map<String, Object> raw) {
        var key = raw.get("key");
        if (!(key instanceof String) || !((String) key).matches("[a-z][a-z0-9_]{0,31}")) {
            throw VamErrors.param("An attribute key has 1 to 32 lower case letters, digits or underscores and starts with a letter");
        }
        raw.keySet().stream().filter(field -> !FIELDS.contains(field)).findFirst().ifPresent(field -> {
            throw VamErrors.param("Unknown field " + field + " in the attribute " + key);
        });
        var name = raw.get("name") instanceof String ? ((String) raw.get("name")).trim() : "";
        if (name.isEmpty() || name.length() > 100) {
            throw VamErrors.param("The attribute " + key + " needs a name of 1 to 100 characters");
        }
        var type = raw.get("type");
        if (!(type instanceof String) || !TYPES.contains(type)) {
            throw VamErrors.param("The attribute " + key + " must be select, radio, checkbox, number or text");
        }
        if (!(raw.get("mutable") instanceof Boolean)) {
            throw VamErrors.param("mutable of the attribute " + key + " must be true or false");
        }
        var attribute = result("key", key, "name", name, "type", type, "mutable", raw.get("mutable"), "options", options((String) key, (String) type, raw.get("options")));
        var value = raw.get("default");
        if (value == null) {
            value = CHOICE.contains(type) ? ((List<?>) attribute.get("options")).get(0) : "checkbox".equals(type) ? false : "number".equals(type) ? ((Map<?, ?>) attribute.get("options")).get("min") : "";
        }
        var problem = problem(attribute, value);
        if (problem != null) {
            throw VamErrors.param("The default of the attribute " + key + " is wrong. " + problem);
        }
        attribute.put("default", value);
        return attribute;
    }

    private static Object options(String key, String type, Object value) {
        if (CHOICE.contains(type)) {
            var list = value instanceof List ? (List<?>) value : List.of();
            if (list.isEmpty() || list.size() > MAX_OPTIONS || new HashSet<Object>(list).size() != list.size()
                    || !list.stream().allMatch(item -> item instanceof String && ((String) item).trim().equals(item) && !((String) item).isEmpty() && ((String) item).length() <= 100)) {
                throw VamErrors.param("The attribute " + key + " needs 1 to " + MAX_OPTIONS + " different choices of 1 to 100 characters");
            }
            return list;
        }
        if ("number".equals(type)) {
            var range = value instanceof Map ? (Map<?, ?>) value : Map.of();
            if (!range.keySet().equals(Set.of("min", "max", "step")) || !range.values().stream().allMatch(VamAttributeUseCase::isNumber)
                    || number(range.get("min")) > number(range.get("max")) || number(range.get("step")) <= 0) {
                throw VamErrors.param("The attribute " + key + " needs min, max and a positive step");
            }
            return result("min", range.get("min"), "max", range.get("max"), "step", range.get("step"));
        }
        if (value != null) {
            throw VamErrors.param("The attribute " + key + " takes no options");
        }
        return null;
    }

    private static void requireGrown(Map<String, Object> before, Map<String, Object> after, boolean replace) {
        if (!before.get("type").equals(after.get("type")) || !before.get("mutable").equals(after.get("mutable"))) {
            throw VamErrors.state("The type of an attribute cannot change, add a new one instead", result("key", before.get("key")));
        }
        if (!replace) {
            return;
        }
        var isKept = true;
        if (CHOICE.contains(before.get("type"))) {
            isKept = ((List<?>) after.get("options")).containsAll((List<?>) before.get("options"));
        } else if ("number".equals(before.get("type"))) {
            var old = (Map<?, ?>) before.get("options");
            var now = (Map<?, ?>) after.get("options");
            isKept = number(now.get("min")) <= number(old.get("min")) && number(now.get("max")) >= number(old.get("max"));
        }
        if (!isKept) {
            throw VamErrors.state("Choices can be added and a range can be widened, but not cut, because labels may use them", result("key", before.get("key")));
        }
    }

    /**
     * @return why the value does not fit the attribute, or null
     */
    static String problem(Map<String, Object> attribute, Object value) {
        switch ((String) attribute.get("type")) {
            case "checkbox":
                return value instanceof Boolean ? null : "Expected true or false";
            case "number":
                var range = (Map<?, ?>) attribute.get("options");
                return isNumber(value) && number(value) >= number(range.get("min")) && number(value) <= number(range.get("max")) ? null
                        : "Expected a number from " + range.get("min") + " to " + range.get("max");
            case "text":
                return value instanceof String && ((String) value).length() <= MAX_TEXT ? null : "Expected a text of at most " + MAX_TEXT + " characters";
            default:
                return ((List<?>) attribute.get("options")).contains(value) ? null : "Expected one of the choices";
        }
    }

    /**
     * Keeps only what the attributes of another class also accept.
     */
    static Map<String, Object> fitting(List<Map<String, Object>> definitions, Map<?, ?> values, boolean mutable) {
        var kept = new LinkedHashMap<String, Object>();
        definitions.stream().filter(item -> Objects.equals(item.get("mutable"), mutable) && values.containsKey(item.get("key")) && problem(item, values.get(item.get("key"))) == null)
                .forEach(item -> kept.put((String) item.get("key"), values.get(item.get("key"))));
        return kept;
    }

    private static boolean isNumber(Object value) {
        return value instanceof Number && Double.isFinite(((Number) value).doubleValue());
    }

    private static double number(Object value) {
        return ((Number) value).doubleValue();
    }
}
