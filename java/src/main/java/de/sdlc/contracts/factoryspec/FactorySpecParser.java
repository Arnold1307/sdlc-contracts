package de.sdlc.contracts.factoryspec;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Parser für factory-spec/v1. Prüfreihenfolge und Entscheidungen: docs/factory-spec-v1.md,
 * Abschnitte 3 und 9. Stimmt mit der Python-Referenz {@code sdlc_contracts.factory_spec} überein.
 */
public final class FactorySpecParser {

    static final String FORMAT = "factory-spec/v1";
    static final int MAX_BYTES = 200_000;

    private static final Pattern CHECKSUM = Pattern.compile("sha256:[0-9a-f]{64}");
    private static final Pattern VERSION = Pattern.compile("[0-9]+");
    private static final Pattern AK_HEADING = Pattern.compile("### AK-[0-9]+");
    /** DOTALL, damit `.` wie in Python jedes Zeichen außer dem Zeilenende umfasst. */
    private static final Pattern FIELD = Pattern.compile(
            "- \\*\\*(Gegeben|Wenn|Dann|Kritisch)\\*\\*\\s*(.*)", Pattern.DOTALL);

    private FactorySpecParser() {
    }

    /**
     * Parst eine factory-spec/v1-Datei. Liest {@code draft} und {@code approved} gleichermaßen;
     * die Freigabe prüft {@link FactorySpec#requireApproved()}.
     *
     * @throws FactorySpecException mit dem Fehlercode aus docs/factory-spec-v1.md, Abschnitt 5
     */
    public static FactorySpec parse(String text) {
        if (text.getBytes(StandardCharsets.UTF_8).length > MAX_BYTES) {
            throw new FactorySpecException(ErrorCode.TOO_LARGE, "mehr als " + MAX_BYTES + " Byte");
        }

        Checksums.Parts parts = Checksums.splitFrontmatter(Checksums.normalize(text));
        if (parts == null) {
            throw new FactorySpecException(ErrorCode.MISSING_FRONTMATTER);
        }
        String body = parts.body();
        Map<String, String> fields = frontmatterFields(parts.block());

        String format = fields.getOrDefault("format", "");
        if (format.isEmpty()) {
            throw new FactorySpecException(ErrorCode.MISSING_FIELD, "format");
        }
        if (!format.equals(FORMAT)) {
            throw new FactorySpecException(ErrorCode.UNSUPPORTED_FORMAT, format);
        }

        for (String key : List.of("ref", "title")) {
            if (fields.getOrDefault(key, "").isEmpty()) {
                throw new FactorySpecException(ErrorCode.MISSING_FIELD, key);
            }
        }
        int version = parseVersion(fields.getOrDefault("version", ""));
        String state = fields.getOrDefault("state", "");
        if (!state.equals("draft") && !state.equals("approved")) {
            throw new FactorySpecException(ErrorCode.MISSING_FIELD, "state");
        }

        String checksum = fields.getOrDefault("checksum", "");
        if (checksum.isEmpty()) {
            throw new FactorySpecException(ErrorCode.MISSING_CHECKSUM);
        }
        if (!CHECKSUM.matcher(checksum).matches()) {
            throw new FactorySpecException(ErrorCode.MALFORMED_CHECKSUM);
        }
        if (!Checksums.digestOfBody(body).equals(checksum)) {
            throw new FactorySpecException(ErrorCode.CHECKSUM_MISMATCH);
        }

        Map<String, List<String>> sections = sections(body);

        String goal = sectionText(sections, "Ziel");
        if (goal == null || goal.isEmpty()) {
            throw new FactorySpecException(ErrorCode.MISSING_GOAL);
        }

        List<AcceptanceCriterion> criteria = criteria(sections.getOrDefault("Akzeptanzkriterien", List.of()));

        List<String> nonGoals = new ArrayList<>();
        for (String line : sections.getOrDefault("Nicht-Ziele", List.of())) {
            String stripped = trim(line);
            if (stripped.startsWith("- ")) {
                String item = trim(stripped.substring(2));
                if (!item.isEmpty()) {
                    nonGoals.add(item);
                }
            }
        }

        String background = sections.containsKey("Hintergrund") ? sectionText(sections, "Hintergrund") : null;

        return new FactorySpec(
                format,
                fields.get("ref"),
                fields.get("title"),
                version,
                state,
                checksum,
                goal,
                nonGoals,
                criteria,
                background);
    }

