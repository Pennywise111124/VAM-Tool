package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamRequests;
import ai.basic.x1.usecase.vam.VamAttributeUseCase;
import ai.basic.x1.usecase.vam.VamProjectUseCase;
import ai.basic.x1.usecase.vam.VamStatsUseCase;
import ai.basic.x1.usecase.vam.VamTagUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Projects, members, class catalogue and bound datasets. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1")
public class VamProjectController {

    @Autowired
    private VamProjectUseCase projects;
    @Autowired
    private VamAttributeUseCase attributes;
    @Autowired
    private VamTagUseCase tags;
    @Autowired
    private VamStatsUseCase stats;

    @GetMapping("/projects")
    public List<Map<String, Object>> projects(@LoggedUser LoggedUserDTO user) {
        return projects.projects(user.getId());
    }

    @PostMapping("/projects")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> createProject(@Validated @RequestBody VamRequests.CreateProject request, @LoggedUser LoggedUserDTO user) {
        return projects.create(request.getName(), request.getClassVersion(), user.getId());
    }

    @GetMapping("/projects/{projectId}/members")
    public List<Map<String, Object>> members(@PathVariable Long projectId, @LoggedUser LoggedUserDTO user) {
        return projects.members(projectId, user.getId());
    }

    @PostMapping("/projects/{projectId}/members")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> setMember(@PathVariable Long projectId, @Validated @RequestBody VamRequests.SetMember request, @LoggedUser LoggedUserDTO user) {
        return projects.setMember(projectId, request.getUserId(), request.getRole(), request.isActive(), user.getId());
    }

    @GetMapping("/projects/{projectId}/stats")
    public Map<String, Object> stats(@PathVariable Long projectId, @LoggedUser LoggedUserDTO user) {
        return stats.stats(projectId, user.getId());
    }

    @GetMapping("/projects/{projectId}/classes")
    public Map<String, Object> classes(@PathVariable Long projectId, @RequestParam(value = "class_version", required = false) String classVersion, @LoggedUser LoggedUserDTO user) {
        return projects.classes(projectId, classVersion, user.getId());
    }

    @PutMapping("/projects/{projectId}/classes/{classKey}/attributes")
    public Map<String, Object> setAttributes(@PathVariable Long projectId, @PathVariable String classKey, @Validated @RequestBody VamRequests.SetAttributes request, @LoggedUser LoggedUserDTO user) {
        return attributes.replace(projectId, classKey, request.getAttributes(), request.getBase(), user.getId());
    }

    /**
     * The body holds the whole list in order: key, name and active for each tag.
     */
    @PutMapping("/projects/{projectId}/tags")
    public Map<String, Object> setTags(@PathVariable Long projectId, @RequestBody Map<String, List<Map<String, Object>>> request, @LoggedUser LoggedUserDTO user) {
        return tags.replace(projectId, request.get("tags"), request.get("base"), user.getId());
    }

    @PostMapping("/projects/{projectId}/datasets")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> bindDataset(@PathVariable Long projectId, @Validated @RequestBody VamRequests.BindDataset request, @LoggedUser LoggedUserDTO user) {
        var classes = new LinkedHashMap<Long, String>();
        request.getClasses().forEach(item -> classes.put(item.getClassId(), item.getKey()));
        return projects.bindDataset(projectId, request.getDatasetId(), request.getSourceVersion(), classes, user.getId());
    }
}
