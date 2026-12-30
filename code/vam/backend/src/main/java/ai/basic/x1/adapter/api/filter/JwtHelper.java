package ai.basic.x1.adapter.api.filter;

import cn.hutool.core.util.RandomUtil;
import io.jsonwebtoken.*;

import java.time.OffsetDateTime;
import java.util.Date;
import java.util.Map;

/**
 * @author Jagger Wang
 */
public class JwtHelper {

    private JwtParser jwtParser;

    private String jwtSecret;

    private String jwtIssuer;

    private Integer jwtExpireHours;

    public JwtHelper(String jwtSecret, String jwtIssuer, Integer jwtExpireHours) {
        this.jwtParser = Jwts.parser().setSigningKey(jwtSecret);
        this.jwtExpireHours = jwtExpireHours;
        this.jwtSecret = jwtSecret;
        this.jwtIssuer = jwtIssuer;
    }

    public JwtHelper(String jwtSecret) {
        this(jwtSecret, null, null);
    }

    public String generateToken(JwtPayload payload) {
        // A builder per call, because one shared builder can mix up two users who log in at the same time.
        // The random id keeps two sessions opened in the same second apart, so logging out ends only one.
        return Jwts.builder()
                .setIssuer(jwtIssuer)
                .setIssuedAt(new Date())
                .setId(RandomUtil.randomString(12))
                .setSubject(payload.getUserId().toString())
                .setExpiration(payload.getExpireTime())
                .signWith(SignatureAlgorithm.HS512, jwtSecret)
                .compact();
    }

    public boolean validateToken(String token) {
        try {
            jwtParser.parseClaimsJws(token);
        } catch (JwtException e) {
            return false;
        }

        return true;
    }

    public JwtPayload getPayload(String token) {
        Claims claims;
        try {
            claims = jwtParser.parseClaimsJws(token).getBody();
        } catch (JwtException e) {
            return null;
        }

        return JwtPayload.builder()
                .userId(Long.parseLong(claims.getSubject()))
                .build();
    }

    public JwtPayload parseToken(String token) {
        Claims claims = jwtParser.parseClaimsJws(token).getBody();
        return JwtPayload.builder()
                .userId(Long.parseLong(claims.getSubject()))
                .build();
    }

    public OffsetDateTime getDefaultExpireTime() {
        return OffsetDateTime.now().plusHours(jwtExpireHours);
    }
}
