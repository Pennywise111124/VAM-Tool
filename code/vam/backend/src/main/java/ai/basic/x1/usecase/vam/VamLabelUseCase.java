package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.LabelOp;
import ai.basic.x1.adapter.dto.vam.VamRequests.PointFile;
import ai.basic.x1.adapter.dto.vam.VamRequests.SaveLabels;
import ai.basic.x1.adapter.dto.vam.VamRequests.SetBoxMode;
import ai.basic.x1.adapter.port.minio.MinioProp;
import ai.basic.x1.adapter.port.minio.MinioService;
import ai.basic.x1.usecase.exception.UsecaseCode;
import cn.hutool.core.util.StrUtil;
import cn.hutool.crypto.SecureUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import javax.imageio.ImageIO;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import java.util.regex.Pattern;
import java.util.zip.GZIPInputStream;

import static ai.basic.x1.usecase.vam.VamGeometry.invalid;
import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Reads and writes the labels of a task. A request changes all of its labels or none of them,
 * and labels it does not name keep their revision and content.
 */
@Service
public class VamLabelUseCase {

    private static final Pattern ID = Pattern.compile("[A-Za-z0-9._-]{1,64}");
    private static final int MAX_Z = 100000;
    /**
     * Fields of a key frame that hold until the next key frame and are not geometry
     */
    static final List<String> CARRIED = List.of("attributes", "z");
    /**
     * manual is drawn by a person, ai is a suggestion taken as it was, ai_edited one that a person changed
     */
    private static final List<String> AI_SOURCES = List.of("ai", "ai_edited");
    private static final Pattern POINT_FILE = Pattern.compile("(\\d{1,9})\\.label\\.gz");
    /**
     * Four bytes for each point, more than any point cloud in use
     */
    private static final int MAX_POINT_BYTES = 4 * 5_000_000;
    public static final int MAX_UPLOAD_BYTES = 20 * 1024 * 1024;
    private static final long MAX_MASK_PIXELS = 100_000_000L;

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamLeaseUseCase leases;
    @Autowired
    private VamOperations operations;
    @Autowired
    private VamTaskUseCase tasks;
    @Autowired
    private MinioService minioService;
    @Autowired
    private MinioProp minioProp;
    @Autowired
    private VamAttributeUseCase attributes;
    @Autowired
    private VamTagUseCase tags;
    @Autowired
    private VamPointUseCase points;
    @Autowired
    private VamMapUseCase map;
    @Autowired
    private VamTrackLinkUseCase trackLinks;
    @Value("${vam.upload.keep-hours}")
    private int keepHours;

    /**
     * A label while a request is being applied
     */
    static class Label {
        Long id;
        String externalId;
        String kind;
        String track;
        String classKey;
        String source;
        /**
         * What the history says about this change: the model behind it, and how long a person worked on it, null when nobody measured
         */
        String modelVersion;
        Long activeMs;
        long rev;
        /**
         * A shape of one frame was given an object id
         */
        boolean tracked;
        boolean deleted;
        Map<String, Object> data;
        /**
         * Attributes of the class, read when they are first needed
         */
        List<Map<String, Object>> attributes;
        String assetKey;
        final TreeSet<Integer> frames = new TreeSet<>();
        /**
         * Computed boxes that became key frames so that a deletion moves nothing else
         */
        final TreeSet<Integer> preserved = new TreeSet<>();
    }

    /**
     * One request, or one task of an import, as a {@link VamLabelPart} sees it
     */
    class Batch {
        final VamTask task;
        /**
         * Labels that will be written, by public id. A label that was not named is added with touch.
         */
        final Map<String, Label> labels;
        /**
         * Uploaded files the request names, empty when it has none
         */
        final List<PointFile> pointFiles;
        /**
         * Owner of the uploads the request may use
         */
        final String sessionRef;
        final long userId;
        /**
         * Files of the package by path, null outside an import
         */
        final Map<String, byte[]> files;
        /**
         * False when a package is only checked, so nothing goes to storage
         */
        final boolean storeFiles;

        private Batch(VamTask task, Map<String, Label> labels, List<PointFile> pointFiles, String sessionRef, long userId, Map<String, byte[]> files, boolean storeFiles) {
            this.task = task;
            this.labels = labels;
            this.pointFiles = pointFiles == null ? List.of() : pointFiles;
            this.sessionRef = sessionRef;
            this.userId = userId;
            this.files = files;
            this.storeFiles = storeFiles;
        }

        /**
         * All labels of the task as they are after the request so far, without the deleted ones. Look only, change one with touch.
         */
        List<Label> all() {
            var after = new LinkedHashMap<String, Label>();
            load(task.getId(), null).forEach(label -> after.put(label.externalId, label));
            after.putAll(labels);
            after.values().removeIf(label -> label.deleted);
            return new ArrayList<>(after.values());
        }

        /**
         * A label to change. It gets one new revision, however often it is touched.
         *
         * @return null when it does not exist or is deleted
         */
        Label touch(String externalId) {
            var label = labels.get(externalId);
            if (label == null) {
                label = load(task.getId(), externalId).stream().filter(item -> !item.deleted).findFirst().orElse(null);
                if (label != null) {
                    labels.put(externalId, label);
                }
            }
            return label == null || label.deleted ? null : label;
        }

        /**
         * Takes attributes and group from the data of a request or a record, with the same rules as other labels
         */
        void describe(Label label, Map<String, Object> data) {
            VamLabelUseCase.this.describe(task, label, data);
        }

        void changeClass(Label label, String key) {
            VamLabelUseCase.this.changeClass(task, label, key);
        }

        Integer frameInTask(String id, Object value) {
            return VamLabelUseCase.frameInTask(task, id, value);
        }
    }

    /**
     * @return null for the kinds this class handles itself
     */
    VamLabelPart part(Object taskKind) {
        return "points3d".equals(taskKind) ? points : "lane".equals(taskKind) ? map : null;
    }

    /**
     * @param frame        when given, only what is visible or recorded at that frame
     * @param interpolated also list the computed boxes of whole tracks
     */
    @Transactional(readOnly = true)
    public Map<String, Object> read(long taskId, Integer frame, boolean interpolated, long userId) {
        var task = access.requireTask(taskId, userId, false);
        var timeline = frame == null && !interpolated ? null : timeline(task);
        if (frame != null && (frame < task.getFirstIdx() || frame > task.getLastIdx())) {
            timeline = null;
        }
        var labels = new ArrayList<Map<String, Object>>();
        for (var label : load(taskId, null)) {
            var item = result("id", label.externalId, "rev", label.rev, "kind", label.kind, "class", label.classKey, "track", label.track, "source", label.source);
            if (frame == null) {
                item.put("data", label.data);
                if (interpolated && isTrack(label.kind)) {
                    item.put("interpolated", computed(task, label, timeline));
                }
            } else if (isTrack(label.kind)) {
                var shown = VamInterpolation.at(label.kind, label.data, frame, label.track == null ? null : timeline);
                item.put("frame", frame);
                item.put("state", shown.state);
                item.put("data", shown.keyframe);
                for (var key : List.of("attributes", "group")) {
                    if (label.data.containsKey(key)) {
                        item.put(key, label.data.get(key));
                    }
                }
                if (shown.reason != null) {
                    item.put("reason", shown.reason);
                }
            } else if (VamTask.MAP_KINDS.contains(label.kind) || Objects.equals(label.data.get("frame"), frame)) {
                item.put("data", label.data);
            } else {
                continue;
            }
            labels.add(item);
        }
        var answer = result("task_id", taskId, "task_rev", task.getRev(), "class_version", task.getClassVersion(), "labels", labels);
        if (task.getBoxMode() != null) {
            answer.put("box_mode", task.getBoxMode());
        }
        return answer;
    }

