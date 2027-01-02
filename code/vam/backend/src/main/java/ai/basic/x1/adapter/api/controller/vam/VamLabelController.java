package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamRequests;
import ai.basic.x1.usecase.vam.VamLabelUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import javax.servlet.http.HttpServletResponse;
import java.io.InputStream;
import java.util.Map;

/**
 * Labels of a task and the files they use. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1")
public class VamLabelController {

    @Autowired
    private VamLabelUseCase labels;
    @Autowired
    private VamResponses responses;

    @GetMapping("/tasks/{taskId}/annotations")
    public Map<String, Object> labels(@PathVariable Long taskId, @RequestParam(required = false) Integer frame,
                                      @RequestParam(defaultValue = "false") boolean interpolated, @LoggedUser LoggedUserDTO user) {
        return labels.read(taskId, frame, interpolated, user.getId());
    }

    @GetMapping("/tasks/{taskId}/box-mode")
    public Map<String, Object> boxMode(@PathVariable Long taskId, @LoggedUser LoggedUserDTO user) {
        return labels.boxMode(taskId, user.getId());
    }

    @PatchMapping("/tasks/{taskId}/box-mode")
    public Map<String, Object> setBoxMode(@PathVariable Long taskId, @Validated @RequestBody VamRequests.SetBoxMode request,
                                          @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization, @LoggedUser LoggedUserDTO user) {
        return labels.setBoxMode(taskId, request, VamResponses.token(authorization), user.getId());
    }

    @PatchMapping("/tasks/{taskId}/annotations")
    public Map<String, Object> saveLabels(@PathVariable Long taskId, @Validated @RequestBody VamRequests.SaveLabels request,
                                          @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization, @LoggedUser LoggedUserDTO user) {
        return labels.save(taskId, request, VamResponses.token(authorization), user.getId());
    }

    @PutMapping("/tasks/{taskId}/uploads/{key}")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> upload(@PathVariable Long taskId, @PathVariable String key, InputStream body,
                                      @RequestHeader(value = HttpHeaders.CONTENT_TYPE, required = false) String contentType,
                                      @RequestHeader(value = "X-VAM-Lease-Id", required = false) String leaseId,
                                      @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization, @LoggedUser LoggedUserDTO user) throws Exception {
        // One byte over the limit is enough to refuse the file, whatever its length says.
        var bytes = body.readNBytes(VamLabelUseCase.MAX_UPLOAD_BYTES + 1);
        return labels.upload(taskId, key, contentType, bytes, leaseId, VamResponses.token(authorization), user.getId());
    }

    @GetMapping("/tasks/{taskId}/annotations/{labelId}/mask")
    public void mask(@PathVariable Long taskId, @PathVariable String labelId, @RequestParam(required = false) Long rev,
                     @LoggedUser LoggedUserDTO user, HttpServletResponse response) throws Exception {
        responses.send(labels.mask(taskId, labelId, rev, user.getId()), response);
    }

    @GetMapping("/tasks/{taskId}/points/{frame}")
    public void points(@PathVariable Long taskId, @PathVariable Integer frame, @RequestParam(required = false) String label,
                       @RequestParam(required = false) Long rev, @LoggedUser LoggedUserDTO user, HttpServletResponse response) throws Exception {
        var file = labels.points(taskId, frame, label, rev, user.getId());
        if (file == null) {
            response.setStatus(HttpStatus.NO_CONTENT.value());
            return;
        }
        responses.send(file, response);
    }
}
