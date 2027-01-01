package ai.basic.x1.adapter.dto.vam;

import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import com.fasterxml.jackson.databind.annotation.JsonNaming;
import lombok.Data;

import javax.validation.Valid;
import javax.validation.constraints.NotBlank;
import javax.validation.constraints.NotEmpty;
import javax.validation.constraints.NotNull;
import javax.validation.constraints.Size;
import java.util.List;

/**
 * Objects of two tasks that follow each other and are the same object
 */
@Data
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
public class VamTrackLinkRequest {
    @NotNull
    private Long leftTask;
    @NotNull
    private Long rightTask;
    @NotEmpty
    @Size(max = 1000)
    private List<@NotNull @Valid Pair> links;

    @Data
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class Pair {
        @NotBlank
        private String leftTrack;
        @NotBlank
        private String rightTrack;
    }
}