    private static List<Map<String, Object>> computed(VamTask task, Label label, VamInterpolation.Timeline timeline) {
        var boxes = new ArrayList<Map<String, Object>>();
        for (int frame = task.getFirstIdx(); timeline != null && frame <= task.getLastIdx(); frame++) {
            var shown = VamInterpolation.at(label.kind, label.data, frame, label.track == null ? null : timeline);
            if ("interpolated".equals(shown.state)) {
                boxes.add(shown.keyframe);
            }
        }
        return boxes;
    }

    /**
     * To look at before changing the mode: how many boxes appear with interpolate, or disappear with manual.
     */
    @Transactional(readOnly = true)
    public Map<String, Object> boxMode(long taskId, long userId) {
        var task = access.requireTask(taskId, userId, false);
        requireBoxes(task);
        return result("task_id", taskId, "task_rev", task.getRev(), "box_mode", task.getBoxMode(), "interpolated_boxes", computedBoxes(task));
    }

    /**
     * Key frames stay as they are, whichever mode is chosen.
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> setBoxMode(long taskId, SetBoxMode request, String token, long userId) {
        var task = access.requireTask(taskId, userId, true);
        var content = Map.of("task_rev", request.getTaskRev(), "box_mode", request.getBoxMode());
        var earlier = operations.find(taskId, userId, request.getClientOp(), "box_mode", content);
        if (earlier != null) {
            return earlier;
        }
        leases.requireWritable(task, request.getLeaseId(), token, userId, request.getTaskRev());
        requireBoxes(task);
        if (request.getBoxMode().equals(task.getBoxMode())) {
            throw VamErrors.state("The task already uses this mode", Map.of("task_id", taskId, "box_mode", task.getBoxMode()));
        }
        var rev = task.getRev() + 1;
        jdbc.update("UPDATE vam_task SET box_mode = :m, rev = :v WHERE id = :t", Map.of("m", request.getBoxMode(), "v", rev, "t", taskId));
        tasks.event(taskId, userId, "box_mode", task.getState(), task.getState(), task.getBoxMode() + " -> " + request.getBoxMode(), rev, request.getClientOp());
        var answer = result("task_id", taskId, "task_rev", rev, "client_op", request.getClientOp(), "box_mode", request.getBoxMode(), "interpolated_boxes", computedBoxes(task));
        operations.save(taskId, userId, request.getClientOp(), "box_mode", content, answer);
        return answer;
    }

    private static void requireBoxes(VamTask task) {
        if (task.getBoxMode() == null) {
            throw VamErrors.param("box_mode is only for box tasks");
        }
    }

    private long computedBoxes(VamTask task) {
        var timeline = readTimeline(task);
        return load(task.getId(), null).stream().filter(label -> isTrack(label.kind)).mapToLong(label -> computed(task, label, timeline).size()).sum();
    }

    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> save(long taskId, SaveLabels request, String token, long userId) {
        var task = access.requireTask(taskId, userId, true);
        // The lease may be a new one when a lost answer is asked for again, so it is not part of the content.
        var content = result("task_rev", request.getTaskRev(), "ops", request.getOps());
        if (request.getPointFiles() != null) {
            content.put("point_files", request.getPointFiles());
        }
        var earlier = operations.find(taskId, userId, request.getClientOp(), "labels", content);
        if (earlier != null) {
            return earlier;
        }
        leases.requireWritable(task, request.getLeaseId(), token, userId, request.getTaskRev());

        var part = part(task.getKind());
        if (request.getPointFiles() != null && !"points3d".equals(task.getKind())) {
            throw invalid(null, "point_files", null, "Only a 3D segmentation task takes point files");
        }
        var labels = new LinkedHashMap<String, Label>();
        var batch = new Batch(task, labels, request.getPointFiles(), sessionRef(token), userId, null, true);
        for (var op : request.getOps()) {
            if (!ID.matcher(op.getId()).matches()) {
                throw invalid(op.getId(), "id", null, "Use 1 to 64 letters, digits, dots, dashes or underscores");
            }
            var label = labels.get(op.getId());
            if (label == null) {
                label = load(taskId, op.getId()).stream().findFirst().orElse(null);
                if (label != null) {
                    labels.put(op.getId(), label);
                }
            }
            if ("create".equals(op.getOp())) {
                if (label != null || op.getBaseRev() != 0) {
                    throw invalid(op.getId(), "id", null, "A new label needs a new id and base_rev 0");
                }
                labels.put(op.getId(), create(batch, op));
                continue;
            }
            if (label == null) {
                throw invalid(op.getId(), "id", null, "The label does not exist");
            }
            if (label.rev != op.getBaseRev() || label.deleted) {
                throw VamErrors.conflict(UsecaseCode.STALE_REV, Map.of("task_id", taskId, "current_rev", task.getRev(), "label_id", op.getId()));
            }
            if (part == null) {
                change(task, label, op);
            } else {
                requireReady(part, op.getId());
                part.change(batch, label, op);
            }
            if (op.getActiveMs() != null) {
                label.activeMs = (label.activeMs == null ? 0 : label.activeMs) + op.getActiveMs();
            }
            if ("ai".equals(label.source) && !label.deleted) {
                label.source = "ai_edited";
            }
        }
        if (part != null) {
            part.finish(batch);
        }
        labels.values().forEach(VamLabelUseCase::requireOneFrame);
        requireSingleShapes(taskId, labels);

        var linked = trackLinks.linked(task, userId);
        var rev = task.getRev() + 1;
        jdbc.update("UPDATE vam_task SET rev = :v WHERE id = :t", Map.of("v", rev, "t", taskId));
        var eventId = tasks.event(taskId, userId, "save_labels", task.getState(), task.getState(), null, rev, request.getClientOp());
        var changed = new ArrayList<Map<String, Object>>();
        for (var label : labels.values()) {
            store(taskId, eventId, label);
            var item = result("id", label.externalId, "rev", label.rev);
            if (label.deleted) {
                item.put("deleted", true);
            } else if (request.getOps().stream().anyMatch(op -> op.getId().equals(label.externalId) && "delete".equals(op.getOp()))) {
                item.put("excluded_frames", label.data.get("excluded_frames"));
                item.put("preserved_frames", label.preserved);
            }
            changed.add(item);
        }
        if (part != null) {
            part.stored(batch);
        }
        trackLinks.follow(task, linked, userId);
        var answer = result("task_id", taskId, "task_rev", rev, "client_op", request.getClientOp(), "changed", changed);
        operations.save(taskId, userId, request.getClientOp(), "labels", content, answer);
        return answer;
    }

    private static void requireReady(VamLabelPart part, String id) {
        if (!part.isReady()) {
            throw invalid(id, "kind", null, "This kind cannot be saved yet");
        }
    }

    private Label create(Batch batch, LabelOp op) {
        var task = batch.task;
        var id = op.getId();
        if (!task.takes(op.getKind())) {
            throw invalid(id, "kind", null, "A " + task.getKind() + " task does not take this kind of label");
        }
        var fromModel = AI_SOURCES.contains(String.valueOf(op.getSource()));
        if (!fromModel && !"manual".equals(op.getSource())) {
            throw invalid(id, "source", null, "The source must be manual, ai or ai_edited");
        }
        if (fromModel ? StrUtil.isBlank(op.getModelVersion()) : op.getModelVersion() != null) {
            throw invalid(id, "model_version", null, fromModel ? "A label from a model needs model_version" : "Only a label from a model has model_version");
        }
        if (op.getTrack() != null && !op.getTrack().matches("\\S(.{0,62}\\S)?")) {
            throw invalid(id, "track", null, "The object id must have 1 to 64 characters");
        }
        var label = new Label();
        label.externalId = id;
        label.kind = op.getKind();
        label.track = op.getTrack();
        label.source = op.getSource();
        label.modelVersion = op.getModelVersion();
        label.activeMs = op.getActiveMs() == null ? null : op.getActiveMs().longValue();
        label.classKey = classKey(task, label, op.getClassKey());
        var data = op.getData() == null ? Map.<String, Object>of() : op.getData();
        var part = part(task.getKind());
        if (part != null) {
            requireReady(part, id);
            part.create(batch, label, op);
        } else if (isTrack(label.kind)) {
            label.data = createTrack(task, label, data);
        } else {
            createMask(task, label, op, data, batch.sessionRef, batch.userId);
        }
        return label;
    }

    private Map<String, Object> createTrack(VamTask task, Label label, Map<String, Object> data) {
        var id = label.externalId;
        var is2d = VamTask.IMAGE_SHAPES.contains(label.kind);
        only(id, data, is2d ? List.of("camera", "keyframes", "excluded_frames", "attributes", "group") : List.of("space", "size", "keyframes", "excluded_frames", "attributes", "group"));
        var stored = new LinkedHashMap<String, Object>();
        if (is2d) {
            stored.put("camera", data.get("camera"));
        } else {
            if (!"ego".equals(data.get("space"))) {
                throw invalid(id, "space", null, "Boxes are stored in the ego frame");
            }
            stored.put("space", "ego");
            stored.put("size", VamGeometry.size(id, null, data.get("size")));
        }
        if (data.get("excluded_frames") != null && !List.of().equals(data.get("excluded_frames"))) {
            throw invalid(id, "excluded_frames", null, "A new track has no deleted frames");
        }
        stored.put("excluded_frames", new ArrayList<>());
        stored.put("keyframes", new ArrayList<>());
        label.data = stored;
        describe(task, label, data);
        var keyframes = keyframesOf(id, data);
        for (var raw : keyframes) {
            var keyframe = keyframe(task, label, raw);
            if (keyframeAt(label, (Integer) keyframe.get("frame")) != null) {
                throw invalid(id, "keyframes", (Integer) keyframe.get("frame"), "The frame appears twice");
            }
            put(label, keyframe);
        }
        requireVisible(label);
        return stored;
    }

    private void createMask(VamTask task, Label label, LabelOp op, Map<String, Object> data, String sessionRef, long userId) {
        var id = label.externalId;
        only(id, data, List.of("camera", "width", "height", "upload_id", "attributes", "group", "z"));
        var frame = frameInTask(task, id, op.getFrame());
        var size = imageSize(task, id, frame, data.get("camera"));
        var uploads = jdbc.queryForList("SELECT * FROM vam_upload WHERE id = :i AND task_id = :t AND owner = :u AND session_ref = :s AND used_at IS NULL " +
                        // An older file may be on its way out of the storage.
                        "AND created_at >= UTC_TIMESTAMP(6) - INTERVAL :h HOUR FOR UPDATE",
                Map.of("i", String.valueOf(data.get("upload_id")), "t", task.getId(), "u", userId, "s", sessionRef, "h", keepHours));
        if (uploads.isEmpty()) {
            throw invalid(id, "upload_id", frame, "The uploaded file was not found or is already used");
        }
        var upload = uploads.get(0);
        if (!upload.get("width").equals(data.get("width")) || !upload.get("height").equals(data.get("height"))
                || !upload.get("width").equals(size[0]) || !upload.get("height").equals(size[1])) {
            throw invalid(id, "width", frame, "The mask must have the size of the image, " + size[0] + " x " + size[1]);
        }
        jdbc.update("UPDATE vam_upload SET used_at = UTC_TIMESTAMP(6) WHERE id = :i", Map.of("i", upload.get("id")));
        label.assetKey = (String) upload.get("object_key");
        label.frames.add(frame);
        label.data = result("frame", frame, "camera", data.get("camera"), "width", size[0], "height", size[1], "sha256", upload.get("digest"));
        describe(task, label, data);
    }

    private void change(VamTask task, Label label, LabelOp op) {
        var id = label.externalId;
        if ("delete".equals(op.getOp()) && !isTrack(label.kind)) {
            if (op.getScope() == null || !List.of("object", "frame").contains(op.getScope())) {
                throw invalid(id, "scope", null, "scope is required");
            }
            label.deleted = true;
            label.frames.add((Integer) label.data.get("frame"));
            return;
        }
        if (!isTrack(label.kind) && "update".equals(op.getOp()) && op.getData() != null) {
            only(id, op.getData(), List.of("attributes", "group", "z"));
            describe(task, label, op.getData());
            label.frames.add((Integer) label.data.get("frame"));
            return;
        }
        if (!isTrack(label.kind)) {
            throw invalid(id, "op", null, "The drawing of a mask is changed by deleting it and creating a new one");
        }
        switch (op.getOp()) {
            case "update":
            case "restore_frame":
                if (op.getTrack() != null && !op.getTrack().equals(label.track)) {
                    follow(label, op.getTrack());
                }
                if (op.getClassKey() != null) {
                    changeClass(task, label, op.getClassKey());
                }
                if (op.getData() == null && (op.getClassKey() != null || op.getTrack() != null) && "update".equals(op.getOp())) {
                    return;
                }
                var data = op.getData() == null ? Map.<String, Object>of() : op.getData();
                only(id, data, List.of("keyframes", "attributes", "group"));
                describe(task, label, data);
                if (!data.isEmpty() && !data.containsKey("keyframes") && "update".equals(op.getOp())) {
                    return;
                }
                var keyframes = keyframesOf(id, data);
                if (keyframes.size() != 1) {
                    throw invalid(id, "keyframes", null, "Send exactly one key frame");
                }
                var keyframe = keyframe(task, label, asShown(label, keyframes.get(0)));
                var excluded = excluded(label);
                var frame = (Integer) keyframe.get("frame");
                if ("restore_frame".equals(op.getOp()) != excluded.contains(frame)) {
                    throw invalid(id, "frame", frame, excluded.contains(frame) ? "The frame was deleted, restore it first" : "The frame was not deleted");
                }
                excluded.remove(frame);
                put(label, keyframe);
                requireVisible(label);
                return;
            case "delete":
                if ("track".equals(op.getScope()) && op.getFrame() == null) {
                    label.deleted = true;
                } else if ("frame".equals(op.getScope())) {
                    deleteFrame(task, label, op.getFrame());
                } else {
                    throw invalid(id, "scope", null, "scope must be frame with a frame number, or track without one");
                }
                return;
            case "remove_keyframe":
                removeKeyframe(task, label, op.getFrame());
                return;
            default:
                throw invalid(id, "op", null, "This operation is not supported yet");
        }
    }

    /**
     * Attributes that stay the same on every frame, the group, and for a mask the drawing order. What is left out stays as it is.
     */
    private void describe(VamTask task, Label label, Map<String, Object> data) {
        if (data.containsKey("attributes")) {
            put(label.data, "attributes", attributes(task, label, null, data.get("attributes"), false));
        }
        if (data.containsKey("group")) {
            var group = data.get("group");
            if (group != null && !(group instanceof Integer && (Integer) group >= 1)) {
                throw invalid(label.externalId, "group", null, "The group must be a whole number from 1, or null");
            }
            put(label.data, "group", group);
        }
        if ("mask2d".equals(label.kind) && data.containsKey("z")) {
            put(label.data, "z", z(label.externalId, null, data.get("z")));
        }
    }

