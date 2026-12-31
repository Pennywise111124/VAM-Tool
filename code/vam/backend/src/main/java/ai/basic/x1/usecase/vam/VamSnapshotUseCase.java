package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.port.minio.MinioProp;
import ai.basic.x1.adapter.port.minio.MinioService;
import cn.hutool.crypto.SecureUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.UUID;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Accepted versions. Each one is a JSON file of its own in storage that names exact label versions and is never written again.
 */
@Service
public class VamSnapshotUseCase {

    private static final String TIME = "'%Y-%m-%dT%H:%i:%s.%fZ'";

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamSequenceUseCase sequences;
    @Autowired
    private MinioService minioService;
    @Autowired
    private MinioProp minioProp;
    @Autowired
    private VamAttributeUseCase attributes;
    @Autowired
    private VamTagUseCase tags;

    /**
     * Call it in the transaction that accepts the task, after its event was written.
     */
    Map<String, Object> freeze(VamTask task, long rev, long userId) {
        var at = jdbc.queryForObject("SELECT DATE_FORMAT(UTC_TIMESTAMP(6), " + TIME + ")", Map.of(), String.class);
        var sequence = jdbc.queryForMap("SELECT source_key, dataset_version, class_version FROM vam_sequence WHERE id = :s", Map.of("s", task.getSequenceId()));
        var about = result("task", task.getId(), "kind", task.getKind(), "first_idx", task.getFirstIdx(), "last_idx", task.getLastIdx());
        if (task.getBoxMode() != null) {
            about.put("box_mode", task.getBoxMode());
        }
        var manifest = result("schema_version", 1, "task", about, "rev", rev, "accepted_by", userId, "at", at,
                "sequence", result("sequence_id", task.getSequenceId(), "source_key", sequence.get("source_key"), "dataset_version", sequence.get("dataset_version")),
                "class_version", sequence.get("class_version"),
                "classes", classes(task.getProjectId(), sequence.get("class_version")),
                "frames", frames(task), "labels", labels(task.getId()), "history", history(task.getId()));
        if ("points3d".equals(task.getKind())) {
            manifest.put("point_files", pointFiles(task.getId()));
        }
        var bytes = VamOperations.write(manifest).getBytes(StandardCharsets.UTF_8);
        var digest = SecureUtil.sha256().digestHex(bytes);
        var path = "vam/snapshots/" + task.getId() + "/" + rev + "-" + UUID.randomUUID() + ".json";
        write(path, bytes, "application/json");
        jdbc.update("INSERT INTO vam_snapshot (task_id, rev, manifest_uri, digest, accepted_by, at) VALUES (:t, :r, :m, :d, :u, UTC_TIMESTAMP(6))",
                Map.of("t", task.getId(), "r", rev, "m", path, "d", digest, "u", userId));
        var id = jdbc.queryForObject("SELECT id FROM vam_snapshot WHERE task_id = :t AND rev = :r", Map.of("t", task.getId(), "r", rev), Long.class);
        return result("snapshot_id", id, "rev", rev, "digest", digest);
    }

    public List<Map<String, Object>> list(long taskId, long userId) {
        access.requireTask(taskId, userId, false);
        return jdbc.queryForList("SELECT id AS snapshot_id, rev, digest, accepted_by, DATE_FORMAT(at, " + TIME + ") AS at FROM vam_snapshot WHERE task_id = :t ORDER BY rev", Map.of("t", taskId));
    }

    public byte[] file(long taskId, long rev, long userId) throws Exception {
        access.requireTask(taskId, userId, false);
        var rows = jdbc.queryForList("SELECT id, manifest_uri, digest FROM vam_snapshot WHERE task_id = :t AND rev = :r", Map.of("t", taskId, "r", rev));
        if (rows.isEmpty()) {
            throw VamErrors.forbidden();
        }
        return verified(rows.get(0));
    }

    /**
     * Reads the file of a vam_snapshot row and refuses it when a byte differs from what was accepted.
     */
    byte[] verified(Map<String, Object> row) throws Exception {
        var bytes = read((String) row.get("manifest_uri"));
        if (!SecureUtil.sha256().digestHex(bytes).equals(row.get("digest"))) {
            throw VamErrors.state("The stored file differs from the accepted version", Map.of("snapshot_id", row.get("id")));
        }
        return bytes;
    }

    byte[] read(String path) throws Exception {
        try (var in = minioService.getObject(minioProp.getBucketName(), path)) {
            return in.readAllBytes();
        }
    }

    void write(String path, byte[] bytes, String type) {
        try {
            minioService.uploadFileWithoutUrl(minioProp.getBucketName(), path, new ByteArrayInputStream(bytes), type, bytes.length);
        } catch (Exception e) {
            throw new IllegalStateException("Cannot store " + path, e);
        }
    }

