package de.sdlc.outbox;

import java.time.Instant;
import java.util.Objects;
import java.util.UUID;

/**
 * Ein wartender Umschlag. {@code eventId} ist der Idempotenzschlüssel (sdlc-event/v1),
 * {@code payload} der kanonische JSON-Text, {@code nextAttemptAt} der früheste Zeitpunkt für den nächsten Versand.
 */
public record OutboxEntry(UUID eventId, String payload, Instant nextAttemptAt, int attempts, boolean deadLetter) {

    public OutboxEntry {
        Objects.requireNonNull(eventId, "eventId fehlt");
        Objects.requireNonNull(payload, "payload fehlt");
        Objects.requireNonNull(nextAttemptAt, "nextAttemptAt fehlt");
        if (attempts < 0) {
            throw new IllegalArgumentException("attempts < 0");
        }
    }

    /** Neuer Eintrag, sofort fällig. */
    public OutboxEntry(UUID eventId, String payload, Instant now) {
        this(eventId, payload, now, 0, false);
    }
}