    /** Ganzzahl ≥ 1; Werte oberhalb des int-Bereichs gelten als ungültig (siehe Bericht). */
    private static int parseVersion(String raw) {
        if (!VERSION.matcher(raw).matches()) {
            throw new FactorySpecException(ErrorCode.MISSING_FIELD, "version");
        }
        final int value;
        try {
            value = Integer.parseInt(raw);
        } catch (NumberFormatException e) {
            throw new FactorySpecException(ErrorCode.MISSING_FIELD, "version");
        }
        if (value < 1) {
            throw new FactorySpecException(ErrorCode.MISSING_FIELD, "version");
        }
        return value;
    }

    /** Erster Eintrag gewinnt (Entscheidung 3). */
    private static Map<String, String> frontmatterFields(String block) {
        Map<String, String> fields = new HashMap<>();
        for (String line : block.split("\n", -1)) {
            int colon = line.indexOf(':');
            if (colon < 0) {
                continue;
            }
            String key = trim(line.substring(0, colon));
            if (key.isEmpty() || fields.containsKey(key)) {
                continue;
            }
            fields.put(key, scalar(trim(line.substring(colon + 1))));
        }
        return fields;
    }

    private static String scalar(String raw) {
        if (raw.length() >= 2 && raw.charAt(0) == '\'' && raw.charAt(raw.length() - 1) == '\'') {
            return raw.substring(1, raw.length() - 1).replace("''", "'");
        }
        return raw;
    }

    /**
     * Abschnitte nach {@code ## }-Überschrift. Bei einer Dublette gewinnt der erste Abschnitt;
     * der Inhalt der Dublette wird verworfen (Entscheidung 3).
     */
    private static Map<String, List<String>> sections(String body) {
        Map<String, List<String>> sections = new HashMap<>();
        List<String> current = null;
        for (String line : body.split("\n", -1)) {
            if (line.startsWith("## ")) {
                String name = trim(line.substring(3));
                if (sections.containsKey(name)) {
                    current = null;
                } else {
                    current = new ArrayList<>();
                    sections.put(name, current);
                }
            } else if (current != null) {
                current.add(line);
            }
        }
        return sections;
    }

    /** Getrimmter Rohtext eines Abschnitts; {@code null}, wenn der Abschnitt fehlt. */
    private static String sectionText(Map<String, List<String>> sections, String name) {
        List<String> lines = sections.get(name);
        if (lines == null) {
            return null;
        }
        return trim(String.join("\n", lines));
    }

    private static List<AcceptanceCriterion> criteria(List<String> lines) {
        List<Block> blocks = new ArrayList<>();
        Map<String, String> current = null;
        for (String line : lines) {
            String stripped = trim(line);
            if (AK_HEADING.matcher(stripped).matches()) {
                current = new HashMap<>();
                blocks.add(new Block(stripped.substring(4), current));
                continue;
            }
            if (current == null) {
                continue;
            }
            Matcher match = FIELD.matcher(stripped);
            if (match.matches() && !current.containsKey(match.group(1))) {
                current.put(match.group(1), trim(match.group(2)));
            }
        }

        if (blocks.isEmpty()) {
            throw new FactorySpecException(ErrorCode.MISSING_CRITERIA);
        }

        // Entscheidung 5: erst alle IDs prüfen, dann die Vollständigkeit.
        Set<String> seen = new HashSet<>();
        for (Block block : blocks) {
            if (!seen.add(block.id())) {
                throw new FactorySpecException(ErrorCode.DUPLICATE_CRITERION, block.id());
            }
        }

        List<AcceptanceCriterion> result = new ArrayList<>();
        for (Block block : blocks) {
            Map<String, String> f = block.fields();
            if (isEmpty(f.get("Gegeben")) || isEmpty(f.get("Wenn")) || isEmpty(f.get("Dann"))) {
                throw new FactorySpecException(ErrorCode.INCOMPLETE_CRITERION, block.id());
            }
            // Entscheidung 4: nur exakt "ja" ist kritisch.
            result.add(new AcceptanceCriterion(
                    block.id(), f.get("Gegeben"), f.get("Wenn"), f.get("Dann"), "ja".equals(f.get("Kritisch"))));
        }
        return result;
    }

    private static boolean isEmpty(String value) {
        return value == null || value.isEmpty();
    }

    /**
     * Entfernt Leerraum an beiden Rändern wie Python {@code str.strip()}:
     * Java-Whitespace und Trennzeichen (u. a. NBSP).
     */
    static String trim(String s) {
        int start = 0;
        int end = s.length();
        while (start < end && isStrippable(s.charAt(start))) {
            start++;
        }
        while (end > start && isStrippable(s.charAt(end - 1))) {
            end--;
        }
        return s.substring(start, end);
    }

    private static boolean isStrippable(char c) {
        return Character.isWhitespace(c) || Character.isSpaceChar(c);
    }

    private record Block(String id, Map<String, String> fields) {
    }
}
