package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.Export;
import ai.basic.x1.adapter.exception.ApiException;
import ai.basic.x1.usecase.exception.UsecaseCode;
import cn.hutool.crypto.SecureUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.interceptor.TransactionAspectSupport;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * The VAM package, version 1, described in docs/03_Data/09_Du_lieu.md. It is made from accepted versions only.
 */
@Service
public class VamPackageUseCase {

    private static final int MAX_BYTES = 200 * 1024 * 1024;
    private static final int MAX_FILES = 20_000;
    /**
     * Kinds this class and VamLabelUseCase handle. The others have a VamLabelPart, which says when it is ready.
     */
    private static final Set<String> KINDS = Set.of("box2d", "mask2d", "box3d");
    private static final List<String> REQUIRED = List.of("frames.jsonl", "labels.jsonl", "history.jsonl");

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamTaskUseCase tasks;
    @Autowired
    private VamLabelUseCase labels;
    @Autowired
    private VamSnapshotUseCase snapshots;
    @Autowired
    private VamAttributeUseCase attributes;
    @Autowired
    private VamTagUseCase tags;
    @Autowired
    private VamTrackLinkUseCase trackLinks;

    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> export(long projectId, Export request, long userId) throws Exception {
        access.requireManager(projectId, userId);
        if (!"vam".equals(request.getFormat())) {
            throw VamErrors.param("format must be vam");
        }
        var ids = new HashSet<>(request.getSnapshotIds());
        var rows = jdbc.queryForList("SELECT x.id, x.task_id, x.rev, x.manifest_uri, x.digest, t.sequence_id FROM vam_snapshot x JOIN vam_task t ON t.id = x.task_id " +
                "JOIN vam_sequence s ON s.id = t.sequence_id WHERE s.project_id = :p AND x.id IN (:i) ORDER BY x.task_id", Map.of("p", projectId, "i", ids));
        if (rows.size() != ids.size()) {
            throw VamErrors.forbidden();
        }
        if (rows.stream().map(row -> row.get("sequence_id")).distinct().count() != 1 || rows.stream().map(row -> row.get("task_id")).distinct().count() != rows.size()) {
            throw VamErrors.param("Choose versions of one segment, at most one for each task");
        }
        var files = new TreeMap<String, byte[]>();
        var frames = new TreeMap<Integer, Map<String, Object>>();
        var labelLines = new StringBuilder();
        var historyLines = new StringBuilder();
        var taskList = new ArrayList<Object>();
        var versions = new ArrayList<Object>();
        var objects = new LinkedHashMap<Long, Map<String, Object>>();
        int count = 0;
        Map<String, Object> first = null;
        // Attributes are only ever added, so the version frozen last knows all of them.
        Object classes = null;
        long latest = 0;
        for (var row : rows) {
            var frozen = VamOperations.parse(new String(snapshots.verified(row), StandardCharsets.UTF_8));
            first = first == null ? frozen : first;
            if (((Number) row.get("id")).longValue() > latest) {
                latest = ((Number) row.get("id")).longValue();
                classes = frozen.get("classes");
            }
            var task = map(frozen.get("task"));
            taskList.add(task);
            versions.add(result("snapshot_id", row.get("id"), "task", task.get("task"), "rev", row.get("rev"), "digest", row.get("digest"),
                    "accepted_by", frozen.get("accepted_by"), "at", frozen.get("at")));
            for (var frame : maps(frozen.get("frames"))) {
                var known = frames.putIfAbsent((Integer) frame.get("frame"), frame);
                if (known != null) {
                    var sensors = new ArrayList<Object>(maps(known.get("sensors")));
                    maps(frame.get("sensors")).stream().filter(sensor -> !sensors.contains(sensor)).forEach(sensors::add);
                    known.put("sensors", sensors);
                }
            }
            var part = labels.part(task.get("kind"));
            var frozenLabels = maps(frozen.get("labels"));
            var known = new HashMap<String, Object>();
            frozenLabels.stream().filter(label -> label.get("track") != null).forEach(label -> known.putIfAbsent((String) label.get("track"), label.get("class")));
            objects.put((Long) row.get("task_id"), known);
            var records = new ArrayList<Map<String, Object>>();
            for (var label : frozenLabels) {
                var data = new LinkedHashMap<>(map(label.get("data")));
                var line = result("task", task.get("task"), "id", label.get("id"), "rev", label.get("rev"), "kind", label.get("kind"), "class", label.get("class"),
                        "track", label.get("track"), "source", label.get("source"), "data", data);
                records.add(line);
                if (part == null && label.get("file") != null) {
                    var file = map(label.get("file"));
                    var bytes = snapshots.read((String) file.get("path"));
                    if (!SecureUtil.sha256().digestHex(bytes).equals(file.get("sha256"))) {
                        throw VamErrors.state("A stored mask differs from the accepted version", Map.of("label_id", label.get("id")));
                    }
                    var name = "assets/" + label.get("id") + ".png";
                    if (files.containsKey(name)) {
                        name = "assets/" + task.get("task") + "/" + label.get("id") + ".png";
                    }
                    files.put(name, bytes);
                    line.put("frame", data.remove("frame"));
                    data.remove("sha256");
                    data.put("mask", name);
                }
            }
            if (part != null) {
                part.write(task.get("task"), frozen, records, files);
            }
            records.forEach(line -> labelLines.append(VamOperations.write(line)).append('\n'));
            count += records.size();
            maps(frozen.get("history")).forEach(event -> historyLines.append(VamOperations.write(event)).append('\n'));
        }
        files.put("frames.jsonl", lines(frames.values()));
        files.put("labels.jsonl", labelLines.toString().getBytes(StandardCharsets.UTF_8));
        files.put("history.jsonl", historyLines.toString().getBytes(StandardCharsets.UTF_8));
        var list = new ArrayList<Object>();
        files.forEach((name, bytes) -> list.add(result("path", name, "size", bytes.length, "sha256", SecureUtil.sha256().digestHex(bytes))));
        var notIncluded = List.of("Original images and point clouds, only references are included", "Review issues and their replies");
        var manifest = result("schema_version", 1, "sequence", first.get("sequence"), "class_version", first.get("class_version"), "classes", classes,
                "coordinates", result("box2d", "pixels of the original image, top left corner", "polygon2d, polyline2d, points2d, ellipse2d, cuboid2d", "pixels of the original image", "mask2d", "pixels of the original image, nonzero is the object", "box3d", "ego, meters, quaternion w x y z",
                        "points3d", "order of the points in the original point cloud", "lane, boundary, map_area, map_point", "world, meters"),
                "tasks", taskList, "track_links", trackLinks.among(objects), "snapshots", versions, "files", list, "not_included", notIncluded);
        var zip = new ByteArrayOutputStream();
        try (var out = new ZipOutputStream(zip)) {
            add(out, "manifest.json", VamOperations.write(manifest).getBytes(StandardCharsets.UTF_8));
            for (var file : files.entrySet()) {
                add(out, file.getKey(), file.getValue());
            }
        }
        var id = UUID.randomUUID().toString();
        var path = "vam/exports/" + projectId + "/" + id + ".zip";
        snapshots.write(path, zip.toByteArray(), "application/zip");
        var report = result("tasks", taskList.size(), "labels", count, "files", files.size() + 1, "size", zip.size(),
                "sha256", SecureUtil.sha256().digestHex(zip.toByteArray()), "not_included", notIncluded);
        job(id, projectId, userId, "export", path, report);
        return result("job_id", id, "report", report);
    }

