package de.sdlc.contracts.factoryspec;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;

class FactorySpecEdgeTest {

    private static final String HEADER =
            "format: factory-spec/v1\nref: 'SPEC-1'\ntitle: 'T'\nversion: 1\nstate: approved\n";
    private static final String GOAL = "## Ziel\n\nZiel.\n";
    private static final String CRIT =
            "## Akzeptanzkriterien\n\n### AK-1\n\n- **Gegeben** g\n- **Wenn** w\n- **Dann** d\n";

    // --- Größe, BOM, Zeilenenden, Freigabe ---

    @Test
    void tooLarge() {
        FactorySpecException e = assertThrows(FactorySpecException.class,
                () -> FactorySpecParser.parse("x".repeat(200_001)));
        assertEquals(ErrorCode.TOO_LARGE, e.code());
    }

    @Test
    void sizeLimitCountsUtf8Bytes() {
        // 100 001 Zeichen, aber 200 002 Byte in UTF-8
        FactorySpecException e = assertThrows(FactorySpecException.class,
                () -> FactorySpecParser.parse("ä".repeat(100_001)));
        assertEquals(ErrorCode.TOO_LARGE, e.code());
    }

    @Test
    void exactly200000BytesIsNotTooLarge() {
        FactorySpecException e = assertThrows(FactorySpecException.class,
                () -> FactorySpecParser.parse("x".repeat(200_000)));
        assertEquals(ErrorCode.MISSING_FRONTMATTER, e.code());
    }

    @Test
    void bomIsIgnored() throws Exception {
        String text = FactorySpecConformanceTest.readFixture("valid", "speclab-export-minimal.md");
        assertEquals(FactorySpecParser.parse(text), FactorySpecParser.parse("﻿" + text));
    }

    @Test
    void crlfAndCrHashLikeLf() throws Exception {
        String lf = FactorySpecConformanceTest.readFixture("valid", "speclab-export-minimal.md")
                .replace("\r\n", "\n");
        FactorySpec expected = FactorySpecParser.parse(lf);
        assertEquals(expected, FactorySpecParser.parse(lf.replace("\n", "\r\n")));
        assertEquals(expected, FactorySpecParser.parse(lf.replace("\n", "\r")));
    }

    @Test
    void bodyChecksumMatchesParsedChecksum() throws Exception {
        String text = FactorySpecConformanceTest.readFixture("valid", "umlaute.md");
        assertEquals(FactorySpecParser.parse(text).checksum(), Checksums.bodyChecksum(text));
    }

    @Test
    void requireApprovedRejectsDraft() throws Exception {
        String text = FactorySpecConformanceTest.readFixture("valid", "draft-state.md");
        FactorySpec draft = FactorySpecParser.parse(text);
        FactorySpecException e = assertThrows(FactorySpecException.class, draft::requireApproved);
        assertEquals(ErrorCode.NOT_APPROVED, e.code());
    }

    @Test
    void requireApprovedReturnsApprovedSpec() throws Exception {
        FactorySpec spec = FactorySpecParser.parse(
                FactorySpecConformanceTest.readFixture("valid", "speclab-export-minimal.md"));
        assertSame(spec, spec.requireApproved());
    }

    // --- Entscheidungen aus docs/factory-spec-v1.md, Abschnitt 9 ---

    @Test
    void versionAboveIntRangeIsMissingField() {
        String header = "format: factory-spec/v1\nref: 'SPEC-1'\ntitle: 'T'\nversion: 2147483648\nstate: approved\n";
        assertEquals(ErrorCode.MISSING_FIELD, codeOf(doc(header, GOAL + CRIT)));
    }

    @Test
    void versionIntMaxIsAccepted() {
        String header = "format: factory-spec/v1\nref: 'SPEC-1'\ntitle: 'T'\nversion: 2147483647\nstate: approved\n";
        assertEquals(Integer.MAX_VALUE, parse(doc(header, GOAL + CRIT)).version());
    }

    @Test
    void versionZeroIsMissingField() {
        String header = "format: factory-spec/v1\nref: 'SPEC-1'\ntitle: 'T'\nversion: 0\nstate: approved\n";
        assertEquals(ErrorCode.MISSING_FIELD, codeOf(doc(header, GOAL + CRIT)));
    }

    @Test
    void emptyChecksumCountsAsMissing() {
        assertEquals(ErrorCode.MISSING_CHECKSUM, codeOf(doc(HEADER, "checksum:", GOAL + CRIT)));
        assertEquals(ErrorCode.MISSING_CHECKSUM, codeOf(doc(HEADER, "checksum:   ", GOAL + CRIT)));
    }

