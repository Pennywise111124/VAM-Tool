package ai.basic.x1.usecase.vam;

import ai.basic.x1.usecase.exception.UsecaseCode;
import cn.hutool.core.util.StrUtil;
import cn.hutool.crypto.SecureUtil;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.Map;

/**
 * Remembers the result of each client_op, so that sending a request again does not write twice.
 * Call it while the task row is locked.
 */
@Component
public class VamOperations {

    private static final ObjectMapper JSON = new ObjectMapper().configure(SerializationFeature.ORDER_MAP_ENTRIES_BY_KEYS, true);

    @Autowired
    private NamedParameterJdbcTemplate jdbc;

    /**
     * @param action part of the digest, so one client_op cannot serve two kinds of request
     * @return the stored result, or null when the operation is new
     */
    public Map<String, Object> find(long taskId, long actor, String clientOp, String action, Object request) {
        if (StrUtil.isBlank(clientOp) || clientOp.length() > 64) {
            throw VamErrors.param("client_op must have 1 to 64 characters");
        }
        var rows = jdbc.queryForList("SELECT request_digest, result FROM vam_operation WHERE task_id = :t AND actor = :a AND client_op = :c",
                Map.of("t", taskId, "a", actor, "c", clientOp));
        if (rows.isEmpty()) {
            return null;
        }
        if (!digest(action, request).equals(rows.get(0).get("request_digest"))) {
            throw VamErrors.conflict(UsecaseCode.OP_REUSED, Map.of("task_id", taskId));
        }
        return parse(rows.get(0).get("result"));
    }

    public void save(long taskId, long actor, String clientOp, String action, Object request, Map<String, Object> result) {
        jdbc.update("INSERT INTO vam_operation (task_id, actor, client_op, request_digest, result, created_at) VALUES (:t, :a, :c, :d, :r, UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("t", taskId).addValue("a", actor).addValue("c", clientOp)
                        .addValue("d", digest(action, request)).addValue("r", write(result)));
    }

    private static String digest(String action, Object request) {
        return SecureUtil.sha256(action + "\n" + write(JSON.convertValue(request, Object.class)));
    }

    static String write(Object value) {
        try {
            return JSON.writeValueAsString(value);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException(e);
        }
    }

    static Map<String, Object> parse(Object json) {
        try {
            return JSON.readValue(String.valueOf(json), new TypeReference<>() {
            });
        } catch (JsonProcessingException e) {
            throw new IllegalStateException(e);
        }
    }
}
