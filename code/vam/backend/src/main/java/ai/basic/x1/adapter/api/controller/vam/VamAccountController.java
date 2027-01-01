package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.api.annotation.user.LoggedUser;
import ai.basic.x1.adapter.dto.LoggedUserDTO;
import ai.basic.x1.adapter.dto.vam.VamRequests;
import ai.basic.x1.entity.UserBO;
import ai.basic.x1.usecase.UserTokenUseCase;
import ai.basic.x1.usecase.UserUseCase;
import ai.basic.x1.usecase.exception.UsecaseException;
import ai.basic.x1.usecase.vam.VamAccess;
import ai.basic.x1.usecase.vam.VamErrors;
import ai.basic.x1.usecase.vam.VamProjectUseCase;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import javax.servlet.http.HttpServletResponse;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * The signed-in person and the end of the session. Contract in docs/02_Backend/08_API.md.
 */
@Slf4j
@RestController
@RequestMapping("/vam/v1")
public class VamAccountController {

    @Autowired
    private VamProjectUseCase projects;
    @Autowired
    private VamAccess access;
    @Autowired
    private UserUseCase users;
    @Autowired
    private UserTokenUseCase userTokenUseCase;

    @GetMapping("/me")
    public Map<String, Object> me(@LoggedUser LoggedUserDTO user) {
        var me = new LinkedHashMap<String, Object>();
        me.put("user_id", user.getId());
        me.put("username", user.getUsername());
        me.put("is_lead", access.isLead(user.getId()));
        me.put("projects", projects.projects(user.getId()));
        return me;
    }

    /**
     * Gives someone an account while open registration stays off. The password is temporary, see POST /user/first-password.
     */
    @PostMapping("/accounts")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> createAccount(@Validated @RequestBody VamRequests.CreateAccount request, @LoggedUser LoggedUserDTO user) {
        access.requireLead(user.getId());
        UserBO created;
        try {
            created = users.create(request.getUsername(), request.getPassword(), true);
        } catch (UsecaseException | DuplicateKeyException e) {
            throw VamErrors.state("The account already exists", Map.of("username", request.getUsername()));
        }
        log.info("vam account {} created by lead {}", created.getId(), user.getId());
        var account = new LinkedHashMap<String, Object>();
        account.put("user_id", created.getId());
        account.put("username", created.getUsername());
        return account;
    }

    @PostMapping("/auth/logout")
    public void logout(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization, HttpServletResponse response) {
        userTokenUseCase.revokeGatewayToken(VamResponses.token(authorization));
        response.setStatus(HttpStatus.NO_CONTENT.value());
    }
}