    @Test
    void emptyBackgroundSectionIsEmptyString() {
        FactorySpec spec = parse(valid(GOAL + CRIT + "\n## Hintergrund\n\n"));
        assertEquals("", spec.background());
    }

    @Test
    void missingBackgroundSectionIsNull() {
        assertNull(parse(valid(GOAL + CRIT)).background());
    }

    @Test
    void duplicateFrontmatterKeyFirstWins() {
        assertEquals("SPEC-1", parse(doc(HEADER + "ref: 'ZWEIT'\n", GOAL + CRIT)).ref());
    }

    @Test
    void firstFrontmatterValueWinsEvenIfEmpty() {
        String header = "format: factory-spec/v1\nref:\ntitle: 'T'\nversion: 1\nstate: approved\nref: 'SPEC-1'\n";
        assertEquals(ErrorCode.MISSING_FIELD, codeOf(doc(header, GOAL + CRIT)));
    }

    @Test
    void duplicateSectionFirstWins() {
        String body = "## Ziel\n\nErstes\n\n## Ziel\n\nZweites\n\n" + CRIT;
        assertEquals("Erstes", parse(valid(body)).goal());
    }

    @Test
    void duplicateGegebenLineFirstWins() {
        String body = GOAL + "## Akzeptanzkriterien\n\n### AK-1\n\n- **Gegeben** erst\n- **Gegeben** zweit\n"
                + "- **Wenn** w\n- **Dann** d\n";
        assertEquals("erst", parse(valid(body)).acceptanceCriteria().get(0).given());
    }

    @ParameterizedTest(name = "Kritisch {0} -> {1}")
    @CsvSource({"ja,true", "'ja ',true", "Ja,false", "JA,false", "yes,false"})
    void kritischOnlyExactJa(String value, boolean critical) {
        String body = GOAL + CRIT.replace("- **Dann** d\n", "- **Dann** d\n- **Kritisch** " + value + "\n");
        assertEquals(critical, parse(valid(body)).acceptanceCriteria().get(0).critical());
    }

    @Test
    void duplicateIdIsCheckedBeforeIncomplete() {
        String body = GOAL + "## Akzeptanzkriterien\n\n### AK-1\n\n- **Gegeben** g\n\n"
                + "### AK-1\n\n- **Gegeben** g\n- **Wenn** w\n- **Dann** d\n";
        assertEquals(ErrorCode.DUPLICATE_CRITERION, codeOf(valid(body)));
    }

    @Test
    void backwardsCompatible11ArgConstructorLeavesDesignNull() throws Exception {
        FactorySpec parsed = FactorySpecParser.parse(
                FactorySpecConformanceTest.readFixture("valid", "speclab-export-minimal.md"));
        FactorySpec legacy = new FactorySpec(
                parsed.format(), parsed.ref(), parsed.title(), parsed.version(), parsed.state(),
                parsed.checksum(), parsed.goal(), parsed.nonGoals(), parsed.acceptanceCriteria(),
                parsed.background(), parsed.ticketPlan());
        assertNull(legacy.design());
    }

    @Test
    void emptyDesignSectionProducesEmptyLists() {
        String body = GOAL + CRIT + "\n## Design\n\n";
        DesignSection design = parse(valid(body)).design();
        assertEquals(0, design.adrs().size());
        assertEquals(0, design.interfaces().size());
        assertEquals(0, design.risks().size());
    }

    // --- Hilfsfunktionen ---

    /** Baut eine Datei mit korrekter Prüfsumme über den gegebenen Körper. */
    private static String valid(String body) {
        return doc(HEADER, "checksum: " + sha256(body), body);
    }

    /** Baut eine Datei; `header` steht vor der Checksum-Zeile, `checksumLine` ist die komplette Zeile. */
    private static String doc(String header, String checksumLine, String body) {
        return "---\n" + header + checksumLine + "\n---\n" + body;
    }

    private static String doc(String header, String body) {
        return doc(header, "checksum: " + sha256(body), body);
    }

    private static FactorySpec parse(String text) {
        return FactorySpecParser.parse(text);
    }

    private static ErrorCode codeOf(String text) {
        return assertThrows(FactorySpecException.class, () -> FactorySpecParser.parse(text)).code();
    }

    private static String sha256(String body) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(body.getBytes(StandardCharsets.UTF_8));
            return "sha256:" + HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
