package de.sdlc.contracts.factoryspec;

/** Feste Fehlercodes von factory-spec/v1 (docs/factory-spec-v1.md, Abschnitt 5). Der Name ist der Code. */
public enum ErrorCode {
    MISSING_FRONTMATTER,
    UNSUPPORTED_FORMAT,
    MISSING_FIELD,
    MISSING_CHECKSUM,
    MALFORMED_CHECKSUM,
    CHECKSUM_MISMATCH,
    MISSING_GOAL,
    MISSING_CRITERIA,
    DUPLICATE_CRITERION,
    INCOMPLETE_CRITERION,
    TOO_LARGE,
    NOT_APPROVED,
    TICKET_PLAN_INVALID
}
