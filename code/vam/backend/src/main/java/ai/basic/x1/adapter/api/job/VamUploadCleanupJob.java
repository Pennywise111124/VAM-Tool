package ai.basic.x1.adapter.api.job;

import ai.basic.x1.usecase.vam.VamUploadCleanupUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * Removes files that were sent for a task but never used by a label.
 */
@Component
public class VamUploadCleanupJob {

    @Autowired
    private VamUploadCleanupUseCase cleanup;

    @Scheduled(initialDelayString = "PT1M", fixedDelayString = "${vam.upload.cleanup-interval}")
    public void run() {
        cleanup.removeUnused();
    }
}
