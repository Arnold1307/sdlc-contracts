# Java-Observability-Muster (WS-02)

Vorlage für Spring-Boot-Dienste im SDLC-Workspace (SpecLab, ACTOR, KANON, company-mcp, company-skill-path, contextchat, company-brain, Pontix). Zielversion: **Spring Boot 4.1.x** (wie SpecLab/ACTOR). ai-learning folgt nach dem Upgrade in WS-12.

Bezug: `sdlc-plattform/specs/02-trace-und-observability.md` (A-1, A-5, A-6, A-7, A-9).

## 1. Maven-Abhängigkeiten

Versions kommen aus dem Spring-Boot-Parent-BOM. Zusätzlich zum vorhandenen `spring-boot-starter-actuator` (Spring Boot **4.1.x**):

```xml
<!-- Micrometer Tracing + OpenTelemetry SDK + OTLP (Boot-4-Starter) -->
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-opentelemetry</artifactId>
</dependency>

<!-- Prometheus-Scrape für /actuator/prometheus -->
<dependency>
  <groupId>io.micrometer</groupId>
  <artifactId>micrometer-registry-prometheus</artifactId>
</dependency>
```

Der Starter bringt `micrometer-tracing-bridge-otel` und den OTLP-Exporter mit. HTTP-Server und instrumentierte `RestClient`/`RestTemplate`/`WebClient`-Beans propagieren den Trace-Kontext über Observation.

## 2. `application.yml`

```yaml
management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus,metrics
  endpoint:
    health:
      probes:
        enabled: true
  metrics:
    tags:
      application: ${spring.application.name}
  tracing:
    sampling:
      # Dev: 1.0 – Prod: 0.1 (oder über Env überschreiben)
      probability: ${SDLC_TRACE_SAMPLING:1.0}
  opentelemetry:
    tracing:
      export:
        otlp:
          endpoint: ${OTEL_EXPORTER_OTLP_ENDPOINT:http://localhost:4318/v1/traces}

logging:
  pattern:
    level: "%5p [${spring.application.name:},%X{traceId:-},%X{spanId:-}]"
```

Hinweise:

- `SDLC_TRACE_SAMPLING` steuert die Abtastrate (Spec A-1). In Produktion `0.1` setzen; Golden-Path-Traces mit Baggage `sdlc.spec_ref` werden zusätzlich im Collector per `tail_sampling` behalten.
- OTLP-HTTP-Standardport des lokalen Stacks: `4318`. Property unter Spring Boot 4.1: `management.opentelemetry.tracing.export.otlp.endpoint` (nicht mehr `management.otlp.tracing.endpoint`).
- `/actuator/prometheus` muss erreichbar sein (A-7). Security: Actuator-Endpunkte nur intern freigeben.

## 3. Logback (Alternative zum Pattern in `application.yml`)

Wenn ein eigenes `logback-spring.xml` genutzt wird:

```xml
<property name="CONSOLE_LOG_PATTERN"
          value="%d{ISO8601} %5p [${spring.application.name:},%X{traceId:-},%X{spanId:-}] %logger{36} - %msg%n"/>
```

Damit sind Logs in Loki über `trace_id` mit Tempo verknüpfbar (AK-3).

## 4. Baggage `sdlc.spec_ref` → Span-Attribut

W3C-Baggage-Key: `sdlc.spec_ref=<ref>@<version>` (A-5). Beim Empfang als Span-Attribut `sdlc.spec_ref` setzen, damit Tempo nach Spec filtern kann.

Beispiel `TracingConfig.java`:

