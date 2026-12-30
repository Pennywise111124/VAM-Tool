package ai.basic.x1.usecase.vam;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.Arrays;
import java.util.Collection;
import java.util.Map;
import java.util.Objects;
import java.util.stream.Collectors;

/**
 * Keeps the original Xtreme1 operations away from datasets that belong to a VAM project.
 * The whole request is refused when any item in it is bound. Datasets come from the data rows
 * themselves, because the dataset id in a request may not match its data ids.
 */
@Component
public class VamDatasetGuard {

    @Autowired
    private NamedParameterJdbcTemplate jdbc;

    public void datasets(Long... datasetIds) {
        refuseIfAny("SELECT COUNT(*) FROM vam_dataset_binding WHERE dataset_id IN (:ids)", Arrays.asList(datasetIds));
    }

    /**
     * Whether files of the dataset may still be read with a signed storage link
     */
    public boolean allowsStorageLinks(long datasetId) {
        return jdbc.queryForObject("SELECT COUNT(*) FROM vam_dataset_binding WHERE dataset_id = :d", Map.of("d", datasetId), Long.class) == 0;
    }

    public void data(Collection<Long> dataIds) {
        refuseIfAny("SELECT COUNT(*) FROM `data` d JOIN vam_dataset_binding b ON b.dataset_id = d.dataset_id WHERE d.id IN (:ids)", dataIds);
    }

    public void data(Long dataId) {
        data(Arrays.asList(dataId));
    }

    public void lockRecords(Collection<Long> recordIds) {
        refuseIfAny("SELECT COUNT(*) FROM data_annotation_record r JOIN vam_dataset_binding b ON b.dataset_id = r.dataset_id WHERE r.id IN (:ids)", recordIds);
    }

    public void modelResults(Long serialNo) {
        refuseIfAny("SELECT COUNT(*) FROM model_data_result r JOIN vam_dataset_binding b ON b.dataset_id = r.dataset_id WHERE r.model_serial_no IN (:ids)", Arrays.asList(serialNo));
    }

    public void modelRuns(Long runId) {
        refuseIfAny("SELECT COUNT(*) FROM model_run_record r JOIN vam_dataset_binding b ON b.dataset_id = r.dataset_id WHERE r.id IN (:ids)", Arrays.asList(runId));
    }

    public void classes(Collection<Long> classIds) {
        refuseIfAny("SELECT COUNT(*) FROM dataset_class c JOIN vam_dataset_binding b ON b.dataset_id = c.dataset_id WHERE c.id IN (:ids)", classIds);
    }

    public void classifications(Collection<Long> classificationIds) {
        refuseIfAny("SELECT COUNT(*) FROM dataset_classification c JOIN vam_dataset_binding b ON b.dataset_id = c.dataset_id WHERE c.id IN (:ids)", classificationIds);
    }

    private void refuseIfAny(String sql, Collection<Long> values) {
        if (values == null) {
            return;
        }
        var ids = values.stream().filter(Objects::nonNull).collect(Collectors.toSet());
        if (ids.isEmpty()) {
            return;
        }
        Long bound = jdbc.queryForObject(sql, Map.of("ids", ids), Long.class);
        if (bound != null && bound > 0) {
            throw VamErrors.bound();
        }
    }
}