    /**
     * The package of an export, or the original file of an import.
     */
    public byte[] file(String jobId, long userId) throws Exception {
        var rows = jdbc.queryForList("SELECT project_id, output_uri FROM vam_background_job WHERE id = :j AND kind IN ('export', 'package')", Map.of("j", jobId));
        if (rows.isEmpty()) {
            throw VamErrors.forbidden();
        }
        access.requireManager((Long) rows.get(0).get("project_id"), userId);
        return snapshots.read((String) rows.get(0).get("output_uri"));
    }

    /**
     * Checks a package against the project and, when confirmed, writes all of it. Nothing is kept when any record is wrong.
     * The new tasks have no people yet, and labels keep their public id, object id and revision.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> importPackage(long projectId, byte[] zip, boolean confirm, long userId) throws Exception {
        jdbc.queryForList("SELECT id FROM vam_project WHERE id = :p FOR UPDATE", Map.of("p", projectId));
        access.requireManager(projectId, userId);
        var files = unzip(zip);
        var errors = new ArrayList<Map<String, Object>>();
        var warnings = new ArrayList<Map<String, Object>>();
        var unsupported = new ArrayList<Map<String, Object>>();
        var created = new LinkedHashMap<Object, VamTask>();
        var taskReport = new ArrayList<Map<String, Object>>();
        var digest = SecureUtil.sha256().digestHex(zip);
        int labelCount = 0;
        int maskCount = 0;
        try {
            var manifest = manifest(files);
            var sequence = map(manifest.get("sequence"));
            var target = sequence(projectId, sequence, manifest.get("class_version"));
            var listed = frames(files.get("frames.jsonl"), target);
            for (var item : manifest.get("classes") == null ? List.<Map<String, Object>>of() : maps(manifest.get("classes"))) {
                if (VamTagUseCase.KIND.equals(item.get("kinds"))) {
                    tags.merge(projectId, item.get("key"), item.get("name"));
                }
                if (item.get("attributes") != null) {
                    attributes.merge(projectId, (String) item.get("key"), maps(item.get("attributes")));
                }
            }
            var skipped = new HashSet<>();
            var events = new LinkedHashMap<Object, Long>();
            var batches = new LinkedHashMap<Object, VamLabelUseCase.Batch>();
            for (var source : maps(manifest.get("tasks"))) {
                var number = source.get("task");
                if (events.containsKey(number) || skipped.contains(number)) {
                    throw broken("The task " + number + " appears twice");
                }
                var part = labels.part(source.get("kind"));
                if (!(KINDS.contains(source.get("kind")) || part != null && part.isReady()) || !(source.get("box_mode") == null || Set.of("manual", "interpolate").contains(source.get("box_mode")))) {
                    unsupported.add(result("task", number, "kind", source.get("kind"), "box_mode", source.get("box_mode"), "reason", "VAM cannot import this task type yet"));
                    skipped.add(number);
                    continue;
                }
                var task = createTask(source, target, listed);
                created.put(number, task);
                events.put(number, tasks.event(task.getId(), userId, "import", null, "unassigned", "source task " + number + ", package " + digest, 1, null));
                if (part != null) {
                    batches.put(number, labels.importBatch(task, files, confirm, userId));
                }
                taskReport.add(result("source_task", number, "task_id", confirm ? task.getId() : null, "kind", task.getKind()));
            }
            var seen = new HashSet<String>();
            var shapes = new HashSet<String>();
            for (var line : lines(files.get("labels.jsonl"))) {
                var number = line.get("task");
                if (skipped.contains(number)) {
                    unsupported.add(result("task", number, "id", line.get("id"), "kind", line.get("kind"), "reason", "Belongs to a task that cannot be imported yet"));
                    continue;
                }
                try {
                    var task = created.get(number);
                    if (task == null || !seen.add(number + "\n" + line.get("id"))) {
                        throw VamGeometry.invalid(String.valueOf(line.get("id")), "id", null, task == null ? "The task is not in the package" : "The id appears twice");
                    }
                    if (batches.containsKey(number)) {
                        labels.importInto(batches.get(number), line);
                        labelCount++;
                        continue;
                    }
                    var mask = "mask2d".equals(line.get("kind")) ? files.get(String.valueOf(map(line.get("data")).get("mask"))) : null;
                    labels.importLabel(task, events.get(number), line, mask, confirm, userId, shapes, warnings);
                    labelCount++;
                    maskCount += mask == null ? 0 : 1;
                } catch (ApiException e) {
                    errors.add(result("task", number, "id", line.get("id"), "message", e.getMessage(), "detail", e.getData()));
                }
            }
            // References between labels can only be checked when every record of the task was read.
            for (var batch : batches.entrySet()) {
                if (errors.stream().noneMatch(error -> batch.getKey().equals(error.get("task")))) {
                    try {
                        labels.finishImport(batch.getValue(), events.get(batch.getKey()));
                    } catch (ApiException e) {
                        errors.add(result("task", batch.getKey(), "id", e.getData() == null ? null : e.getData().get("label_id"),
                                "message", e.getMessage(), "detail", e.getData()));
                    }
                }
            }
            // Links need the objects of both tasks, so they come last.
            for (var link : manifest.get("track_links") == null || !errors.isEmpty() ? List.<Map<String, Object>>of() : maps(manifest.get("track_links"))) {
                var left = map(link.get("left"));
                var right = map(link.get("right"));
                if (skipped.contains(left.get("task")) || skipped.contains(right.get("task"))) {
                    continue;
                }
                try {
                    trackLinks.restore(created.get(left.get("task")), (String) left.get("track"), created.get(right.get("task")), (String) right.get("track"), userId);
                } catch (ApiException e) {
                    errors.add(result("task", left.get("task"), "id", null, "message", e.getMessage(), "detail", e.getData()));
                }
            }
        } catch (ClassCastException | NullPointerException e) {
            throw broken("A field is missing or has the wrong type");
        }
        var report = result("valid", errors.isEmpty(), "tasks", taskReport, "labels", labelCount, "masks", maskCount,
                "errors", errors, "warnings", warnings, "unsupported", unsupported, "sha256", digest);
        if (!confirm) {
            TransactionAspectSupport.currentTransactionStatus().setRollbackOnly();
            return result("confirmed", false, "report", report);
        }
        if (!errors.isEmpty()) {
            throw new ApiException(HttpStatus.UNPROCESSABLE_ENTITY, UsecaseCode.INVALID_LABEL, "The package has errors, nothing was imported", report);
        }
        var id = UUID.randomUUID().toString();
        var path = "vam/imports/" + projectId + "/" + id + ".zip";
        snapshots.write(path, zip, "application/zip");
        job(id, projectId, userId, "package", path, report);
        return result("job_id", id, "confirmed", true, "report", report);
    }

    private static Map<String, byte[]> unzip(byte[] zip) {
        var files = new LinkedHashMap<String, byte[]>();
        long total = 0;
        try (var in = new ZipInputStream(new ByteArrayInputStream(zip), StandardCharsets.UTF_8)) {
            for (var entry = in.getNextEntry(); entry != null; entry = in.getNextEntry()) {
                var name = entry.getName();
                if (!name.matches("(manifest\\.json|(frames|labels|history)\\.jsonl|assets/([A-Za-z0-9_-]+/)?[A-Za-z0-9._-]+|assets/points/[0-9]+/[0-9]+\\.label\\.gz)")) {
                    throw broken("The file name " + name + " is not allowed");
                }
                var bytes = in.readNBytes((int) (MAX_BYTES - total + 1));
                total += bytes.length;
                if (total > MAX_BYTES || files.size() >= MAX_FILES) {
                    throw broken("The package is too large");
                }
                if (files.put(name, bytes) != null) {
                    throw broken("The file " + name + " appears twice");
                }
            }
        } catch (IOException | IllegalArgumentException e) {
            throw broken("The file is not a readable zip");
        }
        return files;
    }

    private static Map<String, Object> manifest(Map<String, byte[]> files) {
        if (!files.containsKey("manifest.json") || !files.keySet().containsAll(REQUIRED)) {
            throw broken("The package needs manifest.json, frames.jsonl, labels.jsonl and history.jsonl");
        }
        var manifest = json(new String(files.get("manifest.json"), StandardCharsets.UTF_8));
        if (!Integer.valueOf(1).equals(manifest.get("schema_version"))) {
            throw broken("Only schema_version 1 is supported");
        }
        var listed = new HashSet<Object>(Set.of("manifest.json"));
        for (var file : maps(manifest.get("files"))) {
            var bytes = files.get(String.valueOf(file.get("path")));
            if (bytes == null || !Objects.equals(file.get("size"), bytes.length) || !SecureUtil.sha256().digestHex(bytes).equals(file.get("sha256"))) {
                throw broken("The file " + file.get("path") + " is missing or was changed");
            }
            listed.add(file.get("path"));
        }
        if (!listed.equals(files.keySet())) {
            throw broken("The package has files that the manifest does not list");
        }
        return manifest;
    }

    private Map<String, Object> sequence(long projectId, Map<String, Object> source, Object classVersion) {
        var rows = jdbc.queryForList("SELECT * FROM vam_sequence WHERE project_id = :p AND source_key = :k AND dataset_version = :v AND status = 'ready' FOR UPDATE",
                Map.of("p", projectId, "k", source.get("source_key"), "v", source.get("dataset_version")));
        if (rows.isEmpty()) {
            throw VamErrors.state("Register the segment " + source.get("source_key") + ", version " + source.get("dataset_version") + ", in this project first", Map.of("project_id", projectId));
        }
        if (!rows.get(0).get("class_version").equals(classVersion)) {
            throw VamErrors.state("The class catalogue of the project differs from the package", Map.of("project_id", projectId));
        }
        if (jdbc.queryForObject("SELECT COUNT(*) FROM vam_task WHERE sequence_id = :s", Map.of("s", rows.get(0).get("id")), Long.class) > 0) {
            throw VamErrors.state("The segment already has tasks, import into an empty project", Map.of("sequence_id", rows.get(0).get("id")));
        }
        return rows.get(0);
    }

    /**
     * The frames that the package lists, each of them known to the project with the same time
     */
    private Set<Object> frames(byte[] file, Map<String, Object> target) {
        var listed = new HashSet<>();
        var known = new LinkedHashMap<Object, Object>();
        jdbc.queryForList("SELECT idx, timestamp_us FROM vam_frame WHERE sequence_id = :s", Map.of("s", target.get("id"))).forEach(row -> known.put(row.get("idx"), row.get("timestamp_us")));
        for (var frame : lines(file)) {
            if (known.get(frame.get("frame")) == null || (Long) known.get(frame.get("frame")) != ((Number) frame.get("timestamp_us")).longValue()) {
                throw VamErrors.state("Frame " + frame.get("frame") + " is missing in the project or has another time", Map.of("sequence_id", target.get("id")));
            }
            if (!listed.add(frame.get("frame"))) {
                throw broken("The frame " + frame.get("frame") + " appears twice in frames.jsonl");
            }
        }
        return listed;
    }

