package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.Asset;
import ai.basic.x1.adapter.dto.vam.VamRequests.CreateSequence;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Driving segments: which frame and sensor each Xtreme1 file belongs to, and who may read it.
 */
@Service
public class VamSequenceUseCase {

    private static final ObjectMapper JSON = new ObjectMapper();

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;

    /**
     * Registers a segment over datasets already bound to the project. Everything is checked first and then
     * written in one transaction, so the job is finished when this returns. Sending the same source and
     * version again returns the existing segment.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> create(long projectId, CreateSequence request, long userId) {
        access.requireManager(projectId, userId);
        return register(projectId, request, userId);
    }

    /**
     * For callers that have checked who may do this. They hold a transaction.
     */
    Map<String, Object> register(long projectId, CreateSequence request, long userId) {
        if (!"xtreme1".equals(request.getFormat())) {
            throw VamErrors.param("format must be xtreme1");
        }
        var project = jdbc.queryForMap("SELECT class_version FROM vam_project WHERE id = :p FOR UPDATE", Map.of("p", projectId));
        var existing = jdbc.queryForList("SELECT id FROM vam_sequence WHERE project_id = :p AND source_key = :k AND dataset_version = :v",
                Map.of("p", projectId, "k", request.getSourceKey(), "v", request.getDatasetVersion()), Long.class);
        if (!existing.isEmpty()) {
            return result("job_id", finishedJob(projectId, userId, existing.get(0)), "sequence_id", existing.get(0), "reused", true);
        }

        var frames = new ArrayList<>(request.getFrames());
        frames.sort(Comparator.comparing(f -> f.getIdx()));
        for (int i = 1; i < frames.size(); i++) {
            if (frames.get(i).getIdx().equals(frames.get(i - 1).getIdx())) {
                throw VamErrors.param("Frame " + frames.get(i).getIdx() + " appears twice");
            }
            if (frames.get(i).getTimestampUs() <= frames.get(i - 1).getTimestampUs()) {
                throw VamErrors.param("Frame " + frames.get(i).getIdx() + " is not later than the frame before it");
            }
        }
        var bindings = new HashMap<Long, Long>();
        jdbc.queryForList("SELECT id, dataset_id FROM vam_dataset_binding WHERE project_id = :p", Map.of("p", projectId))
                .forEach(row -> bindings.put((Long) row.get("dataset_id"), (Long) row.get("id")));

        var key = new GeneratedKeyHolder();
        jdbc.update("INSERT INTO vam_sequence (project_id, source_key, dataset_version, status, class_version, created_at) VALUES (:p, :k, :v, 'ready', :c, UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("p", projectId).addValue("k", request.getSourceKey())
                        .addValue("v", request.getDatasetVersion()).addValue("c", project.get("class_version")), key);
        var sequenceId = key.getKey().longValue();
        var frameOfData = new HashMap<Long, Integer>();
        for (var frame : frames) {
            jdbc.update("INSERT INTO vam_frame (sequence_id, idx, timestamp_us, pose) VALUES (:s, :i, :t, :pose)",
                    new MapSqlParameterSource().addValue("s", sequenceId).addValue("i", frame.getIdx()).addValue("t", frame.getTimestampUs())
                            .addValue("pose", frame.getPose() == null ? null : VamOperations.write(frame.getPose())));
            var places = new HashSet<String>();
            for (var asset : frame.getAssets()) {
                var where = "Frame " + frame.getIdx() + ", sensor " + asset.getSensorKey() + ", " + asset.getAssetKey();
                if (!places.add(asset.getSensorKey() + "\n" + asset.getAssetKey())) {
                    throw VamErrors.param(where + " appears twice");
                }
                var binding = bindings.get(asset.getDatasetId());
                if (binding == null) {
                    throw VamErrors.param(where + ": the dataset is not bound to this project");
                }
                var usedAt = frameOfData.putIfAbsent(asset.getDataId(), frame.getIdx());
                if (usedAt != null && !usedAt.equals(frame.getIdx())) {
                    throw VamErrors.param(where + ": data " + asset.getDataId() + " already belongs to frame " + usedAt);
                }
                jdbc.update("INSERT INTO vam_frame_asset (sequence_id, idx, sensor_key, binding_id, data_id, asset_key, file_id) VALUES (:s, :i, :sensor, :b, :d, :a, :f)",
                        Map.of("s", sequenceId, "i", frame.getIdx(), "sensor", asset.getSensorKey(), "b", binding,
                                "d", asset.getDataId(), "a", asset.getAssetKey(), "f", fileOf(asset, where)));
            }
            requireCalibration(frame.getIdx(), frame.getAssets());
        }
        return result("job_id", finishedJob(projectId, userId, sequenceId), "sequence_id", sequenceId, "reused", false);
    }

