package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.port.minio.MinioProp;
import ai.basic.x1.adapter.port.minio.MinioService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.Map;

/**
 * Files wait for a label for a limited time, after that the client has to send them again.
 */
@Slf4j
@Service
public class VamUploadCleanupUseCase {

    private static final int BATCH = 500;

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private MinioService minioService;
    @Autowired
    private MinioProp minioProp;
    @Autowired
    private TransactionTemplate transaction;
    @Value("${vam.upload.keep-hours}")
    private int keepHours;

    public int removeUnused() {
        int removed = 0;
        var old = jdbc.queryForList("SELECT id, object_key FROM vam_upload WHERE used_at IS NULL AND created_at < UTC_TIMESTAMP(6) - INTERVAL :h HOUR ORDER BY created_at LIMIT " + BATCH, Map.of("h", keepHours));
        for (var row : old) {
            if (Boolean.TRUE.equals(transaction.execute(status -> {
                // The row goes first and only while unused, so a label that takes the file at this moment keeps it.
                if (jdbc.update("DELETE FROM vam_upload WHERE id = :i AND used_at IS NULL", Map.of("i", row.get("id"))) == 0) {
                    return false;
                }
                try {
                    minioService.removeObject(minioProp.getBucketName(), (String) row.get("object_key"));
                    return true;
                } catch (Exception e) {
                    // The row stays, so the next run tries again and the file is not forgotten.
                    status.setRollbackOnly();
                    log.warn("Cannot remove the unused file {}", row.get("object_key"), e);
                    return false;
                }
            }))) {
                removed++;
            }
        }
        if (removed > 0) {
            log.info("Removed {} files that no label used within {} hours", removed, keepHours);
        }
        return removed;
    }
}
