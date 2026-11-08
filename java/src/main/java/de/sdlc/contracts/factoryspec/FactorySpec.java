package de.sdlc.contracts.factoryspec;

import java.util.List;

/**
 * Geparste factory-spec/v1-Datei im kanonischen Modell (schemas/factory-spec-v1.schema.json).
 * {@code background} ist {@code null}, wenn der Abschnitt fehlt.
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
        String background) {

    public FactorySpec {
        nonGoals = List.copyOf(nonGoals);
        acceptanceCriteria = List.copyOf(acceptanceCriteria);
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