    private VamTask createTask(Map<String, Object> source, Map<String, Object> target, Set<Object> listed) {
        int first = (Integer) source.get("first_idx");
        int last = (Integer) source.get("last_idx");
        var frames = jdbc.queryForObject("SELECT COUNT(*) FROM vam_frame WHERE sequence_id = :s AND idx BETWEEN :f AND :l", Map.of("s", target.get("id"), "f", first, "l", last), Long.class);
        if (first > last || frames != (long) last - first + 1) {
            throw broken("Task " + source.get("task") + " covers frames that are not in the project");
        }
        for (int frame = first; frame <= last; frame++) {
            if (!listed.contains(frame)) {
                throw broken("Task " + source.get("task") + " needs frame " + frame + ", which frames.jsonl does not list");
            }
        }
        tasks.requireOnlyMap(((Number) target.get("id")).longValue(), source.get("kind"));
        var isBox = VamTaskUseCase.BOX_KINDS.contains(source.get("kind"));
        if (isBox && source.get("box_mode") == null) {
            throw broken("Task " + source.get("task") + " has no box_mode");
        }
        var key = new GeneratedKeyHolder();
        jdbc.update("INSERT INTO vam_task (sequence_id, kind, first_idx, last_idx, box_mode, created_at) VALUES (:s, :k, :f, :l, :b, UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("s", target.get("id")).addValue("k", source.get("kind")).addValue("f", first).addValue("l", last)
                        .addValue("b", isBox ? source.get("box_mode") : null), key);
        return new VamTask(jdbc.queryForMap("SELECT * FROM vam_task WHERE id = :t", Map.of("t", key.getKey().longValue())), target);
    }

