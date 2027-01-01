package ai.basic.x1.adapter.dto.vam;

import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import com.fasterxml.jackson.databind.annotation.JsonNaming;
import lombok.Data;

import javax.validation.constraints.Max;
import javax.validation.constraints.Min;
import javax.validation.constraints.NotBlank;
import javax.validation.constraints.NotEmpty;
import javax.validation.constraints.NotNull;
import javax.validation.constraints.Size;
import java.util.List;

/**
 * Tasks to draw from, and the share of them that goes to review 2
 */
@Data
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
public class VamSampleRequest {
    @NotNull
    @Min(1)
    @Max(99)
    private Integer percent;
    @NotEmpty
    @Size(max = 1000)
    private List<@NotNull Long> taskIds;
    @NotBlank
    @Size(max = 500)
    private String reason;
}
