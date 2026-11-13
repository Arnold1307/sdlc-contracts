package de.sdlc.outbox;

/** Versand eines sdlc-event/v1-Umschlags an den Empfänger (z. B. POST /api/v1/events). */
@FunctionalInterface
public interface EventSender {
    SendResult send(String payload);
}
