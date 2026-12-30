package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.dto.ApiResult;
import ai.basic.x1.adapter.exception.ApiException;
import ai.basic.x1.usecase.exception.UsecaseCode;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.dao.PessimisticLockingFailureException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.BindException;
import org.springframework.web.bind.ServletRequestBindingException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Gives every VAM error its own HTTP status and a request_id that can be found in the log.
 * The original API keeps the shared handler and its behaviour.
 */
@RestControllerAdvice(basePackageClasses = VamTaskController.class)
@Order(Ordered.HIGHEST_PRECEDENCE)
@Slf4j
public class VamExceptionHandler {

    @ExceptionHandler(Throwable.class)
    public ResponseEntity<ApiResult<Map<String, Object>>> handle(Throwable error) {
        if (error instanceof ApiException) {
            var e = (ApiException) error;
            return reply(e.getStatus(), e.getCode(), e.getMessage(), e.getData(), null);
        }
        if (error instanceof BindException) {
            var fields = ((BindException) error).getFieldErrors().stream()
                    .map(f -> f.getField() + " " + f.getDefaultMessage()).sorted().collect(Collectors.joining(", "));
            return reply(HttpStatus.BAD_REQUEST, UsecaseCode.PARAM_ERROR, fields, null, null);
        }
        if (error instanceof PessimisticLockingFailureException) {
            // MySQL undid the whole transaction, so sending the same request again is safe.
            return reply(HttpStatus.SERVICE_UNAVAILABLE, UsecaseCode.UNKNOWN, "The server is busy, send the request again", null, error);
        }
        if (error instanceof HttpMessageNotReadableException || error instanceof ServletRequestBindingException || error instanceof MethodArgumentTypeMismatchException) {
            return reply(HttpStatus.BAD_REQUEST, UsecaseCode.PARAM_ERROR, "The request is not well formed", null, null);
        }
        return reply(HttpStatus.INTERNAL_SERVER_ERROR, UsecaseCode.UNKNOWN, UsecaseCode.UNKNOWN.getMessage(), null, error);
    }

    private ResponseEntity<ApiResult<Map<String, Object>>> reply(HttpStatus status, UsecaseCode code, String message, Map<String, Object> details, Throwable unexpected) {
        var data = new LinkedHashMap<String, Object>();
        if (details != null) {
            data.putAll(details);
        }
        data.put("request_id", UUID.randomUUID().toString());
        if (unexpected == null) {
            log.info("vam request {} refused: {} {} {}", data.get("request_id"), status.value(), code, message);
        } else {
            log.error("vam request {} failed", data.get("request_id"), unexpected);
        }
        return ResponseEntity.status(status).body(new ApiResult<>(code, message, data));
    }
}
