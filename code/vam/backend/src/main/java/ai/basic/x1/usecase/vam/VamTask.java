package ai.basic.x1.usecase.vam;

import lombok.Data;

import java.util.Map;
import java.util.Set;

/**
 * A task row together with what the current person may do with it.
 */
@Data
public class VamTask {

    /**
     * Shapes on one camera, kept per object with key frames, that a 2D task (kind box2d) takes
     */
    static final Set<String> IMAGE_SHAPES = Set.of("box2d", "polygon2d", "polyline2d", "points2d", "ellipse2d", "cuboid2d", "tag2d");
    /**
     * What an HD map task (kind lane) takes. These labels belong to the whole segment and lie in the world frame.
     */
    static final Set<String> MAP_KINDS = Set.of("lane", "boundary", "map_area", "map_point");

    private long id;
    private long projectId;
    private long sequenceId;
    private String classVersion;
    private String kind;
    private int firstIdx;
    private int lastIdx;
    private String state;
    private long rev;
    private String boxMode;
    private Long leaseOwner;
    private String leaseId;
    private String sessionRef;
    private String tabId;
    private boolean leaseAlive;

    private boolean manager;
    /**
     * annotator, review1 or review2 when the person is assigned to the task
     */
    private String role;

    public VamTask(Map<String, Object> row, Map<String, Object> sequence) {
        id = number(row, "id");
        projectId = number(sequence, "project_id");
        sequenceId = number(row, "sequence_id");
        classVersion = (String) sequence.get("class_version");
        kind = (String) row.get("kind");
        firstIdx = (int) number(row, "first_idx");
        lastIdx = (int) number(row, "last_idx");
        state = (String) row.get("state");
        rev = number(row, "rev");
        boxMode = (String) row.get("box_mode");
        leaseOwner = (Long) row.get("lease_owner");
        leaseId = (String) row.get("lease_id");
        sessionRef = (String) row.get("session_ref");
        tabId = (String) row.get("tab_id");
        leaseAlive = row.get("lease_alive") != null && number(row, "lease_alive") == 1;
    }

    private static long number(Map<String, Object> row, String key) {
        return ((Number) row.get(key)).longValue();
    }

    public boolean isEditableState() {
        return "annotating".equals(state) || "rework".equals(state);
    }

    /**
     * The 2D task takes every shape drawn on an image and the map task every part of a map, the others one kind each.
     */
    public boolean takes(Object labelKind) {
        if (labelKind == null) {
            return false;
        }
        return "box2d".equals(kind) ? IMAGE_SHAPES.contains(labelKind) : "lane".equals(kind) ? MAP_KINDS.contains(labelKind) : kind.equals(labelKind);
    }

    /**
     * Images are enough for the 2D kinds. The others also need point clouds and calibration.
     */
    public static boolean needsAsset(String kind, String assetKey) {
        return !("box2d".equals(kind) || "mask2d".equals(kind)) || "image".equals(assetKey);
    }
}