    private void job(String id, long projectId, long userId, String kind, String path, Map<String, Object> report) {
        jdbc.update("INSERT INTO vam_background_job (id, project_id, owner, kind, state, progress, output_uri, report, created_at) VALUES (:id, :p, :u, :k, 'done', 100, :o, :r, UTC_TIMESTAMP(6))",
                Map.of("id", id, "p", projectId, "u", userId, "k", kind, "o", path, "r", VamOperations.write(report)));
    }

    private static void add(ZipOutputStream out, String name, byte[] bytes) throws IOException {
        var entry = new ZipEntry(name);
        entry.setTime(315_532_800_000L + 86_400_000L);
        out.putNextEntry(entry);
        out.write(bytes);
        out.closeEntry();
    }

    private static byte[] lines(Iterable<?> records) {
        var text = new StringBuilder();
        records.forEach(record -> text.append(VamOperations.write(record)).append('\n'));
        return text.toString().getBytes(StandardCharsets.UTF_8);
    }

    private static List<Map<String, Object>> lines(byte[] file) {
        var records = new ArrayList<Map<String, Object>>();
        for (var line : new String(file, StandardCharsets.UTF_8).split("\n")) {
            if (!line.isBlank()) {
                records.add(json(line));
            }
        }
        return records;
    }

    private static Map<String, Object> json(String text) {
        try {
            return Objects.requireNonNull(VamOperations.parse(text));
        } catch (IllegalStateException e) {
            throw broken("The package has a line that is not a JSON object");
        }
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> map(Object value) {
        return (Map<String, Object>) Objects.requireNonNull(value);
    }

    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> maps(Object value) {
        return (List<Map<String, Object>>) Objects.requireNonNull(value);
    }

    private static ApiException broken(String message) {
        return VamErrors.param(message);
    }
}
