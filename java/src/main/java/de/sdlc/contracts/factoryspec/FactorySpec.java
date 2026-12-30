package de.sdlc.contracts.factoryspec;

import java.util.List;

/**
 * Geparste factory-spec/v1-Datei im kanonischen Modell (schemas/factory-spec-v1.schema.json).
 * {@code background} ist {@code null}, wenn der Abschnitt fehlt.
 * {@code ticketPlan} ist nie {@code null}; fehlt der Abschnitt, ist die Liste leer.
 * {@code design} ist {@code null}, wenn {@code ## Design} fehlt (abwärtskompatibel zu 2.0.0).
 */
public record FactorySpec(
        String format,
        String ref,
        String title,
        int version,
        String state,
        String checksum,
        String goal,
        List<String> nonGoals,
        List<AcceptanceCriterion> acceptanceCriteria,
        String background,
        List<TicketPlanItem> ticketPlan,
        DesignSection design) {

    public FactorySpec {
        nonGoals = List.copyOf(nonGoals);
        acceptanceCriteria = List.copyOf(acceptanceCriteria);
        ticketPlan = List.copyOf(ticketPlan);
    }

    /** Abwärtskompatibler Konstruktor ohne {@code ## Design} (v2.0.0). */
    public FactorySpec(
            String format,
            String ref,
            String title,
            int version,
            String state,
            String checksum,
            String goal,
            List<String> nonGoals,
            List<AcceptanceCriterion> acceptanceCriteria,
            String background,
            List<TicketPlanItem> ticketPlan) {
        this(format, ref, title, version, state, checksum, goal, nonGoals,
                acceptanceCriteria, background, ticketPlan, null);
    }

    /** Gibt die Spec zurück, wenn sie freigegeben ist; sonst {@link ErrorCode#NOT_APPROVED}. */
    public FactorySpec requireApproved() {
        if (!"approved".equals(state)) {
            throw new FactorySpecException(ErrorCode.NOT_APPROVED,
                    "Spec " + ref + " hat den Status " + state);
        }
        return this;
    }
}
