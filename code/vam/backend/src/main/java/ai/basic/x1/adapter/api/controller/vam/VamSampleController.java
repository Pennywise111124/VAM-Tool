package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamSampleRequest;
import ai.basic.x1.usecase.vam.VamSampleUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/**
 * Draws of the tasks that go to review 2. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1/projects/{projectId}/samples")
public class VamSampleController {

    @Autowired
    private VamSampleUseCase samples;

    @GetMapping
    public List<Map<String, Object>> list(@PathVariable Long projectId, @LoggedUser LoggedUserDTO user) {
        return samples.list(projectId, user.getId());
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> draw(@PathVariable Long projectId, @Validated @RequestBody VamSampleRequest request, @LoggedUser LoggedUserDTO user) {
        return samples.draw(projectId, request, user.getId());
    }

    @PostMapping("/{sampleId}/stop")
    public Map<String, Object> stop(@PathVariable Long projectId, @PathVariable Long sampleId, @LoggedUser LoggedUserDTO user) {
        return samples.stop(projectId, sampleId, user.getId());
    }
}