    /**
     * Without calibration, points and boxes would be drawn at a wrong place on the image.
     */
    private static void requireCalibration(int idx, List<Asset> assets) {
        if (assets.stream().noneMatch(asset -> "cloud".equals(asset.getAssetKey()))) {
            return;
        }
        var calibrated = assets.stream().filter(asset -> "calibration".equals(asset.getAssetKey())).map(Asset::getSensorKey).collect(Collectors.toSet());
        var missing = assets.stream().filter(asset -> "image".equals(asset.getAssetKey())).map(Asset::getSensorKey).filter(sensor -> !calibrated.contains(sensor)).collect(Collectors.toList());
        if (!missing.isEmpty()) {
            throw VamErrors.param("Frame " + idx + ": the calibration of " + String.join(", ", missing) + " is missing");
        }
    }

    private long fileOf(Asset asset, String where) {
        var contents = jdbc.queryForList("SELECT content FROM `data` WHERE id = :d AND dataset_id = :ds AND is_deleted = 0 AND type = 'SINGLE_DATA'",
                Map.of("d", asset.getDataId(), "ds", asset.getDatasetId()), String.class);
        if (contents.isEmpty()) {
            throw VamErrors.param(where + ": data " + asset.getDataId() + " is not in dataset " + asset.getDatasetId());
        }
        var files = new HashSet<Long>();
        collectFiles(readTree(contents.get(0)), files);
        if (asset.getFileId() != null ? !files.contains(asset.getFileId()) : files.size() != 1) {
            throw VamErrors.param(where + ": file_id must name one file of data " + asset.getDataId());
        }
        return asset.getFileId() != null ? asset.getFileId() : files.iterator().next();
    }

    private static void collectFiles(JsonNode node, Set<Long> files) {
        if (node.path("fileId").isIntegralNumber()) {
            files.add(node.get("fileId").longValue());
        }
        node.forEach(child -> collectFiles(child, files));
    }

