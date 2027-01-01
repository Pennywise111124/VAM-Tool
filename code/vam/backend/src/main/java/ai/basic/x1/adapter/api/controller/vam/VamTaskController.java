package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamRequests;
import ai.basic.x1.usecase.vam.VamLeaseUseCase;
import ai.basic.x1.usecase.vam.VamOpenDatasetUseCase;
import ai.basic.x1.usecase.vam.VamTaskUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import javax.servlet.http.HttpServletResponse;
import java.util.List;
import java.util.Map;

/**
 * Tasks, assignment, history and the editing lease. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1")
public class VamTaskController {

    @Autowired
    private VamTaskUseCase tasks;
    @Autowired
    private VamLeaseUseCase leases;
    @Autowired
    private VamOpenDatasetUseCase openDataset;

    /**
     * The task of this person on the clicked data, made on the first click.
     */
    @PostMapping("/datasets/{datasetId}/open")
    public Map<String, Object> openDataset(@PathVariable Long datasetId, @RequestBody VamRequests.OpenDataset request, @LoggedUser LoggedUserDTO user) {
        return openDataset.open(datasetId, request.getKind(), request.getDataId(), user.getId());
    }

    @PostMapping("/tasks")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> createTask(@Validated @RequestBody VamRequests.CreateTask request, @LoggedUser LoggedUserDTO user) {
        return tasks.create(request, user.getId());
    }

    @PostMapping("/tasks/{taskId}/assign")
    public Map<String, Object> assign(@PathVariable Long taskId, @Validated @RequestBody VamRequests.Assign request, @LoggedUser LoggedUserDTO user) {
        return tasks.assign(taskId, request, user.getId());
    }

    @PostMapping("/tasks/{taskId}/plan")
    public Map<String, Object> plan(@PathVariable Long taskId, @Validated @RequestBody VamRequests.ChangePlan request, @LoggedUser LoggedUserDTO user) {
        return tasks.plan(taskId, request, user.getId());
    }

    @GetMapping("/tasks")
    public Map<String, Object> tasks(@RequestParam(defaultValue = "false") boolean mine, @RequestParam(defaultValue = "0") long cursor,
                                     @RequestParam(defaultValue = "50") int limit, @LoggedUser LoggedUserDTO user) {
        return tasks.list(mine, cursor, limit, user.getId());
    }

    @GetMapping("/tasks/{taskId}")
    public Map<String, Object> task(@PathVariable Long taskId, @LoggedUser LoggedUserDTO user) {
        return tasks.detail(taskId, user.getId());
    }

    @GetMapping("/tasks/{taskId}/events")
    public List<Map<String, Object>> events(@PathVariable Long taskId, @LoggedUser LoggedUserDTO user) {
        return tasks.events(taskId, user.getId());
    }

    @PostMapping("/tasks/{taskId}/lock")
    public Map<String, Object> lock(@PathVariable Long taskId, @Validated @RequestBody VamRequests.Lock request,
                                    @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization, @LoggedUser LoggedUserDTO user) {
        return leases.acquire(taskId, request.getTabId(), request.getLeaseId(), VamResponses.token(authorization), user.getId());
    }

    @DeleteMapping("/tasks/{taskId}/lock")
    public void unlock(@PathVariable Long taskId, @Validated @RequestBody VamRequests.Lock request,
                       @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization, @LoggedUser LoggedUserDTO user, HttpServletResponse response) {
        leases.release(taskId, request.getTabId(), request.getLeaseId(), VamResponses.token(authorization), user.getId());
        response.setStatus(HttpStatus.NO_CONTENT.value());
    }
}