    private static void put(Map<String, Object> data, String key, Object value) {
        if (value == null || Map.of().equals(value) || "z".equals(key) && Integer.valueOf(0).equals(value)) {
            data.remove(key);
        } else {
            data.put(key, value);
        }
    }

    private static Integer z(String id, Integer frame, Object value) {
        if (!(value instanceof Integer) || Math.abs((Integer) value) > MAX_Z) {
            throw invalid(id, "z", frame, "The drawing order must be a whole number from -" + MAX_Z + " to " + MAX_Z);
        }
        return (Integer) value;
    }

    private Map<String, Object> attributes(VamTask task, Label label, Integer frame, Object value, boolean mutable) {
        if (value == null) {
            return Map.of();
        }
        if (!(value instanceof Map)) {
            throw invalid(label.externalId, "attributes", frame, "Expected the values by attribute key");
        }
        var checked = new LinkedHashMap<String, Object>();
        ((Map<?, ?>) value).forEach((key, item) -> {
            var definition = definitions(task, label).stream().filter(entry -> entry.get("key").equals(key)).findFirst()
                    .orElseThrow(() -> invalid(label.externalId, "attributes." + key, frame, "The class has no such attribute"));
            // A mask or the points of an object lie on one frame, and a map does not move, so there both sorts belong to the label.
            if (isTrack(label.kind) && !definition.get("mutable").equals(mutable)) {
                throw invalid(label.externalId, "attributes." + key, frame, mutable ? "This attribute belongs to the whole label" : "This attribute belongs to a key frame");
            }
            var problem = VamAttributeUseCase.problem(definition, item);
            if (problem != null) {
                throw invalid(label.externalId, "attributes." + key, frame, problem);
            }
            checked.put((String) key, item);
        });
        return checked;
    }

