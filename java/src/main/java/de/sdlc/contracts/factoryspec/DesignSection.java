package de.sdlc.contracts.factoryspec;

import java.util.List;

/**
 * Optionaler Abschnitt {@code ## Design} in factory-spec/v1 (WS-20 A-1).
 */
public record DesignSection(
        List<String> adrs,
        List<String> interfaces,
        List<DesignRisk> risks) {

    public DesignSection {
        adrs = List.copyOf(adrs);
        interfaces = List.copyOf(interfaces);
        risks = List.copyOf(risks);
    }
}
