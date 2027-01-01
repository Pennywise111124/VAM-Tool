package ai.basic.x1.adapter.dto.request;

import lombok.Data;

import javax.validation.constraints.NotBlank;
import javax.validation.constraints.Pattern;

@Data
public class FirstPasswordRequestDTO {

    @NotBlank
    private String username;

    /**
     * The temporary one
     */
    @NotBlank
    private String password;

    @NotBlank
    @Pattern(regexp = UserAuthRequestDTO.PASSWORD_REGEX, message = UserAuthRequestDTO.PASSWORD_ERROR)
    private String newPassword;

}