    private List<Map<String, Object>> definitions(VamTask task, Label label) {
        if (label.attributes == null) {
            label.attributes = attributes.of(task.getProjectId(), label.classKey);
        }
        return label.attributes;
    }

    /**
     * Values that the new class does not know are dropped, the others stay.
     */
    private void changeClass(VamTask task, Label label, String key) {
        var classKey = classKey(task, label, key);
        if (classKey.equals(label.classKey)) {
            return;
        }
        label.classKey = classKey;
        label.attributes = null;
        refit(task, label, label.data, false);
        if (isTrack(label.kind)) {
            keyframes(label).forEach(keyframe -> refit(task, label, keyframe, true));
        }
    }

    private void refit(VamTask task, Label label, Map<String, Object> data, boolean mutable) {
        if (data.get("attributes") != null) {
            put(data, "attributes", VamAttributeUseCase.fitting(definitions(task, label), (Map<?, ?>) data.get("attributes"), mutable));
        }
    }

    /**
     * A key frame that says nothing about attributes or drawing order keeps what is in force at its frame.
     */
    private static Map<String, Object> asShown(Label label, Map<String, Object> raw) {
        var full = new LinkedHashMap<>(raw);
        if (raw.get("frame") instanceof Integer) {
            keyframes(label).stream().filter(item -> (Integer) item.get("frame") <= (Integer) raw.get("frame")).reduce((first, last) -> last)
                    .ifPresent(before -> CARRIED.stream().filter(before::containsKey).forEach(key -> full.putIfAbsent(key, before.get(key))));
        }
        return full;
    }

    /**
     * Turns a shape of one frame into an object that may go on in other frames
     */
    private static void follow(Label label, String track) {
        if (label.track != null) {
            throw invalid(label.externalId, "track", null, "The object id cannot be changed");
        }
        if (!track.matches("\\S(.{0,62}\\S)?")) {
            throw invalid(label.externalId, "track", null, "The object id must have 1 to 64 characters");
        }
        label.track = track;
        label.tracked = true;
    }

    /**
     * Without an object id there is nothing to follow, so the label is one shape on one frame.
     */
    private static void requireOneFrame(Label label) {
        if (label.track != null || label.deleted || !isTrack(label.kind)) {
            return;
        }
        if (keyframes(label).size() != 1 || !excluded(label).isEmpty()) {
            throw invalid(label.externalId, "track", null, "A label without an object id has exactly one key frame and no deleted frames");
        }
    }

    private void deleteFrame(VamTask task, Label label, Integer value) {
        var id = label.externalId;
        var frame = frameInTask(task, id, value);
        var timeline = timeline(task);
        var before = shown(task, label, timeline);
        var removed = keyframeAt(label, frame);
        if (removed == null && !before.get(frame).visible()) {
            throw invalid(id, "frame", frame, "There is nothing to delete at this frame");
        }
        if (timeline != null && removed != null && before.get(frame).visible()) {
            // The boxes next to the deleted one were computed from it, so they become key frames first.
            preserve(label, before, frame, -1);
            preserve(label, before, frame, 1);
        }
        keyframes(label).removeIf(item -> frame.equals(item.get("frame")));
        if (keyframes(label).stream().noneMatch(item -> Boolean.FALSE.equals(item.get("outside")))) {
            throw invalid(id, "frame", frame, "This is the last shape of the track, delete the whole track instead");
        }
        excluded(label).add(frame);
        excluded(label).sort(null);
        label.frames.add(frame);
        if (timeline != null && before.get(frame).visible()) {
            shown(task, label, timeline).forEach((other, now) -> {
                if (!other.equals(frame) && !VamInterpolation.same(before.get(other), now)) {
                    throw invalid(id, "frame", other, "Deleting frame " + frame + " would change this frame");
                }
            });
        }
    }

    private static Map<Integer, VamInterpolation.Shown> shown(VamTask task, Label label, VamInterpolation.Timeline timeline) {
        var shown = new LinkedHashMap<Integer, VamInterpolation.Shown>();
        for (int frame = task.getFirstIdx(); frame <= task.getLastIdx(); frame++) {
            shown.put(frame, VamInterpolation.at(label.kind, label.data, frame, label.track == null ? null : timeline));
        }
        return shown;
    }

    /**
     * Keeps the nearest computed box on one side of a frame, up to the next key frame.
     */
    private static void preserve(Label label, Map<Integer, VamInterpolation.Shown> before, int from, int direction) {
        for (int frame = from + direction; before.containsKey(frame) && keyframeAt(label, frame) == null; frame += direction) {
            if (before.get(frame).visible()) {
                put(label, new LinkedHashMap<>(before.get(frame).keyframe));
                label.preserved.add(frame);
                return;
            }
        }
    }

