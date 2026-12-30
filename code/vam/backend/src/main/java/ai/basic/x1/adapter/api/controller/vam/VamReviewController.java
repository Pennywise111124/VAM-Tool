package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamRequests;
import ai.basic.x1.usecase.vam.VamReviewUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * Steps between annotating, the two review rounds and acceptance. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1")
public class VamReviewController {

    @Autowired
    private VamReviewUseCase reviews;

    @PostMapping("/tasks/{taskId}/submit")
    public Map<String, Object> submit(@PathVariable Long taskId, @Validated @RequestBody VamRequests.TaskStep request,
                                      @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization, @LoggedUser LoggedUserDTO user) {
        return reviews.submit(taskId, request, VamResponses.token(authorization), user.getId());
    }

    @PostMapping("/tasks/{taskId}/approve")
    public Map<String, Object> approve(@PathVariable Long taskId, @Validated @RequestBody VamRequests.TaskStep request, @LoggedUser LoggedUserDTO user) throws Exception {
        return reviews.approve(taskId, request, user.getId());
    }

    @PostMapping("/tasks/{taskId}/return")
    public Map<String, Object> giveBack(@PathVariable Long taskId, @Validated @RequestBody VamRequests.TaskStep request, @LoggedUser LoggedUserDTO user) throws Exception {
        return reviews.giveBack(taskId, request, user.getId());
    }

    @PostMapping("/tasks/{taskId}/reopen")
    public Map<String, Object> reopen(@PathVariable Long taskId, @Validated @RequestBody VamRequests.TaskStep request, @LoggedUser LoggedUserDTO user) throws Exception {
        return reviews.reopen(taskId, request, user.getId());
    }

    @PostMapping("/tasks/{taskId}/cancel")
    public Map<String, Object> cancel(@PathVariable Long taskId, @Validated @RequestBody VamRequests.TaskStep request, @LoggedUser LoggedUserDTO user) throws Exception {
        return reviews.cancel(taskId, request, user.getId());
    }

    @PostMapping("/tasks/{taskId}/restore")
    public Map<String, Object> restore(@PathVariable Long taskId, @Validated @RequestBody VamRequests.TaskStep request, @LoggedUser LoggedUserDTO user) throws Exception {
        return reviews.restore(taskId, request, user.getId());
    }

    @GetMapping("/tasks/{taskId}/issues")
    public Map<String, Object> issues(@PathVariable Long taskId, @LoggedUser LoggedUserDTO user) {
        return reviews.list(taskId, user.getId());
    }

    @PostMapping("/tasks/{taskId}/issues")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> report(@PathVariable Long taskId, @Validated @RequestBody VamRequests.CreateIssue request, @LoggedUser LoggedUserDTO user) {
        return reviews.report(taskId, request, user.getId());
    }

    @PostMapping("/issues/{issueId}/answer")
    public Map<String, Object> answer(@PathVariable Long issueId, @Validated @RequestBody VamRequests.IssueStep request,
                                      @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization, @LoggedUser LoggedUserDTO user) {
        return reviews.answer(reviews.taskOf(issueId), issueId, request, VamResponses.token(authorization), user.getId());
    }

    @PostMapping("/issues/{issueId}/close")
    public Map<String, Object> close(@PathVariable Long issueId, @Validated @RequestBody VamRequests.IssueStep request, @LoggedUser LoggedUserDTO user) {
        return reviews.decide(reviews.taskOf(issueId), issueId, true, request, user.getId());
    }

    @PostMapping("/issues/{issueId}/reopen")
    public Map<String, Object> reopenIssue(@PathVariable Long issueId, @Validated @RequestBody VamRequests.IssueStep request, @LoggedUser LoggedUserDTO user) {
        return reviews.decide(reviews.taskOf(issueId), issueId, false, request, user.getId());
    }
}
