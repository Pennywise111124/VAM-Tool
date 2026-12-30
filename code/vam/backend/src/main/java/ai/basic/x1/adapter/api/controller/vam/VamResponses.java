package ai.basic.x1.adapter.api.controller.vam;

import ai.basic.x1.adapter.port.minio.MinioService;
import cn.hutool.core.util.StrUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.stereotype.Component;

import javax.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.Map;

/**
 * What the VAM controllers share.
 */
@Component
public class VamResponses {

    @Autowired
    private MinioService minioService;

    void send(Map<String, Object> file, HttpServletResponse response) throws Exception {
        try (var in = minioService.getObject((String) file.get("bucket_name"), (String) file.get("path"))) {
            response.setContentType(StrUtil.blankToDefault((String) file.get("type"), "application/octet-stream"));
            response.setContentLengthLong(((Number) file.get("size")).longValue());
            response.setHeader(HttpHeaders.CACHE_CONTROL, "private, no-store");
            response.setHeader("X-Content-Type-Options", "nosniff");
            in.transferTo(response.getOutputStream());
        }
    }

    static void send(byte[] bytes, String type, HttpServletResponse response) throws IOException {
        response.setContentType(type);
        response.setContentLength(bytes.length);
        response.setHeader(HttpHeaders.CACHE_CONTROL, "private, no-store");
        response.setHeader("X-Content-Type-Options", "nosniff");
        response.getOutputStream().write(bytes);
    }

    static String token(String authorization) {
        return StrUtil.removePrefix(authorization, "Bearer ").trim();
    }
}