    /**
     * Only after a visible key frame, so that the frame can be computed again. Nothing is marked as deleted.
     */
    private void removeKeyframe(VamTask task, Label label, Integer value) {
        var id = label.externalId;
        var frame = frameInTask(task, id, value);
        var keyframes = keyframes(label);
        var at = keyframes.indexOf(keyframeAt(label, frame));
        if (at < 1 || keyframes.subList(at - 1, at + 1).stream().anyMatch(item -> Boolean.TRUE.equals(item.get("outside")))) {
            throw invalid(id, "frame", frame, "Only a key frame after another visible key frame can be removed");
        }
        keyframes.remove(at);
        label.frames.add(frame);
    }

    /**
     * One object has one shape of a kind per frame and camera, so a second track for the same object is refused.
     * It looks at the labels as they are after the whole request, because a mask is replaced by a delete and a create.
     */
    private void requireSingleShapes(long taskId, Map<String, Label> changed) {
        if (changed.values().stream().noneMatch(label -> label.id == null && label.track != null || label.tracked)) {
            return;
        }
        var after = new LinkedHashMap<String, Label>();
        load(taskId, null).forEach(label -> after.put(label.externalId, label));
        after.putAll(changed);
        var shapes = new HashSet<List<Object>>();
        for (var label : after.values()) {
            if (label.track == null || label.deleted) {
                continue;
            }
            if (!shapes.add(Arrays.asList(label.track, label.kind, label.data.get("camera"), isTrack(label.kind) ? null : label.data.get("frame")))) {
                throw invalid(label.externalId, "track", null, "The object already has a label here, change that one");
            }
        }
    }

    /**
     * Where a label is at a frame, for an issue that points at it
     */
    Map<String, Object> place(VamTask task, String externalId, int frame) {
        var label = load(task.getId(), externalId).stream().filter(item -> !item.deleted).findFirst()
                .orElseThrow(() -> invalid(externalId, "label_id", frame, "The label does not exist"));
        var place = result("label_id", externalId, "label_rev", label.rev);
        if (label.data.get("camera") != null) {
            place.put("camera", label.data.get("camera"));
        }
        var keyframe = isTrack(label.kind) ? VamInterpolation.at(label.kind, label.data, frame, label.track == null ? null : timeline(task)).keyframe : null;
        var middle = keyframe == null ? null : VamGeometry.middle(keyframe);
        if (middle != null) {
            place.put("position", result("x", middle[0], "y", middle[1]));
        } else if (keyframe != null && keyframe.get("center") != null) {
            var center = (List<?>) keyframe.get("center");
            place.put("position", result("x", center.get(0), "y", center.get(1), "z", center.get(2)));
        }
        return place;
    }

    /**
     * Writes one record of labels.jsonl into a new task. The rules are those of a label drawn here, except that
     * the record may already have deleted frames, and a key frame with both flags becomes outside with a warning.
     *
     * @param shapes      objects seen so far, to refuse a second shape of one object at one place
     * @param storeFile   false when the package is only checked
     */
    void importLabel(VamTask task, long eventId, Map<String, Object> record, byte[] mask, boolean storeFile, long userId, Set<String> shapes, List<Map<String, Object>> warnings) {
        var label = header(task, record);
        var id = label.externalId;
        @SuppressWarnings("unchecked") var data = new LinkedHashMap<>((Map<String, Object>) record.get("data"));
        if (isTrack(label.kind)) {
            importTrack(task, label, data, warnings);
            requireOneFrame(label);
        } else {
            importMask(task, label, record.get("frame"), data, mask, storeFile, userId);
        }
        if (label.track != null && !shapes.add(task.getId() + "\n" + label.track + "\n" + label.kind + "\n" + label.data.get("camera") + "\n" + (isTrack(label.kind) ? "" : label.data.get("frame")))) {
            throw invalid(id, "track", null, "The object already has a label here");
        }
        store(task.getId(), eventId, label);
    }

    /**
     * Collects the records of a task whose labels are read by a {@link VamLabelPart}
     */
    Batch importBatch(VamTask task, Map<String, byte[]> files, boolean storeFiles, long userId) {
        return new Batch(task, new LinkedHashMap<>(), null, "import", userId, files, storeFiles);
    }

    void importInto(Batch batch, Map<String, Object> record) {
        var label = header(batch.task, record);
        part(batch.task.getKind()).read(batch, label, record);
        batch.labels.put(label.externalId, label);
    }

    /**
     * Call it after the last record, when all labels that others refer to are known.
     */
    void finishImport(Batch batch, long eventId) {
        var part = part(batch.task.getKind());
        part.finish(batch);
        requireSingleShapes(batch.task.getId(), batch.labels);
        batch.labels.values().forEach(label -> store(batch.task.getId(), eventId, label));
        part.stored(batch);
    }

    /**
     * The fields that all kinds have in labels.jsonl
     */
    private Label header(VamTask task, Map<String, Object> record) {
        var id = String.valueOf(record.get("id"));
        if (!ID.matcher(id).matches()) {
            throw invalid(id, "id", null, "Use 1 to 64 letters, digits, dots, dashes or underscores");
        }
        only(id, record, List.of("task", "id", "rev", "kind", "frame", "class", "track", "source", "data"));
        if (!task.takes(record.get("kind"))) {
            throw invalid(id, "kind", null, "A " + task.getKind() + " task does not take this kind of label");
        }
        if (!(record.get("rev") instanceof Integer) || (Integer) record.get("rev") < 1) {
            throw invalid(id, "rev", null, "The revision must be a whole number from 1");
        }
        if (!(record.get("source") instanceof String) || !((String) record.get("source")).matches("\\S{1,32}")) {
            throw invalid(id, "source", null, "The source must have 1 to 32 characters");
        }
        if (record.get("track") != null && !String.valueOf(record.get("track")).matches("\\S(.{0,62}\\S)?")) {
            throw invalid(id, "track", null, "The object id must have 1 to 64 characters");
        }
        if (!(record.get("data") instanceof Map)) {
            throw invalid(id, "data", null, "The label has no data");
        }
        var label = new Label();
        label.externalId = id;
        label.kind = (String) record.get("kind");
        label.track = (String) record.get("track");
        label.source = (String) record.get("source");
        label.classKey = classKey(task, label, (String) record.get("class"));
        label.rev = (Integer) record.get("rev") - 1;
        return label;
    }

