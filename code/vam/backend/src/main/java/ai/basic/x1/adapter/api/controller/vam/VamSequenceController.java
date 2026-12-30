package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamRequests;
import ai.basic.x1.usecase.vam.VamDatasetGuard;
import ai.basic.x1.usecase.vam.VamSequenceUseCase;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import javax.servlet.http.HttpServletResponse;
import java.util.Map;

/**
 * Import of a sequence, its frames and its files. Contract in docs/02_Backend/08_API.md.
 */
@RestController
@RequestMapping("/vam/v1")
public class VamSequenceController {

    @Autowired
    private VamSequenceUseCase sequences;
    @Autowired
    private VamResponses responses;
    @Autowired
    private VamDatasetGuard datasetGuard;

    @GetMapping("/projects/{projectId}/datasets")
    public Map<String, Object> sources(@PathVariable Long projectId, @LoggedUser LoggedUserDTO user) {
        return sequences.sources(projectId, user.getId());
    }

    @PostMapping("/projects/{projectId}/sequences")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public Map<String, Object> createSequence(@PathVariable Long projectId, @Validated @RequestBody VamRequests.CreateSequence request, @LoggedUser LoggedUserDTO user) {
        return sequences.create(projectId, request, user.getId());
    }

    @GetMapping("/jobs/{jobId}")
    public Map<String, Object> job(@PathVariable String jobId, @LoggedUser LoggedUserDTO user) {
        return sequences.job(jobId, user.getId());
    }

    @GetMapping("/sequences/{sequenceId}/meta")
    public Map<String, Object> meta(@PathVariable Long sequenceId, @LoggedUser LoggedUserDTO user) {
        return sequences.meta(sequenceId, user.getId());
    }

    /**
     * Sends the bytes through the backend, so access ends as soon as it is taken away. No storage link is given out.
     */
    @GetMapping("/sequences/{sequenceId}/files/{fileKey}")
    public void file(@PathVariable Long sequenceId, @PathVariable String fileKey, @LoggedUser LoggedUserDTO user, HttpServletResponse response) throws Exception {
        responses.send(sequences.file(sequenceId, fileKey, user.getId()), response);
    }

    /**
     * Asked by nginx before it passes a signed storage link on. Not reachable from outside.
     */
    @GetMapping("/storage-access")
    public ResponseEntity<Void> storageAccess(@RequestHeader("X-Dataset-Id") long datasetId) {
        return ResponseEntity.status(datasetGuard.allowsStorageLinks(datasetId) ? HttpStatus.NO_CONTENT : HttpStatus.FORBIDDEN).build();
    }
}
