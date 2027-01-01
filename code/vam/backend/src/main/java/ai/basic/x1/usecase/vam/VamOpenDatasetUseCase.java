package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.Asset;
import ai.basic.x1.adapter.dto.vam.VamRequests.CreateSequence;
import ai.basic.x1.adapter.dto.vam.VamRequests.Frame;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

import static ai.basic.x1.usecase.vam.VamProjectUseCase.result;

/**
 * Opens data of the Datasets page in the editor of VAM. The person gets a task without choosing a project or reviewers.
 * A manager chooses the reviewers later, see {@link VamReviewUseCase#submit}.
 */
@Service
public class VamOpenDatasetUseCase {

    private static final Map<String, List<String>> KINDS = Map.of(
            "IMAGE", List.of("box2d", "mask2d"),
            "LIDAR_FUSION", List.of("box3d"),
            "LIDAR_BASIC", List.of("box3d"));
    private static final Pattern IMAGE = Pattern.compile("(?i)^(camera_?)?image.*");
    private static final Pattern CLOUD = Pattern.compile("(?i).*point_?cloud.*");
    private static final Pattern CALIBRATION = Pattern.compile("(?i)^camera_?config.*");
    private static final Pattern DIGITS = Pattern.compile("\\d+");
    private static final Pattern LAST_NUMBER = Pattern.compile("(\\d+)$");

    @Autowired
    private NamedParameterJdbcTemplate jdbc;
    @Autowired
    private VamAccess access;
    @Autowired
    private VamProjectUseCase projects;
    @Autowired
    private VamSequenceUseCase sequences;
    @Autowired
    private VamTaskUseCase tasks;

    /**
     * Everyone who can sign in sees the whole Datasets page, so everyone may open a dataset of it.
     *
     * @param dataId the data or the series that was clicked, null for the whole dataset
     */
    @Transactional(rollbackFor = Throwable.class)
    public Map<String, Object> open(long datasetId, String wanted, Long dataId, long userId) {
        // One person at a time, so that two clicks make one project and one task.
        var rows = jdbc.queryForList("SELECT name, type, created_by FROM dataset WHERE id = :d AND is_deleted = 0 FOR UPDATE", Map.of("d", datasetId));
        if (rows.isEmpty()) {
            throw VamErrors.forbidden();
        }
        var type = String.valueOf(rows.get(0).get("type"));
        var kinds = KINDS.getOrDefault(type, List.of());
        var kind = wanted == null && kinds.size() == 1 ? kinds.get(0) : wanted;
        if (kind == null || !kinds.contains(kind)) {
            throw VamErrors.param(kinds.isEmpty() ? "VAM cannot label this type of data" : "kind must be one of " + String.join(", ", kinds));
        }
        var project = projectOf(datasetId, rows.get(0), kind, userId);
        var parent = parentOf(datasetId, dataId);
        var sequence = sequenceOf(project, datasetId, type, parent, dataId, userId);
        var frames = jdbc.queryForMap("SELECT MIN(idx) AS first, MAX(idx) AS last FROM vam_frame WHERE sequence_id = :s", Map.of("s", sequence));
        int first = ((Number) frames.get("first")).intValue();
        var clicked = dataId == null ? List.<Integer>of() : jdbc.queryForList("SELECT idx FROM vam_frame_asset WHERE sequence_id = :s AND data_id = :d LIMIT 1", Map.of("s", sequence, "d", dataId), Integer.class);
        var frame = clicked.isEmpty() ? null : clicked.get(0);
        var task = jdbc.queryForList("SELECT t.id FROM vam_task t JOIN vam_assignment a ON a.task_id = t.id AND a.is_current = 1 " +
                        "WHERE t.sequence_id = :s AND t.kind = :k AND t.state <> 'cancelled' AND a.user_id = :u AND a.role = 'annotator' " +
                        "AND (:f IS NULL OR :f BETWEEN t.first_idx AND t.last_idx) ORDER BY t.state = 'accepted', t.id DESC LIMIT 1",
                new MapSqlParameterSource().addValue("s", sequence).addValue("k", kind).addValue("u", userId).addValue("f", frame), Long.class).stream().findFirst()
                .orElseGet(() -> tasks.start(sequence, kind, first, ((Number) frames.get("last")).intValue(), userId));
        return result("task_id", task, "kind", kind, "project_id", project, "frame", frame == null ? first : frame);
    }

