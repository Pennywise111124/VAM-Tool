package ai.basic.x1.adapter.api.config;

import org.springframework.context.annotation.ComponentScan;
import org.springframework.context.annotation.Configuration;

/**
 * The application scans only the adapter package, so the VAM services are added here.
 */
@Configuration
@ComponentScan("ai.basic.x1.usecase.vam")
public class VamConfig {
}
