package ai.basic.x1.usecase.vam;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Who may do what. Everything is read from the database on every request, so a removed member loses access at once.
 */
@Component
public class VamAccess {

    public static final String MANAGER = "manager";

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    /**
     * Emails of the leads. Set by whoever runs the server, never through the API. Empty means nobody.
     */
    @Value("${vam.leads:}")
    private List<String> leads;

    /**
     * A lead may create projects and accounts. This gives no access to the data of any project.
     */
    public boolean isLead(long userId) {
        return jdbc.queryForList("SELECT username FROM `user` WHERE id = :u", Map.of("u", userId), String.class).stream()
                .anyMatch(name -> leads.stream().anyMatch(lead -> lead.trim().equalsIgnoreCase(name)));
    }

    public void requireLead(long userId) {
        if (!isLead(userId)) {
            throw VamErrors.leadOnly();
        }
    }

    /**
     * Accounts of the leads
     */
    List<Long> leads() {
        var names = leads.stream().map(String::trim).filter(name -> !name.isEmpty()).collect(Collectors.toList());
        return names.isEmpty() ? List.of() : jdbc.queryForList("SELECT id FROM `user` WHERE username IN (:n)", Map.of("n", names), Long.class);
    }

    public Set<String> roles(long projectId, long userId) {
        return new HashSet<>(jdbc.queryForList("SELECT role FROM vam_member WHERE project_id = :p AND user_id = :u AND active = 1",
                Map.of("p", projectId, "u", userId), String.class));
    }

    public Set<String> requireMember(long projectId, long userId) {
        var roles = roles(projectId, userId);
        if (roles.isEmpty()) {
            throw VamErrors.forbidden();
        }
        return roles;
    }

    public void requireManager(long projectId, long userId) {
        if (!requireMember(projectId, userId).contains(MANAGER)) {
            throw VamErrors.forbidden();
        }
    }

    /**
     * Loads a task for someone allowed to read it.
     *
     * @param lock true to lock the row until the transaction ends
     */
    public VamTask requireTask(long taskId, long userId, boolean lock) {
        if (lock) {
            // Lock first and read afterwards, so time spent waiting counts against the lease and the rights are the latest ones.
            jdbc.queryForList("SELECT id FROM vam_task WHERE id = :t FOR UPDATE", Map.of("t", taskId));
        }
        var rows = jdbc.queryForList("SELECT t.*, (t.lease_until > UTC_TIMESTAMP(6)) AS lease_alive FROM vam_task t WHERE t.id = :t", Map.of("t", taskId));
        if (rows.isEmpty()) {
            throw VamErrors.forbidden();
        }
        var row = rows.get(0);
        var sequence = jdbc.queryForMap("SELECT project_id, class_version FROM vam_sequence WHERE id = :s", Map.of("s", row.get("sequence_id")));
        var task = new VamTask(row, sequence);
        var roles = requireMember(task.getProjectId(), userId);
        task.setManager(roles.contains(MANAGER));
        // The assignment counts only while the person still holds that role in the project.
        jdbc.queryForList("SELECT role FROM vam_assignment WHERE task_id = :t AND user_id = :u AND is_current = 1",
                Map.of("t", taskId, "u", userId), String.class).stream().filter(roles::contains).findFirst().ifPresent(task::setRole);
        if (!task.isManager() && task.getRole() == null) {
            throw VamErrors.forbidden();
        }
        return task;
    }

    /**
     * Frame ranges of a segment that a person may read. A manager reads all of it.
     */
    public List<Map<String, Object>> readableRanges(long projectId, long sequenceId, long userId) {
        var roles = requireMember(projectId, userId);
        if (roles.contains(MANAGER)) {
            return List.of(Map.of("kind", "", "first_idx", 0, "last_idx", Integer.MAX_VALUE));
        }
        var ranges = jdbc.queryForList("SELECT t.kind, t.first_idx, t.last_idx FROM vam_task t JOIN vam_assignment a ON a.task_id = t.id AND a.is_current = 1 " +
                "WHERE t.sequence_id = :s AND a.user_id = :u AND a.role IN (:r)", Map.of("s", sequenceId, "u", userId, "r", roles));
        if (ranges.isEmpty()) {
            throw VamErrors.forbidden();
        }
        return ranges;
    }
}
