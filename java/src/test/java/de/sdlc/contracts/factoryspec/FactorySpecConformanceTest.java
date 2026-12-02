package de.sdlc.contracts.factoryspec;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;

import java.io.IOException;
import java.net.URISyntaxException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;

/** Konformität gegen die gemeinsamen Dateien unter fixtures/factory-spec/ (Spec A-7). */
class FactorySpecConformanceTest {

    private static final ObjectMapper JSON = new ObjectMapper();

    static Stream<Path> validFixtures() throws IOException, URISyntaxException {
        return markdownFixtures("valid");
    }

    static Stream<Path> invalidFixtures() throws IOException, URISyntaxException {
        return markdownFixtures("invalid");
    }

    @Test
    void fixtureSetIsComplete() throws Exception {
        assertEquals(8, markdownFixtures("valid").count());
        assertEquals(14, markdownFixtures("invalid").count());
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("validFixtures")
    void validFixtureParsesToExpected(Path md) throws IOException {
        String text = Files.readString(md, StandardCharsets.UTF_8);
        JsonNode expected = JSON.readTree(Files.readString(
                md.resolveSibling(baseName(md) + ".expected.json"), StandardCharsets.UTF_8));

        JsonNode actual = JSON.valueToTree(toCanonical(FactorySpecParser.parse(text)));

        assertEquals(expected, actual);
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("invalidFixtures")
    void invalidFixtureThrowsCode(Path md) throws IOException {
        String text = Files.readString(md, StandardCharsets.UTF_8);
        String expectedCode = Files.readString(
                md.resolveSibling(baseName(md) + ".error"), StandardCharsets.UTF_8).strip();

        FactorySpecException e = assertThrows(FactorySpecException.class, () -> FactorySpecParser.parse(text));

        assertEquals(expectedCode, e.code().name());
    }

    /** Kanonisches Modell mit Schlüsseln wie in schemas/factory-spec-v1.schema.json. */
    static Map<String, Object> toCanonical(FactorySpec spec) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("format", spec.format());
        out.put("ref", spec.ref());
        out.put("title", spec.title());
        out.put("version", spec.version());
        out.put("state", spec.state());
        out.put("checksum", spec.checksum());
        out.put("goal", spec.goal());
        out.put("non_goals", spec.nonGoals());
        out.put("acceptance_criteria", spec.acceptanceCriteria().stream().map(c -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", c.id());
            m.put("given", c.given());
            m.put("when", c.when());
            m.put("then", c.then());
            m.put("critical", c.critical());
            return m;
        }).toList());
        out.put("background", spec.background());
        out.put("ticket_plan", spec.ticketPlan().stream().map(item -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", item.id());
            m.put("title", item.title());
            m.put("requirement", item.requirement());
            m.put("action", item.action());
            m.put("scenarios", item.scenarios());
            m.put("blocked_by", item.blockedBy());
            m.put("ticket", item.ticket());
            return m;
        }).toList());
        if (spec.design() != null) {
            Map<String, Object> designMap = new LinkedHashMap<>();
            designMap.put("adrs", spec.design().adrs());
            designMap.put("interfaces", spec.design().interfaces());
            designMap.put("risks", spec.design().risks().stream().map(r -> {
                Map<String, Object> rm = new LinkedHashMap<>();
                rm.put("threat", r.threat());
                rm.put("impact", r.impact());
                rm.put("mitigation", r.mitigation());
                rm.put("owner", r.owner());
                return rm;
            }).toList());
            out.put("design", designMap);
        }
        return out;
    }

    /** Liest eine Fixture-Datei als UTF-8 (BOM bleibt erhalten; der Parser entfernt ihn). */
    static String readFixture(String sub, String name) throws IOException, URISyntaxException {
        return Files.readString(fixtureDir(sub).resolve(name), StandardCharsets.UTF_8);
    }

    private static Stream<Path> markdownFixtures(String sub) throws IOException, URISyntaxException {
        List<Path> files;
        try (Stream<Path> list = Files.list(fixtureDir(sub))) {
            files = list.filter(p -> p.getFileName().toString().endsWith(".md")).sorted().toList();
        }
        return files.stream();
    }

    private static Path fixtureDir(String sub) throws URISyntaxException {
        URL url = FactorySpecConformanceTest.class.getResource("/factory-spec/" + sub);
        assertNotNull(url, "Fixtures fehlen auf dem Klassenpfad: factory-spec/" + sub);
        return Paths.get(url.toURI());
    }

    private static String baseName(Path md) {
        String name = md.getFileName().toString();
        return name.substring(0, name.length() - ".md".length());
    }
}