    private long projectOf(long datasetId, Map<String, Object> dataset, String kind, long userId) {
        var bound = jdbc.queryForList("SELECT project_id, source_version FROM vam_dataset_binding WHERE dataset_id = :d", Map.of("d", datasetId));
        if (!bound.isEmpty() && !VamOpenDatasets.VERSION.equals(bound.get(0).get("source_version"))) {
            throw VamErrors.bound();
        }
        long id;
        if (bound.isEmpty()) {
            var version = jdbc.queryForObject("SELECT class_version FROM vam_class ORDER BY class_version DESC LIMIT 1", Map.of(), String.class);
            var key = new GeneratedKeyHolder();
            jdbc.update("INSERT INTO vam_project (name, class_version, created_by, created_at) VALUES (:n, :v, :u, UTC_TIMESTAMP(6))",
                    new MapSqlParameterSource().addValue("n", dataset.get("name")).addValue("v", version).addValue("u", userId), key);
            id = key.getKey().longValue();
            join(id, ((Number) dataset.get("created_by")).longValue(), VamAccess.MANAGER);
            access.leads().forEach(lead -> join(id, lead, VamAccess.MANAGER));
            projects.bind(id, datasetId, VamOpenDatasets.VERSION, classesOf(datasetId, version, kind, userId));
        } else {
            id = (Long) bound.get(0).get("project_id");
        }
        // A manager of this project may have added data that is not on the Datasets page. Then only the managers it has may see everything.
        if (jdbc.queryForObject("SELECT COUNT(*) FROM vam_member WHERE user_id = :u AND role = 'manager' AND active = 1 " +
                "AND NOT EXISTS (SELECT 1 FROM vam_dataset_binding WHERE project_id = :p AND source_version <> :v)", Map.of("u", userId, "p", id, "v", VamOpenDatasets.VERSION), Long.class) > 0) {
            join(id, userId, VamAccess.MANAGER);
        }
        join(id, userId, "annotator");
        if (!access.roles(id, userId).contains("annotator")) {
            throw VamErrors.forbidden();
        }
        return id;
    }

    /**
     * Leaves a role alone that a manager has taken away.
     */
    private void join(long projectId, long userId, String role) {
        jdbc.update("INSERT INTO vam_member (project_id, user_id, role) VALUES (:p, :u, :r) ON DUPLICATE KEY UPDATE active = active", Map.of("p", projectId, "u", userId, "r", role));
    }

    /**
     * Gives every class of the catalogue a class of the dataset, and makes the ones it does not have.
     */
    private Map<Long, String> classesOf(long datasetId, String version, String kind, long userId) {
        var own = jdbc.queryForList("SELECT id, name, tool_type FROM dataset_class WHERE dataset_id = :d ORDER BY id", Map.of("d", datasetId));
        var classes = new LinkedHashMap<Long, String>();
        for (var row : jdbc.queryForList("SELECT class_key, name, kinds FROM vam_class WHERE class_version = :v ORDER BY position", Map.of("v", version))) {
            var takes = Set.of(((String) row.get("kinds")).split(","));
            var tools = VamProjectUseCase.TOOL_KINDS.entrySet().stream().filter(tool -> tool.getValue().stream().anyMatch(takes::contains))
                    .sorted(Comparator.comparing((Map.Entry<String, Set<String>> tool) -> !tool.getValue().contains(kind)).thenComparing(Map.Entry::getKey))
                    .map(Map.Entry::getKey).collect(Collectors.toList());
            if (tools.isEmpty()) {
                // Parts of a map need no class of the dataset
                continue;
            }
            var found = tools.stream().flatMap(tool -> own.stream().filter(c -> tool.equals(c.get("tool_type")) && !classes.containsKey(c.get("id"))
                    && Arrays.asList(row.get("class_key"), row.get("name")).stream().anyMatch(name -> String.valueOf(name).equalsIgnoreCase(String.valueOf(c.get("name")).trim()))))
                    .map(c -> (Long) c.get("id")).findFirst();
            if (found.isPresent()) {
                classes.put(found.get(), (String) row.get("class_key"));
                continue;
            }
            var key = new GeneratedKeyHolder();
            jdbc.update("INSERT INTO dataset_class (dataset_id, name, color, tool_type, tool_type_options, attributes, created_at, created_by) VALUES (:d, :n, '#7dfaf2', :t, '{}', '[]', NOW(), :u)",
                    new MapSqlParameterSource().addValue("d", datasetId).addValue("n", row.get("name")).addValue("t", tools.get(0)).addValue("u", userId), key);
            classes.put(key.getKey().longValue(), (String) row.get("class_key"));
        }
        return classes;
    }

