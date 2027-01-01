package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.usecase.vam.VamQualityUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * Automatic check of labels. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1")
public class VamQualityController {

    @Autowired
    private VamQualityUseCase quality;

    @GetMapping("/tasks/{taskId}/qc")
    public Map<String, Object> check(@PathVariable Long taskId, @LoggedUser LoggedUserDTO user) {
        return quality.check(taskId, user.getId());
    }
}
