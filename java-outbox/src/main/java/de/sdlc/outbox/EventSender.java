package de.sdlc.outbox;

import java.util.UUID;

/** Versand eines sdlc-event/v1-Umschlags an den Empfänger (z. B. POST /api/v1/events). */
@FunctionalInterface
public interface EventSender {
    /** HTTP 2xx alone is not delivery success: return only a validated receipt status and event_id. */
    DeliveryResult send(UUID expectedEventId, String payload);
}