    /**
     * The series of the clicked data, 0 for loose data. Without a click it is the loose data, or else the first series.
     */
    private long parentOf(long datasetId, Long dataId) {
        if (dataId == null) {
            return jdbc.queryForList("SELECT parent_id FROM `data` WHERE dataset_id = :d AND is_deleted = 0 AND type = 'SINGLE_DATA' ORDER BY parent_id LIMIT 1", Map.of("d", datasetId), Long.class)
                    .stream().findFirst().orElseThrow(() -> empty(datasetId));
        }
        var rows = jdbc.queryForList("SELECT type, parent_id FROM `data` WHERE id = :i AND dataset_id = :d AND is_deleted = 0", Map.of("i", dataId, "d", datasetId));
        if (rows.isEmpty() || !Set.of("SINGLE_DATA", "SCENE").contains(String.valueOf(rows.get(0).get("type")))) {
            throw VamErrors.param("data_id is not in this dataset");
        }
        return "SCENE".equals(String.valueOf(rows.get(0).get("type"))) ? dataId : (Long) rows.get(0).get("parent_id");
    }

    /**
     * The segment of the clicked data. Data uploaded after the segment was made gets a segment of its own, so frames that have labels keep their numbers.
     */
    private long sequenceOf(long projectId, long datasetId, String type, long parent, Long dataId, long userId) {
        var where = Map.of("p", projectId, "d", datasetId, "parent", parent);
        var data = jdbc.queryForList("SELECT d.id, d.name, d.content, (SELECT MIN(a.sequence_id) FROM vam_frame_asset a JOIN vam_sequence s ON s.id = a.sequence_id " +
                "WHERE a.data_id = d.id AND s.project_id = :p) AS sequence_id FROM `data` d WHERE d.dataset_id = :d AND d.parent_id = :parent AND d.is_deleted = 0 AND d.type = 'SINGLE_DATA'", where);
        var clicked = data.stream().filter(row -> row.get("id").equals(dataId)).findFirst();
        var placed = clicked.isPresent() ? clicked.get().get("sequence_id") : data.stream().map(row -> row.get("sequence_id")).filter(Objects::nonNull).min(Comparator.comparing(id -> (Long) id)).orElse(null);
        if (placed != null) {
            return (Long) placed;
        }
        data.removeIf(row -> row.get("sequence_id") != null);
        if (data.isEmpty()) {
            throw empty(datasetId);
        }
        var name = "dataset-" + datasetId + (parent == 0 ? "" : "-series-" + parent);
        var earlier = jdbc.queryForObject("SELECT COUNT(*) FROM vam_sequence WHERE project_id = :p AND (source_key = :n OR source_key LIKE CONCAT(:n, '-more-%'))",
                Map.of("p", projectId, "n", name), Long.class);
        var request = new CreateSequence();
        request.setSourceKey(earlier == 0 ? name : name + "-more-" + earlier);
        request.setDatasetVersion(VamOpenDatasets.VERSION);
        request.setFormat("xtreme1");
        request.setFrames(framesOf(datasetId, type, data));
        return ((Number) sequences.register(projectId, request, userId).get("sequence_id")).longValue();
    }

    private static RuntimeException empty(long datasetId) {
        return VamErrors.state("This dataset has no data yet. Upload some first", Map.of("dataset_id", datasetId));
    }

