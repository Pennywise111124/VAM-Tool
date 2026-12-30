package ai.basic.x1.usecase.vam;

import ai.basic.x1.usecase.exception.UsecaseCode;
import cn.hutool.core.util.StrUtil;
import cn.hutool.crypto.SecureUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * The edit lock of a task. One tab holds it for 90 seconds and renews it every 30.
 * Taking, renewing and releasing it never changes the revision of the task or its labels.
 */
@Service
public class VamLeaseUseCase {

    static final int LEASE_SECONDS = 90;

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;

    /**
     * Takes the lock, or renews it when a lease id is given.
     * The same tab of the same login asking again gets a new lease id and the old one stops working,
     * so reloading the page does not have to wait and there is still a single writer.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> acquire(long taskId, String tabId, String leaseId, String token, long userId) {
        var task = access.requireTask(taskId, userId, true);
        requireEditor(task);
        var session = sessionRef(token);
        var sameTab = task.isLeaseAlive() && task.getLeaseOwner() == userId && session.equals(task.getSessionRef()) && tabId.equals(task.getTabId());
        if (StrUtil.isNotBlank(leaseId) ? !(sameTab && leaseId.equals(task.getLeaseId())) : task.isLeaseAlive() && !sameTab) {
            throw invalid(task);
        }
        var id = StrUtil.isNotBlank(leaseId) ? leaseId : UUID.randomUUID().toString();
        jdbc.update("UPDATE vam_task SET lease_owner = :u, lease_id = :l, session_ref = :s, tab_id = :tab, " +
                        "lease_until = UTC_TIMESTAMP(6) + INTERVAL " + LEASE_SECONDS + " SECOND WHERE id = :t",
                Map.of("u", userId, "l", id, "s", session, "tab", tabId, "t", taskId));
        return result("lease_id", id, "expires_at", holder(taskId).get("lease_expires_at"), "task_rev", task.getRev());
    }

    /**
     * Releases the lock. Repeating it is harmless, and an old lease id cannot release the lock of someone else.
     */
    @Transactional(rollbackFor = Throwable.class)
    public void release(long taskId, String tabId, String leaseId, String token, long userId) {
        var task = access.requireTask(taskId, userId, true);
        if (!task.isLeaseAlive()) {
            return;
        }
        if (!holds(task, leaseId, token, userId) || !tabId.equals(task.getTabId())) {
            throw invalid(task);
        }
        clear("id = :v", taskId);
    }

    /**
     * Ends every lock held by a login that is being closed.
     */
    public void releaseSession(String token) {
        clear("session_ref = :v", sessionRef(token));
    }

    /**
     * Checks a new label change in the documented order: permission, state, lock, revision.
     * The task row must already be locked by the calling transaction.
     */
    void requireWritable(VamTask task, String leaseId, String token, long userId, long taskRev) {
        requireEditor(task);
        if (!task.isLeaseAlive() || !holds(task, leaseId, token, userId)) {
            throw invalid(task);
        }
        if (task.getRev() != taskRev) {
            throw VamErrors.conflict(UsecaseCode.STALE_REV, Map.of("task_id", task.getId(), "current_rev", task.getRev()));
        }
    }

    /**
     * Who is editing now, empty when nobody is. The lease id itself is never shown.
     */
    Map<String, Object> holder(long taskId) {
        var rows = jdbc.queryForList("SELECT t.lease_owner, u.nickname AS lease_owner_name, DATE_FORMAT(t.lease_until, '%Y-%m-%dT%H:%i:%s.%fZ') AS lease_expires_at " +
                "FROM vam_task t JOIN `user` u ON u.id = t.lease_owner WHERE t.id = :t AND t.lease_until > UTC_TIMESTAMP(6)", Map.of("t", taskId));
        return rows.isEmpty() ? Map.of() : rows.get(0);
    }

    private void requireEditor(VamTask task) {
        if (!"annotator".equals(task.getRole())) {
            throw VamErrors.forbidden();
        }
        if ("accepted".equals(task.getState())) {
            throw VamErrors.locked(UsecaseCode.TASK_ACCEPTED, Map.of("task_id", task.getId()));
        }
        if ("cancelled".equals(task.getState())) {
            throw VamErrors.state("The task was cancelled", Map.of("task_id", task.getId(), "state", task.getState()));
        }
        if (!task.isEditableState()) {
            throw VamErrors.state("The task is being reviewed", Map.of("task_id", task.getId(), "state", task.getState()));
        }
    }

    private static boolean holds(VamTask task, String leaseId, String token, long userId) {
        return leaseId != null && leaseId.equals(task.getLeaseId()) && task.getLeaseOwner() == userId && sessionRef(token).equals(task.getSessionRef());
    }

    private RuntimeException invalid(VamTask task) {
        var data = new LinkedHashMap<String, Object>(holder(task.getId()));
        data.put("task_id", task.getId());
        return VamErrors.locked(UsecaseCode.LEASE_INVALID, data);
    }

    private void clear(String where, Object value) {
        jdbc.update("UPDATE vam_task SET lease_owner = NULL, lease_until = NULL, lease_id = NULL, session_ref = NULL, tab_id = NULL WHERE " + where,
                new MapSqlParameterSource("v", value));
    }

    private static String sessionRef(String token) {
        return SecureUtil.sha256(token);
    }
}