    /**
     * What a manager needs to register a segment after the original dataset pages have been closed to it:
     * the bound datasets with their classes, data and file ids, and the segments registered so far.
     * It names files but gives no way to read them.
     */
    @Transactional(readOnly = true, rollbackFor = Throwable.class)
    public Map<String, Object> sources(long projectId, long userId) {
        access.requireManager(projectId, userId);
        var project = Map.of("p", projectId);
        var classes = jdbc.queryForList("SELECT b.dataset_id, m.class_id, c.name, c.tool_type, m.class_key FROM vam_class_mapping m JOIN vam_dataset_binding b ON b.id = m.binding_id " +
                "JOIN dataset_class c ON c.id = m.class_id WHERE b.project_id = :p ORDER BY m.class_id", project);
        var data = new HashMap<Object, List<Object>>();
        for (var row : jdbc.queryForList("SELECT d.dataset_id, d.id, d.name, d.content FROM `data` d JOIN vam_dataset_binding b ON b.dataset_id = d.dataset_id " +
                "WHERE b.project_id = :p AND d.is_deleted = 0 AND d.type = 'SINGLE_DATA' ORDER BY d.dataset_id, d.id", project)) {
            var files = filesOf((String) row.get("content"));
            data.computeIfAbsent(row.get("dataset_id"), id -> new ArrayList<>()).add(result("data_id", row.get("id"), "name", row.get("name"), "files", files));
        }
        var datasets = new ArrayList<Map<String, Object>>();
        for (var row : jdbc.queryForList("SELECT b.dataset_id, b.source_version, s.name, s.type FROM vam_dataset_binding b JOIN dataset s ON s.id = b.dataset_id " +
                "WHERE b.project_id = :p ORDER BY b.id", project)) {
            var id = row.get("dataset_id");
            datasets.add(result("dataset_id", id, "name", row.get("name"), "type", row.get("type"), "source_version", row.get("source_version"),
                    "classes", classes.stream().filter(c -> c.get("dataset_id").equals(id))
                            .map(c -> result("class_id", c.get("class_id"), "name", c.get("name"), "tool_type", c.get("tool_type"), "key", c.get("class_key"))).collect(Collectors.toList()),
                    "data", data.getOrDefault(id, List.of())));
        }
        return result("project_id", projectId, "datasets", datasets, "sequences",
                jdbc.queryForList("SELECT id AS sequence_id, source_key, dataset_version, status FROM vam_sequence WHERE project_id = :p ORDER BY id", project));
    }

    static List<Map<String, Object>> filesOf(String content) {
        var files = new ArrayList<Map<String, Object>>();
        if (content != null) {
            listFiles(readTree(content), "", files);
        }
        return files;
    }

    /**
     * Files of a data row, each with the folders that lead to it, for example lidar_point_cloud_0.
     */
    private static void listFiles(JsonNode node, String folder, List<Map<String, Object>> files) {
        if (node.isArray()) {
            node.forEach(child -> listFiles(child, folder, files));
        } else if (node.path("fileId").isIntegralNumber()) {
            files.add(result("file_id", node.get("fileId").longValue(), "folder", folder, "name", node.path("name").asText()));
        } else {
            var name = node.path("name").asText();
            listFiles(node.path("files"), folder.isEmpty() ? name : folder + "/" + name, files);
        }
    }

    private static JsonNode readTree(String json) {
        try {
            return JSON.readTree(json);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException(e);
        }
    }

    private String finishedJob(long projectId, long userId, long sequenceId) {
        var id = UUID.randomUUID().toString();
        jdbc.update("INSERT INTO vam_background_job (id, project_id, owner, kind, state, progress, output_uri, created_at) VALUES (:id, :p, :u, 'import', 'done', 100, :o, UTC_TIMESTAMP(6))",
                Map.of("id", id, "p", projectId, "u", userId, "o", "sequence:" + sequenceId));
        return id;
    }

    public Map<String, Object> job(String jobId, long userId) {
        var rows = jdbc.queryForList("SELECT * FROM vam_background_job WHERE id = :j", Map.of("j", jobId));
        if (rows.isEmpty()) {
            throw VamErrors.forbidden();
        }
        var job = rows.get(0);
        var roles = access.requireMember((Long) job.get("project_id"), userId);
        if (!job.get("owner").equals(userId) && !roles.contains(VamAccess.MANAGER)) {
            throw VamErrors.forbidden();
        }
        return result("job_id", job.get("id"), "project_id", job.get("project_id"), "kind", job.get("kind"), "state", job.get("state"),
                "progress", job.get("progress"), "errors", job.get("error") == null ? List.of() : List.of(job.get("error")), "output", job.get("output_uri"),
                "report", job.get("report") == null ? null : VamOperations.parse(job.get("report")));
    }

