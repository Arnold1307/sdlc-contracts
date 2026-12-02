package de.sdlc.contracts.factoryspec;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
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
    private static final Pattern TP_HEADING = Pattern.compile("### TP-[0-9]+");
    private static final Pattern AK_ID = Pattern.compile("AK-[0-9]+");
    private static final Pattern TP_ID = Pattern.compile("TP-[0-9]+");
    private static final Pattern ADR_ID = Pattern.compile("\\bADR-[0-9]+\\b");
    private static final Pattern SEPARATOR_CELL = Pattern.compile(":?-{2,}:?");
    /** DOTALL, damit `.` wie in Python jedes Zeichen außer dem Zeilenende umfasst. */
    private static final Pattern FIELD = Pattern.compile(
            "- \\*\\*(Gegeben|Wenn|Dann|Kritisch)\\*\\*\\s*(.*)", Pattern.DOTALL);
    private static final Pattern TP_FIELD = Pattern.compile(
            "- \\*\\*(Titel|Requirement|Aktion|Szenarien|Blockiert durch|Ticket)\\*\\*\\s*(.*)",
            Pattern.DOTALL);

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

        Set<String> criterionIds = new HashSet<>();
        for (AcceptanceCriterion criterion : criteria) {
            criterionIds.add(criterion.id());
        }
        List<TicketPlanItem> ticketPlan = ticketPlan(
                sections.getOrDefault("Ticket-Plan", List.of()), criterionIds);

        DesignSection design = sections.containsKey("Design")
                ? designSection(sections.get("Design"))
                : null;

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
                background,
                ticketPlan,
                design);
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
     * Parst {@code ## Ticket-Plan}. Fehlt der Abschnitt oder ist er leer → leere Liste.
     * Ungültige Pläne → {@link ErrorCode#TICKET_PLAN_INVALID}.
     */
    private static List<TicketPlanItem> ticketPlan(List<String> lines, Set<String> criterionIds) {
        List<Block> blocks = new ArrayList<>();
        Map<String, String> current = null;
        for (String line : lines) {
            String stripped = trim(line);
            if (TP_HEADING.matcher(stripped).matches()) {
                current = new HashMap<>();
                blocks.add(new Block(stripped.substring(4), current));
                continue;
            }
            if (current == null) {
                continue;
            }
            Matcher match = TP_FIELD.matcher(stripped);
            if (match.matches() && !current.containsKey(match.group(1))) {
                current.put(match.group(1), trim(match.group(2)));
            }
        }

        if (blocks.isEmpty()) {
            return List.of();
        }

        Set<String> seen = new HashSet<>();
        for (Block block : blocks) {
            if (!seen.add(block.id())) {
                throw new FactorySpecException(ErrorCode.TICKET_PLAN_INVALID, block.id());
            }
        }

        Map<String, List<String>> blockedByById = new LinkedHashMap<>();
        List<TicketPlanItem> result = new ArrayList<>();
        for (Block block : blocks) {
            Map<String, String> f = block.fields();
            String title = f.get("Titel");
            String requirement = f.get("Requirement");
            String action = f.get("Aktion");
            if (isEmpty(title) || isEmpty(requirement) || isEmpty(action)) {
                throw new FactorySpecException(ErrorCode.TICKET_PLAN_INVALID, block.id());
            }
            if (!action.equals("create") && !action.equals("link")) {
                throw new FactorySpecException(ErrorCode.TICKET_PLAN_INVALID, block.id());
            }

            List<String> scenarios = splitIds(f.get("Szenarien"));
            for (String scenario : scenarios) {
                if (!AK_ID.matcher(scenario).matches() || !criterionIds.contains(scenario)) {
                    throw new FactorySpecException(ErrorCode.TICKET_PLAN_INVALID, scenario);
                }
            }

            List<String> blockedBy = splitIds(f.get("Blockiert durch"));
            for (String blocker : blockedBy) {
                if (!TP_ID.matcher(blocker).matches()
                        || blocker.equals(block.id())
                        || !seen.contains(blocker)) {
                    throw new FactorySpecException(ErrorCode.TICKET_PLAN_INVALID, blocker);
                }
            }
            blockedByById.put(block.id(), blockedBy);

            String ticket = f.get("Ticket");
            result.add(new TicketPlanItem(
                    block.id(),
                    title,
                    requirement,
                    action,
                    scenarios,
                    blockedBy,
                    ticket == null ? "" : ticket));
        }

        detectCycles(blockedByById);
        return result;
    }

    /** Parst optionalen Abschnitt {@code ## Design} (WS-20 A-1). */
    private static DesignSection designSection(List<String> lines) {
        List<String> adrs = new ArrayList<>();
        Set<String> seenAdrs = new HashSet<>();
        List<String> interfaces = new ArrayList<>();
        List<DesignRisk> risks = new ArrayList<>();
        String sub = null;
        for (String line : lines) {
            String stripped = trim(line);
            if (stripped.startsWith("### ")) {
                sub = trim(stripped.substring(4));
                continue;
            }
            if (sub == null || stripped.isEmpty()) {
                continue;
            }
            if ("ADRs".equals(sub)) {
                if (stripped.startsWith("- ")) {
                    Matcher m = ADR_ID.matcher(stripped);
                    while (m.find()) {
                        String id = m.group();
                        if (seenAdrs.add(id)) {
                            adrs.add(id);
                        }
                    }
                }
            } else if ("Schnittstellen".equals(sub)) {
                if (stripped.startsWith("- ")) {
                    String item = trim(stripped.substring(2));
                    if (!item.isEmpty()) {
                        interfaces.add(item);
                    }
                }
            } else if ("Risiken".equals(sub) && stripped.startsWith("|")) {
                List<String> cells = parseTableCells(stripped);
                if (cells.size() >= 4 && !isSeparatorRow(cells) && !isRiskHeader(cells)) {
                    String threat = cells.get(0);
                    String impact = cells.get(1);
                    String mitigation = cells.get(2);
                    String owner = cells.get(3);
                    if (!threat.isEmpty() && !impact.isEmpty() && !mitigation.isEmpty() && !owner.isEmpty()) {
                        risks.add(new DesignRisk(threat, impact, mitigation, owner));
                    }
                }
            }
        }
        return new DesignSection(adrs, interfaces, risks);
    }

    private static List<String> parseTableCells(String line) {
        String inner = line;
        if (inner.startsWith("|")) {
            inner = inner.substring(1);
        }
        if (inner.endsWith("|")) {
            inner = inner.substring(0, inner.length() - 1);
        }
        String[] raw = inner.split("\\|", -1);
        List<String> cells = new ArrayList<>(raw.length);
        for (String part : raw) {
            cells.add(trim(part));
        }
        return cells;
    }

    private static boolean isSeparatorRow(List<String> cells) {
        for (String cell : cells) {
            if (!cell.isEmpty() && !SEPARATOR_CELL.matcher(cell).matches()) {
                return false;
            }
        }
        return true;
    }

    private static boolean isRiskHeader(List<String> cells) {
        String first = cells.get(0).toLowerCase(java.util.Locale.ROOT);
        return "bedrohung".equals(first) || "threat".equals(first);
    }

    private static List<String> splitIds(String raw) {
        if (raw == null || raw.isEmpty()) {
            return List.of();
        }
        List<String> ids = new ArrayList<>();
        for (String part : raw.split(",")) {
            String id = trim(part);
            if (!id.isEmpty()) {
                ids.add(id);
            }
        }
        return ids;
    }

    /** DFS auf Blockier-Kanten; Zyklus → {@link ErrorCode#TICKET_PLAN_INVALID}. */
    private static void detectCycles(Map<String, List<String>> blockedByById) {
        Set<String> visiting = new HashSet<>();
        Set<String> visited = new HashSet<>();
        for (String id : blockedByById.keySet()) {
            if (cycleFrom(id, blockedByById, visiting, visited)) {
                throw new FactorySpecException(ErrorCode.TICKET_PLAN_INVALID, id);
            }
        }
    }

    private static boolean cycleFrom(
            String id,
            Map<String, List<String>> blockedByById,
            Set<String> visiting,
            Set<String> visited) {
        if (visited.contains(id)) {
            return false;
        }
        if (!visiting.add(id)) {
            return true;
        }
        for (String blocker : blockedByById.getOrDefault(id, List.of())) {
            if (cycleFrom(blocker, blockedByById, visiting, visited)) {
                return true;
            }
        }
        visiting.remove(id);
        visited.add(id);
        return false;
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