    /**
     * A task needs frames without gaps. Names that are not such numbers keep their order and are counted from 0.
     */
    private static List<Frame> framesOf(long datasetId, String type, List<Map<String, Object>> data) {
        data.sort(Comparator.comparing((Map<String, Object> row) -> (String) row.get("name"), VamOpenDatasetUseCase::natural).thenComparing(row -> (Long) row.get("id")));
        var names = data.stream().map(row -> (String) row.get("name")).collect(Collectors.toList());
        var first = names.get(0).matches("\\d{1,9}") ? Integer.parseInt(names.get(0)) : 0;
        var numbered = true;
        for (int i = 0; i < names.size() && numbered; i++) {
            numbered = names.get(i).matches("\\d{1,9}") && Integer.parseInt(names.get(i)) == first + i;
        }
        var frames = new ArrayList<Frame>();
        for (int i = 0; i < data.size(); i++) {
            var frame = new Frame();
            frame.setIdx(numbered ? first + i : i);
            frame.setTimestampUs(100000L * i);
            frame.setAssets(assetsOf(datasetId, type, data.get(i)));
            frames.add(frame);
        }
        return frames;
    }

    private static List<Asset> assetsOf(long datasetId, String type, Map<String, Object> row) {
        var files = VamSequenceUseCase.filesOf((String) row.get("content"));
        var images = pick(files, IMAGE);
        if ("IMAGE".equals(type)) {
            return List.of(asset(datasetId, row, "FRONT", "image", one(images, row)));
        }
        var assets = new ArrayList<Asset>();
        assets.add(asset(datasetId, row, "TOP", "cloud", one(pick(files, CLOUD), row)));
        var calibration = pick(files, CALIBRATION);
        // Without calibration nothing says where a camera looks. With a camera missing, the others would take its calibration.
        if (!images.isEmpty() && calibration.isEmpty()) {
            throw VamErrors.param("\"" + row.get("name") + "\" has camera images but no camera_config");
        }
        for (int i = 0; i < images.size(); i++) {
            var number = LAST_NUMBER.matcher(String.valueOf(images.get(i).get("folder")));
            if (number.find() && !number.group().equals(String.valueOf(i))) {
                throw VamErrors.param("\"" + row.get("name") + "\" has no image of one camera");
            }
            // Sensors are sent in the order of their names, and the calibration file lists cameras in the order of the folders.
            var sensor = String.format("CAMERA_%02d", i);
            assets.add(asset(datasetId, row, sensor, "image", images.get(i)));
            assets.add(asset(datasetId, row, sensor, "calibration", calibration.get(0)));
        }
        return assets;
    }

    private static List<Map<String, Object>> pick(List<Map<String, Object>> files, Pattern folder) {
        return files.stream().filter(file -> folder.matcher(String.valueOf(file.get("folder"))).matches())
                .sorted(Comparator.comparing((Map<String, Object> file) -> String.valueOf(file.get("folder")), VamOpenDatasetUseCase::natural)).collect(Collectors.toList());
    }

    private static Map<String, Object> one(List<Map<String, Object>> files, Map<String, Object> row) {
        if (files.isEmpty()) {
            throw VamErrors.param("\"" + row.get("name") + "\" has no file to label");
        }
        return files.get(0);
    }

    private static Asset asset(long datasetId, Map<String, Object> row, String sensor, String key, Map<String, Object> file) {
        var asset = new Asset();
        asset.setDatasetId(datasetId);
        asset.setDataId((Long) row.get("id"));
        asset.setSensorKey(sensor);
        asset.setAssetKey(key);
        asset.setFileId((Long) file.get("file_id"));
        return asset;
    }

    /**
     * Compares runs of digits as numbers, so that frame-2 comes before frame-10
     */
    static int natural(String a, String b) {
        return padded(a).compareTo(padded(b));
    }

    private static String padded(String text) {
        return DIGITS.matcher(text.toLowerCase()).replaceAll(run -> "0".repeat(Math.max(0, 20 - run.group().length())) + run.group());
    }
}