    public Map<String, Object> meta(long sequenceId, long userId) {
        var sequence = requireSequence(sequenceId);
        var ranges = access.readableRanges((Long) sequence.get("project_id"), sequenceId, userId);
        return result("sequence_id", sequenceId, "project_id", sequence.get("project_id"), "source_key", sequence.get("source_key"),
                "dataset_version", sequence.get("dataset_version"), "status", sequence.get("status"), "class_version", sequence.get("class_version"),
                "frames", frames(sequenceId, ranges));
    }

    /**
     * Frames with the files that the given ranges allow.
     */
    List<Map<String, Object>> frames(long sequenceId, List<Map<String, Object>> ranges) {
        var frames = new LinkedHashMap<Integer, Map<String, Object>>();
        jdbc.queryForList("SELECT idx, timestamp_us, pose FROM vam_frame WHERE sequence_id = :s ORDER BY idx", Map.of("s", sequenceId)).forEach(row -> {
            var idx = (Integer) row.get("idx");
            if (ranges.stream().anyMatch(range -> covers(range, idx))) {
                frames.put(idx, result("frame", idx, "timestamp_us", row.get("timestamp_us"),
                        "pose", row.get("pose") == null ? null : VamOperations.parse(row.get("pose")), "assets", new ArrayList<>()));
            }
        });
        jdbc.queryForList("SELECT a.id, a.idx, a.sensor_key, a.asset_key, a.data_id, b.dataset_id, f.name, f.size, f.extra_info FROM vam_frame_asset a " +
                "JOIN vam_dataset_binding b ON b.id = a.binding_id LEFT JOIN `file` f ON f.id = a.file_id WHERE a.sequence_id = :s ORDER BY a.idx, a.sensor_key, a.asset_key", Map.of("s", sequenceId)).forEach(row -> {
            var idx = (Integer) row.get("idx");
            if (ranges.stream().anyMatch(range -> covers(range, idx) && VamTask.needsAsset((String) range.get("kind"), (String) row.get("asset_key")))) {
                @SuppressWarnings("unchecked") var assets = (List<Object>) frames.get(idx).get("assets");
                assets.add(result("sensor_key", row.get("sensor_key"), "asset_key", row.get("asset_key"), "dataset_id", row.get("dataset_id"),
                        "data_id", row.get("data_id"), "file_key", String.valueOf(row.get("id")), "name", row.get("name"), "size", row.get("size"),
                        "info", row.get("extra_info") == null ? null : VamOperations.parse(row.get("extra_info"))));
            }
        });
        return new ArrayList<>(frames.values());
    }

    /**
     * Finds a file by its key after checking the frame, the sensor and the current assignment.
     */
    public Map<String, Object> file(long sequenceId, String fileKey, long userId) {
        var ranges = access.readableRanges((Long) requireSequence(sequenceId).get("project_id"), sequenceId, userId);
        if (!fileKey.matches("\\d{1,18}")) {
            throw VamErrors.forbidden();
        }
        var rows = jdbc.queryForList("SELECT a.idx, a.asset_key, f.bucket_name, f.path, f.type, f.size FROM vam_frame_asset a JOIN `file` f ON f.id = a.file_id " +
                "WHERE a.id = :k AND a.sequence_id = :s", Map.of("k", Long.valueOf(fileKey), "s", sequenceId));
        if (rows.isEmpty() || ranges.stream().noneMatch(range -> covers(range, (Integer) rows.get(0).get("idx"))
                && VamTask.needsAsset((String) range.get("kind"), (String) rows.get(0).get("asset_key")))) {
            throw VamErrors.forbidden();
        }
        return rows.get(0);
    }

    private static boolean covers(Map<String, Object> range, int idx) {
        return idx >= (Integer) range.get("first_idx") && idx <= (Integer) range.get("last_idx");
    }

    private Map<String, Object> requireSequence(long sequenceId) {
        var rows = jdbc.queryForList("SELECT * FROM vam_sequence WHERE id = :s", Map.of("s", sequenceId));
        if (rows.isEmpty()) {
            throw VamErrors.forbidden();
        }
        return rows.get(0);
    }
}
