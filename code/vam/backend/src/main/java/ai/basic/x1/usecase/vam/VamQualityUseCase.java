package ai.basic.x1.usecase.vam;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Automatic check of the saved labels of a task. It only reads: whether to change a label is up to the person.
 */
@Component
public class VamQualityUseCase {

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamLabelUseCase labels;

    /**
     * @return findings by frame, and the frames whose motion was not checked. task_rev tells which revision was checked.
     */
    @Transactional(readOnly = true)
    public Map<String, Object> check(long taskId, long userId) {
        var task = access.requireTask(taskId, userId, false);
        var read = labels.read(taskId, null, false, userId);
        @SuppressWarnings("unchecked") var saved = (List<Map<String, Object>>) read.get("labels");
        var timeline = new VamInterpolation.Timeline();
        jdbc.queryForList("SELECT idx, timestamp_us, pose FROM vam_frame WHERE sequence_id = :s AND idx BETWEEN :f AND :l",
                Map.of("s", task.getSequenceId(), "f", task.getFirstIdx(), "l", task.getLastIdx())).forEach(row -> {
            timeline.times.put((Integer) row.get("idx"), (Long) row.get("timestamp_us"));
            timeline.poses.put((Integer) row.get("idx"), row.get("pose") == null ? null : VamOperations.parse(row.get("pose")));
        });
        return result("task_id", taskId, "task_rev", read.get("task_rev"),
                "findings", VamQualityRules.check(saved, timeline, "interpolate".equals(task.getBoxMode()), task.getFirstIdx(), task.getLastIdx()),
                "unchecked_frames", VamQualityRules.unchecked(saved, timeline));
    }

    /**
     * Labels with warnings are handed in only with a reason, which the history of the task keeps.
     */
    void requireReason(VamTask task, String reason, long userId) {
        if (!List.of("box2d", "box3d").contains(task.getKind()) || reason != null && !reason.isBlank()) {
            return;
        }
        var checked = check(task.getId(), userId);
        int warnings = ((List<?>) checked.get("findings")).size();
        int unchecked = ((List<?>) checked.get("unchecked_frames")).size();
        if (warnings + unchecked > 0) {
            throw VamErrors.state("The automatic check has " + warnings + " warnings and could not check " + unchecked + " frames. Correct the labels or give a reason",
                    result("task_id", task.getId(), "warnings", warnings, "unchecked_frames", unchecked));
        }
    }
}