    private void importTrack(VamTask task, Label label, Map<String, Object> data, List<Map<String, Object>> warnings) {
        var id = label.externalId;
        var deleted = data.remove("excluded_frames");
        if (deleted == null) {
            warnings.add(result("task", task.getId(), "id", id, "message", "excluded_frames is missing, treated as no removed frames"));
            deleted = List.of();
        }
        var keyframes = new ArrayList<Map<String, Object>>();
        for (var raw : keyframesOf(id, data)) {
            var keyframe = new LinkedHashMap<>(raw);
            if (Boolean.TRUE.equals(keyframe.get("outside")) && Boolean.TRUE.equals(keyframe.get("occluded"))) {
                keyframe.put("occluded", false);
                warnings.add(result("task", task.getId(), "id", id, "track", label.track, "frame", keyframe.get("frame"), "message", "Both flags are true, outside is kept and occluded is set to false"));
            }
            keyframes.add(keyframe);
        }
        data.put("keyframes", keyframes);
        createTrack(task, label, data);
        if (!(deleted instanceof List)) {
            throw invalid(id, "excluded_frames", null, "excluded_frames must be a list");
        }
        for (var value : (List<?>) deleted) {
            var frame = frameInTask(task, id, value);
            var before = excluded(label);
            if (keyframeAt(label, frame) != null || !before.isEmpty() && before.get(before.size() - 1) >= frame) {
                throw invalid(id, "excluded_frames", frame, "Deleted frames must be sorted, without repeats and without a key frame");
            }
            before.add(frame);
        }
    }

    private void importMask(VamTask task, Label label, Object value, Map<String, Object> data, byte[] mask, boolean storeFile, long userId) {
        var id = label.externalId;
        only(id, data, List.of("camera", "mask", "width", "height", "attributes", "group", "z"));
        var frame = frameInTask(task, id, value);
        var size = imageSize(task, id, frame, data.get("camera"));
        if (mask == null) {
            throw invalid(id, "mask", frame, "The mask file is not in the package");
        }
        int[] actual;
        try {
            actual = checkMask(id, mask);
        } catch (IOException e) {
            throw invalid(id, "mask", frame, "The file is not a readable PNG");
        }
        if (actual[0] != size[0] || actual[1] != size[1] || !Objects.equals(data.get("width"), size[0]) || !Objects.equals(data.get("height"), size[1])) {
            throw invalid(id, "width", frame, "The mask must have the size of the image, " + size[0] + " x " + size[1]);
        }
        var fileId = UUID.randomUUID().toString();
        label.assetKey = "vam/tasks/" + task.getId() + "/" + fileId + ".png";
        var digest = SecureUtil.sha256().digestHex(mask);
        if (storeFile) {
            try {
                minioService.uploadFileWithoutUrl(minioProp.getBucketName(), label.assetKey, new ByteArrayInputStream(mask), "image/png", mask.length);
            } catch (Exception e) {
                throw new IllegalStateException("Cannot store the mask of label " + id, e);
            }
        }
        jdbc.update("INSERT INTO vam_upload (id, task_id, owner, session_ref, object_key, content_type, size, digest, width, height, created_at, used_at) " +
                        "VALUES (:i, :t, :u, 'import', :o, 'image/png', :n, :d, :w, :h, UTC_TIMESTAMP(6), UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("i", fileId).addValue("t", task.getId()).addValue("u", userId).addValue("o", label.assetKey)
                        .addValue("n", mask.length).addValue("d", digest).addValue("w", size[0]).addValue("h", size[1]));
        label.frames.add(frame);
        label.data = result("frame", frame, "camera", data.get("camera"), "width", size[0], "height", size[1], "sha256", digest);
        describe(task, label, data);
    }

    private void store(long taskId, long eventId, Label label) {
        label.rev++;
        if (label.id == null) {
            var key = new GeneratedKeyHolder();
            try {
                jdbc.update("INSERT INTO vam_label_ref (task_id, kind, external_id, track_id, class_key, source, rev) VALUES (:t, :k, :e, :tr, :c, :s, :r)",
                        new MapSqlParameterSource().addValue("t", taskId).addValue("k", label.kind).addValue("e", label.externalId).addValue("tr", label.track)
                                .addValue("c", label.classKey).addValue("s", label.source).addValue("r", label.rev), key);
            } catch (DuplicateKeyException e) {
                throw invalid(label.externalId, "id", null, "The id is already used in this task");
            }
            label.id = key.getKey().longValue();
        } else {
            jdbc.update("UPDATE vam_label_ref SET rev = :r, class_key = :c, track_id = :tr, source = :s, deleted_at = " + (label.deleted ? "UTC_TIMESTAMP(6)" : "NULL") + " WHERE id = :i",
                    new MapSqlParameterSource().addValue("r", label.rev).addValue("c", label.classKey).addValue("tr", label.track).addValue("s", label.source).addValue("i", label.id));
        }
        // The version keeps the class, the object id and the deletion as well, so a rev always tells the whole label.
        var payload = VamOperations.write(result("class", label.classKey, "track", label.track, "deleted", label.deleted, "data", label.data));
        jdbc.update("INSERT INTO vam_label_version (label_id, rev, payload, asset_key, digest, created_at) VALUES (:i, :r, :p, :a, :d, UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("i", label.id).addValue("r", label.rev).addValue("p", payload)
                        .addValue("a", label.assetKey).addValue("d", SecureUtil.sha256(payload)));
        if (isTrack(label.kind)) {
            jdbc.update("INSERT INTO vam_box_track_meta (label_id, excluded_frames, rev) VALUES (:i, :x, :r) ON DUPLICATE KEY UPDATE excluded_frames = :x, rev = :r",
                    Map.of("i", label.id, "x", VamOperations.write(label.data.get("excluded_frames")), "r", label.rev));
        }
        if (label.modelVersion == null && AI_SOURCES.contains(label.source)) {
            label.modelVersion = jdbc.queryForList("SELECT model_version FROM vam_event_label WHERE label_id = :i AND model_version IS NOT NULL ORDER BY id DESC LIMIT 1", Map.of("i", label.id), String.class)
                    .stream().findFirst().orElse(null);
        }
        var frames = label.frames.isEmpty() ? Collections.<Integer>singletonList(null) : new ArrayList<>(label.frames);
        // The time is that of the whole change, so only its first frame carries it and a sum counts it once.
        var activeMs = label.activeMs;
        for (var frame : frames) {
            jdbc.update("INSERT INTO vam_event_label (event_id, label_id, frame, rev, source, active_ms, model_version) VALUES (:e, :i, :f, :r, :s, :a, :m)",
                    new MapSqlParameterSource().addValue("e", eventId).addValue("i", label.id).addValue("f", frame).addValue("r", label.rev).addValue("s", label.source)
                            .addValue("a", activeMs).addValue("m", label.modelVersion));
            activeMs = activeMs == null ? null : 0L;
        }
    }

    private List<Label> load(long taskId, String externalId) {
        var labels = new ArrayList<Label>();
        var rows = jdbc.queryForList("SELECT l.id, l.external_id, l.kind, l.track_id, l.class_key, l.source, l.rev, l.deleted_at, v.payload, v.asset_key FROM vam_label_ref l " +
                        "JOIN vam_label_version v ON v.label_id = l.id AND v.rev = l.rev WHERE l.task_id = :t" + (externalId == null ? " AND l.deleted_at IS NULL" : " AND l.external_id = :e") + " ORDER BY l.id",
                new MapSqlParameterSource().addValue("t", taskId).addValue("e", externalId));
        for (var row : rows) {
            if (externalId != null && !externalId.equals(row.get("external_id"))) {
                continue;
            }
            var label = new Label();
            label.id = (Long) row.get("id");
            label.externalId = (String) row.get("external_id");
            label.kind = (String) row.get("kind");
            label.track = (String) row.get("track_id");
            label.classKey = (String) row.get("class_key");
            label.source = (String) row.get("source");
            label.rev = (Long) row.get("rev");
            label.deleted = row.get("deleted_at") != null;
            @SuppressWarnings("unchecked") var data = (Map<String, Object>) VamOperations.parse(row.get("payload")).get("data");
            label.data = data;
            label.assetKey = (String) row.get("asset_key");
            labels.add(label);
        }
        return labels;
    }

