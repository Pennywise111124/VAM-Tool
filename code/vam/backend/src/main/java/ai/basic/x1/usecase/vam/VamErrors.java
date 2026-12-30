package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.exception.ApiException;
import ai.basic.x1.usecase.exception.UsecaseCode;
import org.springframework.http.HttpStatus;

import java.util.Map;

/**
 * Errors of the VAM API, each with its own HTTP status.
 */
public final class VamErrors {

    private VamErrors() {
    }

    /**
     * Also used when the resource does not exist, so that a refusal reveals nothing.
     */
    public static ApiException forbidden() {
        return new ApiException(HttpStatus.FORBIDDEN, UsecaseCode.FORBIDDEN, UsecaseCode.FORBIDDEN.getMessage());
    }

    public static ApiException bound() {
        return new ApiException(HttpStatus.FORBIDDEN, UsecaseCode.FORBIDDEN,
                "This data belongs to a VAM project. Open it from the VAM task");
    }

    public static ApiException leadOnly() {
        return new ApiException(HttpStatus.FORBIDDEN, UsecaseCode.FORBIDDEN, "Only a lead may do this");
    }

    public static ApiException param(String message) {
        return new ApiException(HttpStatus.BAD_REQUEST, UsecaseCode.PARAM_ERROR, message);
    }

    public static ApiException state(String message, Map<String, Object> data) {
        return new ApiException(HttpStatus.CONFLICT, UsecaseCode.INVALID_STATE, message, data);
    }

    public static ApiException conflict(UsecaseCode code, Map<String, Object> data) {
        return new ApiException(HttpStatus.CONFLICT, code, code.getMessage(), data);
    }

    public static ApiException locked(UsecaseCode code, Map<String, Object> data) {
        return new ApiException(HttpStatus.LOCKED, code, code.getMessage(), data);
    }
}