    private List<Map<String, Object>> classes(long projectId, Object version) {
        var declared = attributes.all(projectId);
        var classes = new ArrayList<Map<String, Object>>();
        for (var row : jdbc.queryForList("SELECT class_key, name, kinds, code, counted FROM vam_class WHERE class_version = :v ORDER BY position", Map.of("v", version))) {
            var item = result("key", row.get("class_key"), "name", row.get("name"), "kinds", row.get("kinds"));
            VamProjectUseCase.addCode(item, row);
            classes.add(item);
        }
        tags.of(projectId).forEach(tag -> classes.add(result("key", tag.get("key"), "name", tag.get("name"), "kinds", VamTagUseCase.KIND)));
        classes.stream().filter(row -> declared.containsKey(row.get("key"))).forEach(row -> row.put("attributes", declared.get(row.get("key"))));
        return classes;
    }

    private List<Map<String, Object>> frames(VamTask task) {
        var versions = new LinkedHashMap<Object, Object>();
        jdbc.queryForList("SELECT dataset_id, source_version FROM vam_dataset_binding WHERE project_id = :p", Map.of("p", task.getProjectId()))
                .forEach(row -> versions.put(row.get("dataset_id"), row.get("source_version")));
        var range = Map.<String, Object>of("kind", task.getKind(), "first_idx", task.getFirstIdx(), "last_idx", task.getLastIdx());
        var frames = new ArrayList<Map<String, Object>>();
        for (var frame : sequences.frames(task.getSequenceId(), List.of(range))) {
            var sensors = new ArrayList<Map<String, Object>>();
            for (var item : (List<?>) frame.get("assets")) {
                var asset = (Map<?, ?>) item;
                sensors.add(result("sensor_key", asset.get("sensor_key"), "asset_key", asset.get("asset_key"), "dataset_id", asset.get("dataset_id"),
                        "source_version", versions.get(asset.get("dataset_id")), "data_id", asset.get("data_id")));
            }
            frames.add(result("frame", frame.get("frame"), "timestamp_us", frame.get("timestamp_us"), "pose", frame.get("pose"), "sensors", sensors));
        }
        return frames;
    }

    /**
     * The point file each frame has now, which is the last one that was taken. A frame keeps it when its last object is deleted.
     */
    private List<Map<String, Object>> pointFiles(long taskId) {
        var files = new TreeMap<Integer, Map<String, Object>>();
        jdbc.queryForList("SELECT frame, object_key, digest FROM vam_upload WHERE task_id = :t AND frame IS NOT NULL AND used_at IS NOT NULL ORDER BY used_at", Map.of("t", taskId))
                .forEach(row -> files.put(((Number) row.get("frame")).intValue(), result("frame", row.get("frame"), "path", row.get("object_key"), "sha256", row.get("digest"))));
        return new ArrayList<>(files.values());
    }

    private List<Map<String, Object>> labels(long taskId) {
        var labels = new ArrayList<Map<String, Object>>();
        jdbc.queryForList("SELECT l.external_id, l.rev, l.kind, l.class_key, l.track_id, l.source, v.payload, v.asset_key, u.digest AS file_digest, m.rev AS track_rev FROM vam_label_ref l " +
                "JOIN vam_label_version v ON v.label_id = l.id AND v.rev = l.rev LEFT JOIN vam_box_track_meta m ON m.label_id = l.id " +
                "LEFT JOIN vam_upload u ON u.object_key = v.asset_key WHERE l.task_id = :t AND l.deleted_at IS NULL ORDER BY l.id", Map.of("t", taskId)).forEach(row -> {
            if (row.get("track_rev") != null && !row.get("track_rev").equals(row.get("rev"))) {
                throw new IllegalStateException("Track data of label " + row.get("external_id") + " is at another revision");
            }
            var label = result("id", row.get("external_id"), "rev", row.get("rev"), "kind", row.get("kind"), "class", row.get("class_key"),
                    "track", row.get("track_id"), "source", row.get("source"), "data", VamOperations.parse(row.get("payload")).get("data"));
            if (row.get("asset_key") != null) {
                label.put("file", result("path", row.get("asset_key"), "sha256", row.get("file_digest")));
            }
            labels.add(label);
        });
        return labels;
    }

    private List<Map<String, Object>> history(long taskId) {
        var touched = new LinkedHashMap<Object, List<Object>>();
        jdbc.queryForList("SELECT x.event_id, l.external_id, x.frame, x.rev, x.source FROM vam_event_label x JOIN vam_event e ON e.id = x.event_id JOIN vam_label_ref l ON l.id = x.label_id WHERE e.task_id = :t ORDER BY x.id", Map.of("t", taskId))
                .forEach(row -> touched.computeIfAbsent(row.get("event_id"), key -> new ArrayList<>())
                        .add(result("id", row.get("external_id"), "frame", row.get("frame"), "rev", row.get("rev"), "source", row.get("source"))));
        var history = new ArrayList<Map<String, Object>>();
        jdbc.queryForList("SELECT id, actor, action, old_state, new_state, reason, DATE_FORMAT(at, " + TIME + ") AS at, task_rev FROM vam_event WHERE task_id = :t ORDER BY id", Map.of("t", taskId))
                .forEach(row -> history.add(result("task", taskId, "task_rev", row.get("task_rev"), "action", row.get("action"), "actor", row.get("actor"), "at", row.get("at"),
                        "old_state", row.get("old_state"), "new_state", row.get("new_state"), "reason", row.get("reason"), "labels", touched.getOrDefault(row.get("id"), List.of()))));
        return history;
    }
}
