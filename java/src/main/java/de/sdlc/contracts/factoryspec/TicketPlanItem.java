package de.sdlc.contracts.factoryspec;

import java.util.List;

/** Eine Position (`### TP-<n>`) unter `## Ticket-Plan` in der Reihenfolge der Datei. */
public record TicketPlanItem(
        String id,
        String title,
        String requirement,
        String action,
        List<String> scenarios,
        List<String> blockedBy,
        String ticket) {

    public TicketPlanItem {
        scenarios = List.copyOf(scenarios);
        blockedBy = List.copyOf(blockedBy);
    }
}