```java
package …config;

import io.micrometer.tracing.Tracer;
import io.micrometer.tracing.Baggage;
import jakarta.servlet.Filter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;

@Configuration
public class TracingConfig {

  public static final String BAGGAGE_SPEC_REF = "sdlc.spec_ref";
  public static final String ATTR_SPEC_REF = "sdlc.spec_ref";

  @Bean
  @Order(Ordered.HIGHEST_PRECEDENCE + 20)
  Filter specRefSpanAttributeFilter(Tracer tracer) {
    return (request, response, chain) -> {
      Baggage baggage = tracer.getBaggage(BAGGAGE_SPEC_REF);
      String value = baggage != null ? baggage.get() : null;
      if (value != null && !value.isBlank() && tracer.currentSpan() != null) {
        // Nur kurze IDs/Versionen – keine Spec-Texte (A-9)
        if (value.length() <= 256 && value.indexOf('@') == value.lastIndexOf('@')) {
          tracer.currentSpan().tag(ATTR_SPEC_REF, value);
        }
      }
      chain.doFilter(request, response);
    };
  }
}
```

Ausgehende Aufrufe: Baggage wird von Micrometer Tracing über `traceparent`/`baggage`-Header fortgesetzt, sofern Observation auf dem Client aktiv ist (`RestClient.Builder` als Bean bzw. `ObservationRegistry`).

Beim Erzeugen einer Spec-Referenz im Sender:

```java
try (BaggageInScope ignored = tracer.createBaggageInScope("sdlc.spec_ref", ref + "@" + version)) {
  // HTTP-Aufruf oder Event-Publish
}
```

Hinweis A-9: Der Collector redigiert Attributwerte mit `@` global. Das Baggage-Format `ref@version` enthält genau ein `@`. Entweder:

- im Collector die Redaction-Regel auf E-Mail-Muster verengen (`[^\\s]+@[^\\s]+\\.[^\\s]+`), oder
- das Span-Attribut als `ref` + separates `version`-Tag setzen und Baggage weiterhin `ref@version` nutzen.

Empfehlung für T3: Span-Attribut `sdlc.spec_ref` = vollständiger Baggage-Wert; Collector-Redaction in `sdlc-plattform/observability/otel-collector.yaml` auf E-Mail-ähnliche Muster begrenzen (nicht jedes `@`).

## 5. Datenschutz (A-9)

**Erlaubt** in Span-Attributen / Baggage: IDs, Versionen, Statuswerte, Zählwerte, kurze Referenzen.

**Verboten:** Prompt-Inhalte, Spec-Volltexte, personenbezogene Daten, Tokens, Passwörter.

Zusätzlich Collector-Schutz (AK-4): Werte länger als 256 Zeichen werden gekürzt/redigiert; verdächtige Muster mit `@` werden redigiert.

## 6. Integrationstest-Checkliste (für T3 je Dienst)

1. **Eingehender `traceparent`:** Request mit Header `traceparent: 00-<32hex>-<16hex>-01` → aktueller Span hat dieselbe `trace_id`.
2. **Ausgehender Client:** `RestClient`-Aufruf (WireMock) sendet denselben `traceparent` (gleiche Trace-ID).
3. **Baggage → Attribut:** Request mit `baggage: sdlc.spec_ref=demo@1.0.0` → Span-Tag `sdlc.spec_ref` gesetzt.
4. **Metriken:** `GET /actuator/prometheus` liefert HTTP-Latenz/JVM-Metriken.
5. **Logs:** Ein Logeintrag während des Requests enthält `traceId` aus dem Header.

Minimaler Testskizze (JUnit 5 + MockMvc / RestTestClient):

```java
@Test
void continuesTraceparent() throws Exception {
  String traceId = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  String spanId  = "bbbbbbbbbbbbbbbb";
  mockMvc.perform(get("/api/health")
      .header("traceparent", "00-" + traceId + "-" + spanId + "-01"))
    .andExpect(status().isOk());
  // Assertion über Tracer.currentTraceContext() in einem Filter/Interceptor-Test
  // oder über exportierte Spans mit InMemorySpanExporter / Observation-Testdouble
}
```

## 7. Lokaler Collector

Stack: `sdlc-plattform/observability/compose.yml`. OTLP-HTTP: `http://localhost:4318`. Siehe dortige README.