    /**
     * Stores a mask, or the points of a frame, in a new object. It belongs to nobody's label until a PATCH names it, and it does not change the task revision.
     */
    public Map<String, Object> upload(long taskId, String name, String contentType, byte[] bytes, String leaseId, String token, long userId) throws Exception {
        var task = access.requireTask(taskId, userId, false);
        leases.requireWritable(task, leaseId, token, userId, task.getRev());
        var id = UUID.randomUUID().toString();
        if ("points3d".equals(task.getKind())) {
            var frame = checkPoints(task, name, contentType, bytes);
            keep(task, id, ".label.gz", contentType, bytes, null, frame, sessionRef(token), userId);
            return result("upload_id", id, "content_type", contentType);
        }
        if (!"mask2d".equals(task.getKind())) {
            throw invalid(name, "kind", null, "This task takes no uploaded files");
        }
        if (!"image/png".equals(contentType) || bytes.length == 0 || bytes.length > MAX_UPLOAD_BYTES) {
            throw invalid(name, "file", null, "Send a PNG of at most 20 MB");
        }
        var size = checkMask(name, bytes);
        keep(task, id, ".png", contentType, bytes, size, null, sessionRef(token), userId);
        return result("upload_id", id, "width", size[0], "height", size[1], "content_type", contentType);
    }

    private void keep(VamTask task, String id, String ending, String contentType, byte[] bytes, int[] size, Integer frame, String sessionRef, long userId) throws Exception {
        var objectKey = "vam/tasks/" + task.getId() + "/" + id + ending;
        minioService.uploadFileWithoutUrl(minioProp.getBucketName(), objectKey, new ByteArrayInputStream(bytes), contentType, bytes.length);
        jdbc.update("INSERT INTO vam_upload (id, task_id, owner, session_ref, object_key, content_type, size, digest, width, height, frame, created_at) VALUES (:i, :t, :u, :s, :o, :c, :n, :d, :w, :h, :f, UTC_TIMESTAMP(6))",
                new MapSqlParameterSource().addValue("f", frame).addValue("i", id).addValue("t", task.getId()).addValue("u", userId).addValue("s", sessionRef).addValue("o", objectKey)
                        .addValue("c", contentType).addValue("n", bytes.length).addValue("d", SecureUtil.sha256().digestHex(bytes))
                        .addValue("w", size == null ? null : size[0]).addValue("h", size == null ? null : size[1]));
    }

    /**
     * The name is the frame, like 42.label.gz. The number of points is compared with the point cloud when a label takes the file.
     */
    private static int checkPoints(VamTask task, String name, String contentType, byte[] bytes) {
        var match = POINT_FILE.matcher(name);
        if (!match.matches()) {
            throw invalid(name, "file", null, "Name the file after its frame, like 42.label.gz");
        }
        var frame = frameInTask(task, name, Integer.valueOf(match.group(1)));
        if (!"application/gzip".equals(contentType) || bytes.length == 0 || bytes.length > MAX_UPLOAD_BYTES) {
            throw invalid(name, "file", frame, "Send a gzip file of at most 20 MB");
        }
        long length = 0;
        try (InputStream in = new GZIPInputStream(new ByteArrayInputStream(bytes))) {
            // Only counted, not kept. It stops at the limit, because a small file can unpack to far more.
            var buffer = new byte[8192];
            for (int n; length <= MAX_POINT_BYTES && (n = in.read(buffer)) > 0; ) {
                length += n;
            }
        } catch (IOException e) {
            throw invalid(name, "file", frame, "The file is not a readable gzip");
        }
        if (length == 0 || length > MAX_POINT_BYTES || length % 4 != 0) {
            throw invalid(name, "file", frame, "The unpacked file needs four bytes for each point of the frame");
        }
        return frame;
    }

    private static int[] checkMask(String name, byte[] bytes) throws IOException {
        try (var input = ImageIO.createImageInputStream(new ByteArrayInputStream(bytes))) {
            var readers = ImageIO.getImageReadersByFormatName("png");
            var reader = readers.next();
            try {
                reader.setInput(input);
                int width = reader.getWidth(0);
                int height = reader.getHeight(0);
                if ((long) width * height > MAX_MASK_PIXELS) {
                    throw invalid(name, "file", null, "The mask is too large");
                }
                var image = reader.read(0);
                if (image.getRaster().getNumBands() != 1) {
                    throw invalid(name, "file", null, "The mask must have a single channel");
                }
                var row = new int[width];
                for (int y = 0; y < height; y++) {
                    for (int pixel : image.getRaster().getPixels(0, y, width, 1, row)) {
                        if (pixel != 0) {
                            return new int[]{width, height};
                        }
                    }
                }
                throw invalid(name, "file", null, "The mask is empty");
            } finally {
                reader.dispose();
            }
        } catch (IOException | IllegalArgumentException | IndexOutOfBoundsException e) {
            throw invalid(name, "file", null, "The file is not a readable PNG");
        }
    }

    /**
     * The mask of a label at a revision, for anyone who may read the task.
     */
    public Map<String, Object> mask(long taskId, String labelId, Long rev, long userId) {
        access.requireTask(taskId, userId, false);
        var rows = jdbc.queryForList("SELECT v.asset_key FROM vam_label_ref l JOIN vam_label_version v ON v.label_id = l.id AND v.rev = COALESCE(:r, l.rev) WHERE l.task_id = :t AND l.external_id = :e AND l.kind = 'mask2d'",
                new MapSqlParameterSource().addValue("r", rev).addValue("t", taskId).addValue("e", labelId), String.class);
        if (rows.isEmpty() || rows.get(0) == null) {
            throw VamErrors.forbidden();
        }
        var size = jdbc.queryForObject("SELECT size FROM vam_upload WHERE object_key = :o", Map.of("o", rows.get(0)), Long.class);
        return Map.of("bucket_name", minioProp.getBucketName(), "path", rows.get(0), "type", "image/png", "size", size);
    }

    /**
     * The point file of a frame, for anyone who may read the task. Without a label it is the file the frame has now, the last one
     * that was taken, as VamSnapshotUseCase freezes it. With a label it is the file that label had at a revision.
     *
     * @return null while nothing was saved on the frame
     */
    public Map<String, Object> points(long taskId, int frame, String labelId, Long rev, long userId) {
        var task = access.requireTask(taskId, userId, false);
        if (!"points3d".equals(task.getKind()) || frame < task.getFirstIdx() || frame > task.getLastIdx()) {
            throw VamErrors.forbidden();
        }
        if (labelId == null && rev != null) {
            throw VamErrors.param("A revision needs the label it belongs to");
        }
        var params = new MapSqlParameterSource().addValue("t", taskId).addValue("f", frame).addValue("e", labelId).addValue("r", rev);
        var rows = labelId == null
                ? jdbc.queryForList("SELECT object_key, content_type, size FROM vam_upload WHERE task_id = :t AND frame = :f AND used_at IS NOT NULL ORDER BY used_at DESC LIMIT 1", params)
                : jdbc.queryForList("SELECT u.object_key, u.content_type, u.size FROM vam_label_ref l JOIN vam_label_version v ON v.label_id = l.id AND v.rev = COALESCE(:r, l.rev) " +
                        "JOIN vam_upload u ON u.object_key = v.asset_key AND u.frame = :f WHERE l.task_id = :t AND l.external_id = :e AND l.kind = 'points3d'", params);
        if (rows.isEmpty()) {
            if (labelId == null) {
                return null;
            }
            throw VamErrors.forbidden();
        }
        var file = rows.get(0);
        return Map.of("bucket_name", minioProp.getBucketName(), "path", file.get("object_key"), "type", file.get("content_type"), "size", file.get("size"));
    }

