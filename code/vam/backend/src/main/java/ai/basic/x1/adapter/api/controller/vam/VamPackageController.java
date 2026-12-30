package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamRequests;
import ai.basic.x1.usecase.vam.VamPackageUseCase;
import ai.basic.x1.usecase.vam.VamSnapshotUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import javax.servlet.http.HttpServletResponse;
import java.util.List;
import java.util.Map;

/**
 * Accepted versions and the VAM package. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1")
public class VamPackageController {

    @Autowired
    private VamSnapshotUseCase snapshots;
    @Autowired
    private VamPackageUseCase packages;

    @GetMapping("/tasks/{taskId}/snapshots")
    public List<Map<String, Object>> snapshots(@PathVariable Long taskId, @LoggedUser LoggedUserDTO user) {
        return snapshots.list(taskId, user.getId());
    }

    @GetMapping("/tasks/{taskId}/snapshots/{rev}")
    public void snapshot(@PathVariable Long taskId, @PathVariable Long rev, @LoggedUser LoggedUserDTO user, HttpServletResponse response) throws Exception {
        VamResponses.send(snapshots.file(taskId, rev, user.getId()), "application/json", response);
    }

    @PostMapping("/projects/{projectId}/exports")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public Map<String, Object> export(@PathVariable Long projectId, @Validated @RequestBody VamRequests.Export request, @LoggedUser LoggedUserDTO user) throws Exception {
        return packages.export(projectId, request, user.getId());
    }

    @GetMapping("/jobs/{jobId}/file")
    public void file(@PathVariable String jobId, @LoggedUser LoggedUserDTO user, HttpServletResponse response) throws Exception {
        VamResponses.send(packages.file(jobId, user.getId()), "application/zip", response);
    }

    /**
     * The body is the zip itself. Without confirm=true the package is only checked and nothing is written.
     */
    @PostMapping(value = "/projects/{projectId}/imports", consumes = "application/zip")
    public Map<String, Object> importPackage(@PathVariable Long projectId, @RequestBody byte[] zip, @RequestParam(defaultValue = "false") boolean confirm,
                                             @LoggedUser LoggedUserDTO user, HttpServletResponse response) throws Exception {
        var answer = packages.importPackage(projectId, zip, confirm, user.getId());
        response.setStatus((confirm ? HttpStatus.ACCEPTED : HttpStatus.OK).value());
        return answer;
    }
}
