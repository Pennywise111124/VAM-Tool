package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamTrackLinkRequest;
import ai.basic.x1.usecase.vam.VamTrackLinkUseCase;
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

import java.util.List;
import java.util.Map;

/**
 * Links between objects of tasks that follow each other. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1/projects/{projectId}/track-links")
public class VamTrackLinkController {

    @Autowired
    private VamTrackLinkUseCase links;

    @GetMapping
    public List<Map<String, Object>> pairs(@PathVariable Long projectId, @LoggedUser LoggedUserDTO user) {
        return links.pairs(projectId, user.getId());
    }

    @GetMapping("/pair")
    public Map<String, Object> pair(@PathVariable Long projectId, @RequestParam Long left, @RequestParam Long right, @LoggedUser LoggedUserDTO user) {
        return links.pair(projectId, left, right, user.getId());
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> link(@PathVariable Long projectId, @Validated @RequestBody VamTrackLinkRequest request, @LoggedUser LoggedUserDTO user) {
        return links.link(projectId, request, user.getId());
    }

    @PostMapping("/{linkId}/remove")
    public Map<String, Object> remove(@PathVariable Long projectId, @PathVariable Long linkId, @LoggedUser LoggedUserDTO user) {
        return links.remove(projectId, linkId, user.getId());
    }
}