    private static String sessionRef(String token) {
        return SecureUtil.sha256(token);
    }

    private String classKey(VamTask task, Label label, String key) {
        var id = label.externalId;
        // A tag belongs to the project itself, not to a class of the dataset.
        if (VamTagUseCase.KIND.equals(label.kind) && tags.has(task.getProjectId(), key)) {
            return key;
        }
        var kinds = jdbc.queryForList("SELECT kinds FROM vam_class WHERE class_version = :v AND class_key = :k", new MapSqlParameterSource("v", task.getClassVersion()).addValue("k", key), String.class);
        if (kinds.isEmpty() || !List.of(kinds.get(0).split(",")).contains(label.kind)) {
            throw invalid(id, "class", null, "The class is not registered for this kind");
        }
        // The dataset has no class for parts of a map.
        if (VamTask.MAP_KINDS.contains(label.kind)) {
            return key;
        }
        var mapped = jdbc.queryForObject("SELECT COUNT(*) FROM vam_class_mapping m JOIN vam_frame_asset a ON a.binding_id = m.binding_id WHERE a.sequence_id = :s AND m.class_key = :k",
                Map.of("s", task.getSequenceId(), "k", key), Long.class);
        if (mapped == 0) {
            throw invalid(id, "class", null, "The class is not mapped to a class of the dataset");
        }
        return key;
    }

    private Map<String, Object> keyframe(VamTask task, Label label, Map<String, Object> raw) {
        var frame = frameInTask(task, label.externalId, raw.get("frame"));
        var size = VamTask.IMAGE_SHAPES.contains(label.kind) ? imageSize(task, label.externalId, frame, label.data.get("camera")) : null;
        var shape = new LinkedHashMap<>(raw);
        CARRIED.forEach(shape::remove);
        var keyframe = VamGeometry.keyframe(label.kind, label.externalId, shape, size);
        if (raw.containsKey("attributes")) {
            put(keyframe, "attributes", attributes(task, label, frame, raw.get("attributes"), true));
        }
        if (raw.containsKey("z")) {
            if (!VamTask.IMAGE_SHAPES.contains(label.kind) || "tag2d".equals(label.kind)) {
                throw invalid(label.externalId, "z", frame, "Only shapes on an image have a drawing order");
            }
            put(keyframe, "z", z(label.externalId, frame, raw.get("z")));
        }
        return keyframe;
    }

    private static Integer frameInTask(VamTask task, String id, Object value) {
        var frame = VamGeometry.frame(id, value);
        if (frame < task.getFirstIdx() || frame > task.getLastIdx()) {
            throw invalid(id, "frame", frame, "The frame is outside the task");
        }
        return frame;
    }

    private int[] imageSize(VamTask task, String id, int frame, Object camera) {
        var rows = jdbc.queryForList("SELECT f.bucket_name, f.path, f.extra_info FROM vam_frame_asset a JOIN `file` f ON f.id = a.file_id WHERE a.sequence_id = :s AND a.idx = :i AND a.sensor_key = :c AND a.asset_key = 'image'",
                Map.of("s", task.getSequenceId(), "i", frame, "c", String.valueOf(camera)));
        if (rows.isEmpty()) {
            throw invalid(id, "camera", frame, "There is no image of this camera at the frame");
        }
        if (rows.get(0).get("extra_info") != null) {
            var info = VamOperations.parse(rows.get(0).get("extra_info"));
            if (info.get("width") instanceof Integer && info.get("height") instanceof Integer) {
                return new int[]{(Integer) info.get("width"), (Integer) info.get("height")};
            }
        }
        try (var stream = minioService.getObject((String) rows.get(0).get("bucket_name"), (String) rows.get(0).get("path"))) {
            var image = ImageIO.read(stream);
            return new int[]{image.getWidth(), image.getHeight()};
        } catch (Exception e) {
            throw new IllegalStateException("Cannot read the size of the image", e);
        }
    }

    /**
     * @return null when boxes are not computed in this task
     */
    private VamInterpolation.Timeline timeline(VamTask task) {
        return "interpolate".equals(task.getBoxMode()) ? readTimeline(task) : null;
    }

    private VamInterpolation.Timeline readTimeline(VamTask task) {
        var timeline = new VamInterpolation.Timeline();
        jdbc.queryForList("SELECT idx, timestamp_us, pose FROM vam_frame WHERE sequence_id = :s AND idx BETWEEN :f AND :l",
                Map.of("s", task.getSequenceId(), "f", task.getFirstIdx(), "l", task.getLastIdx())).forEach(row -> {
            timeline.times.put((Integer) row.get("idx"), (Long) row.get("timestamp_us"));
            timeline.poses.put((Integer) row.get("idx"), row.get("pose") == null ? null : VamOperations.parse(row.get("pose")));
        });
        return timeline;
    }

    private static Map<String, Object> keyframeAt(Label label, Integer frame) {
        return keyframes(label).stream().filter(item -> frame.equals(item.get("frame"))).findFirst().orElse(null);
    }

    private static void put(Label label, Map<String, Object> keyframe) {
        var keyframes = keyframes(label);
        keyframes.removeIf(item -> item.get("frame").equals(keyframe.get("frame")));
        keyframes.add(keyframe);
        keyframes.sort(Comparator.comparing(item -> (Integer) item.get("frame")));
        label.frames.add((Integer) keyframe.get("frame"));
    }

    private static void requireVisible(Label label) {
        if (keyframes(label).stream().allMatch(item -> Boolean.TRUE.equals(item.get("outside")))) {
            throw invalid(label.externalId, "keyframes", null, "The track needs at least one visible shape");
        }
    }

    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> keyframes(Label label) {
        return (List<Map<String, Object>>) label.data.get("keyframes");
    }

    @SuppressWarnings("unchecked")
    private static List<Integer> excluded(Label label) {
        return (List<Integer>) label.data.get("excluded_frames");
    }

    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> keyframesOf(String id, Map<String, Object> data) {
        var value = data.get("keyframes");
        if (!(value instanceof List) || ((List<?>) value).isEmpty() || !((List<?>) value).stream().allMatch(item -> item instanceof Map)) {
            throw invalid(id, "keyframes", null, "At least one key frame is required");
        }
        return (List<Map<String, Object>>) value;
    }

    private static void only(String id, Map<String, Object> data, List<String> known) {
        data.keySet().stream().filter(key -> !known.contains(key)).findFirst().ifPresent(key -> {
            throw invalid(id, key, null, "Unknown field");
        });
    }

    private static boolean isTrack(String kind) {
        return "box3d".equals(kind) || VamTask.IMAGE_SHAPES.contains(kind);
    }
}
