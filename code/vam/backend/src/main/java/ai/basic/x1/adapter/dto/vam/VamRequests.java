package ai.basic.x1.adapter.dto.vam;

import ai.basic.x1.adapter.dto.request.UserAuthRequestDTO;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import com.fasterxml.jackson.databind.annotation.JsonNaming;
import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.ToString;

import javax.validation.Valid;
import javax.validation.constraints.Email;
import javax.validation.constraints.Min;
import javax.validation.constraints.NotBlank;
import javax.validation.constraints.NotEmpty;
import javax.validation.constraints.NotNull;
import javax.validation.constraints.Pattern;
import javax.validation.constraints.Size;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;

/**
 * Request bodies of the VAM API. Fields are snake_case in JSON.
 */
public final class VamRequests {

    private VamRequests() {
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class CreateAccount {
        @NotBlank
        @Size(max = 64)
        @Email
        private String username;
        @NotNull
        @Pattern(regexp = UserAuthRequestDTO.PASSWORD_REGEX, message = UserAuthRequestDTO.PASSWORD_ERROR)
        @ToString.Exclude
        private String password;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class CreateProject {
        @NotBlank
        @Size(max = 255)
        private String name;
        @NotBlank
        @Size(max = 64)
        private String classVersion;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class SetMember {
        @NotNull
        private Long userId;
        @NotBlank
        private String role;
        private boolean active = true;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class BindDataset {
        @NotNull
        private Long datasetId;
        @NotBlank
        @Size(max = 64)
        private String sourceVersion;
        @NotNull
        @Valid
        private List<ClassMapping> classes = List.of();
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class OpenDataset {
        /**
         * May be left out when the dataset takes only one kind
         */
        private String kind;
        private Long dataId;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class SetAttributes {
        /**
         * The whole list of the class in order: key, name, type, mutable, options, default
         */
        @NotNull
        private List<Map<String, Object>> attributes;
        /**
         * The list the change started from. When the project has another one by now, nothing is written.
         */
        private List<Map<String, Object>> base;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class ClassMapping {
        @NotNull
        private Long classId;
        @NotBlank
        private String key;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class CreateSequence {
        @NotBlank
        @Size(max = 191)
        private String sourceKey;
        @NotBlank
        @Size(max = 64)
        private String datasetVersion;
        @NotBlank
        private String format;
        @NotEmpty
        @Valid
        private List<Frame> frames;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class Frame {
        @NotNull
        @Min(0)
        private Integer idx;
        @NotNull
        @Min(0)
        private Long timestampUs;
        private Map<String, Object> pose;
        @NotEmpty
        @Valid
        private List<Asset> assets;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class Asset {
        @NotBlank
        @Size(max = 64)
        private String sensorKey;
        @NotBlank
        @Pattern(regexp = "image|cloud|calibration")
        private String assetKey;
        @NotNull
        private Long datasetId;
        @NotNull
        private Long dataId;
        /**
         * May be left out when the data has a single file
         */
        private Long fileId;
    }

    /**
     * What the manager tells the people of a task. Leaving a field out clears it.
     */
    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class TaskPlan {
        /**
         * A calendar date, like 2027-01-31
         */
        private LocalDate dueOn;
        @Pattern(regexp = "low|normal|high")
        private String priority;
        @Size(max = 2000)
        private String note;
    }

    @Data
    @EqualsAndHashCode(callSuper = true)
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class ChangePlan extends TaskPlan {
        /**
         * The fields to write. The others stay as they are. Left out, all three are written.
         */
        private List<@Pattern(regexp = "due_on|priority|note") String> only;
    }

    @Data
    @EqualsAndHashCode(callSuper = true)
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class CreateTask extends TaskPlan {
        @NotNull
        private Long sequenceId;
        @NotBlank
        @Pattern(regexp = "box2d|mask2d|box3d|points3d|lane")
        private String kind;
        @NotNull
        private Integer firstIdx;
        @NotNull
        private Integer lastIdx;
        private String boxMode;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class SetBoxMode {
        @NotBlank
        private String clientOp;
        private String leaseId;
        @NotNull
        private Long taskRev;
        @NotNull
        @Pattern(regexp = "manual|interpolate")
        private String boxMode;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class SaveLabels {
        @NotBlank
        private String clientOp;
        private String leaseId;
        @NotNull
        private Long taskRev;
        @NotEmpty
        @Size(max = 1000)
        @Valid
        private List<LabelOp> ops;
        /**
         * Only for 3D segmentation, one uploaded file for each frame that changes
         */
        @Size(max = 1000)
        @Valid
        private List<@NotNull PointFile> pointFiles;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class PointFile {
        @NotNull
        private Integer frame;
        @NotBlank
        private String uploadId;
    }

    /**
     * The fields that came later are left out of the digest of client_op while they are empty,
     * so a request that was answered before they existed is still recognised.
     */
    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class LabelOp {
        @NotBlank
        private String op;
        @NotBlank
        private String id;
        @NotNull
        private Long baseRev;
        private String kind;
        @JsonProperty("class")
        private String classKey;
        private String track;
        private String source;
        private String scope;
        private Integer frame;
        private Map<String, Object> data;
        /**
         * The other lane of link and unlink
         */
        @JsonInclude(JsonInclude.Include.NON_NULL)
        private String toId;
        /**
         * The model behind a label with source ai or ai_edited
         */
        @Size(max = 64)
        @JsonInclude(JsonInclude.Include.NON_NULL)
        private String modelVersion;
        /**
         * Time a person worked on the label for this change, in milliseconds
         */
        @Min(0)
        @JsonInclude(JsonInclude.Include.NON_NULL)
        private Integer activeMs;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class Lock {
        @NotBlank
        @Size(max = 64)
        private String tabId;
        /**
         * Given to renew or release, left out to take the lock
         */
        @Size(max = 64)
        private String leaseId;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class Assign {
        @NotNull
        private Long annotator;
        @NotNull
        private Long reviewer1;
        @NotNull
        private Long reviewer2;
        @NotNull
        private Long taskRev;
        @NotBlank
        private String clientOp;
        /**
         * Required when the task already has people
         */
        private String reason;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class TaskStep {
        @NotNull
        private Long taskRev;
        @NotBlank
        private String clientOp;
        /**
         * Only for submitting
         */
        private String leaseId;
        /**
         * Required to return, reopen, cancel or restore a task
         */
        @Size(max = 5000)
        private String reason;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class CreateIssue {
        @NotNull
        private Long taskRev;
        @NotBlank
        private String clientOp;
        private Integer frame;
        private String labelId;
        @Size(max = 64)
        private String camera;
        /**
         * x and y, in 3D also z. Needed when no label is named
         */
        private Map<String, Double> position;
        @Size(max = 5000)
        private String body;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class IssueStep {
        @NotNull
        private Long taskRev;
        @NotBlank
        private String clientOp;
        /**
         * Only for answering
         */
        private String leaseId;
        @Size(max = 5000)
        private String body;
    }

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class Export {
        @NotEmpty
        @Size(max = 1000)
        private List<@NotNull Long> snapshotIds;
        @NotBlank
        private String format;
    }
}
