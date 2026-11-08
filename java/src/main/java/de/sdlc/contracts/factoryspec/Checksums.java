package de.sdlc.contracts.factoryspec;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

/** Normalisierung und Prüfsumme nach factory-spec/v1, Abschnitt 2. */
public final class Checksums {

    private static final String OPEN = "---\n";
    private static final String CLOSE = "\n---\n";

    private Checksums() {
    }

    /**
     * Prüfsumme einer vollständigen factory-spec/v1-Datei: {@code sha256:} plus 64 Kleinbuchstaben-Hex
     * über die UTF-8-Bytes des Körpers nach der schließenden {@code ---}-Zeile.
     *
     * @throws IllegalArgumentException wenn die Datei kein Frontmatter hat
     */
    public static String bodyChecksum(String markdown) {
        Parts parts = splitFrontmatter(normalize(markdown));
        if (parts == null) {
            throw new IllegalArgumentException("kein Frontmatter gefunden");
        }
        return digestOfBody(parts.body());
    }

    /** Entfernt ein führendes BOM und wandelt {@code \r\n} und {@code \r} in {@code \n} um. */
    static String normalize(String text) {
        String withoutBom = text.startsWith("﻿") ? text.substring(1) : text;
        return withoutBom.replace("\r\n", "\n").replace("\r", "\n");
    }

    /** Trennt einen normalisierten Text in Frontmatter-Block und Körper; {@code null} ohne Frontmatter. */
    static Parts splitFrontmatter(String normalized) {
        if (!normalized.startsWith(OPEN)) {
            return null;
        }
        int close = normalized.indexOf(CLOSE, OPEN.length() - 1);
        if (close == -1) {
            return null;
        }
        return new Parts(normalized.substring(OPEN.length(), close), normalized.substring(close + CLOSE.length()));
    }

    public static String digestOfBody(String body) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(body.getBytes(StandardCharsets.UTF_8));
            return "sha256:" + HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 ist im JDK nicht verfügbar", e);
        }
    }

    /**
     * Versiegelt eine Markdown-Spezifikation, indem die Prüfsumme des Körpers
     * berechnet und im Frontmatter als {@code checksum: ...} eingetragen wird.
     */
    public static String seal(String markdown) {
        String normalized = normalize(markdown);
        Parts parts = splitFrontmatter(normalized);
        if (parts == null) {
            throw new IllegalArgumentException("kein Frontmatter gefunden");
        }
        String digest = digestOfBody(parts.body());
        String block = parts.block();
        if (block.matches("(?s).*\\bchecksum:\\s*.*")) {
            block = block.replaceAll("(?m)^checksum:.*$", "checksum: " + digest);
        } else {
            block = block + "\nchecksum: " + digest;
        }
        return OPEN + block + CLOSE + parts.body();
    }

    record Parts(String block, String body) {
    }
}
