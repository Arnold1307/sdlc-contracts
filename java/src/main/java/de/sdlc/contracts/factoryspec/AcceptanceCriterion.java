package de.sdlc.contracts.factoryspec;

/** Ein Akzeptanzkriterium (`### AK-<n>`) in der Reihenfolge der Datei. */
public record AcceptanceCriterion(String id, String given, String when, String then, boolean critical) {
}
