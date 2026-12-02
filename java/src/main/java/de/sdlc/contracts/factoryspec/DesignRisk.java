package de.sdlc.contracts.factoryspec;

/**
 * Ein Risikoeintrag (STRIDE light) aus {@code ## Design / ### Risiken} (WS-20 A-1).
 */
public record DesignRisk(
        String threat,
        String impact,
        String mitigation,
        String owner) {
}
