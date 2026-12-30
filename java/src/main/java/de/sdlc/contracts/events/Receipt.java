package de.sdlc.contracts.events;

import java.time.Instant;
import java.util.UUID;

/**
 * Empfangsbestätigung nach sdlc-receipt/v1. {@code reason} ist bei {@link ReceiptStatus#REJECTED} Pflicht.
 */
public record Receipt(UUID eventId, String receiver, ReceiptStatus status, String reason, Instant receivedAt) {

    public Receipt {
        if (eventId == null) {
            throw new IllegalArgumentException("eventId fehlt");
        }
        if (receiver == null || receiver.isEmpty()) {
            throw new IllegalArgumentException("receiver fehlt");
        }
        if (status == null) {
            throw new IllegalArgumentException("status fehlt");
        }
        if (receivedAt == null) {
            throw new IllegalArgumentException("receivedAt fehlt");
        }
        if (status == ReceiptStatus.REJECTED && (reason == null || reason.isEmpty())) {
            throw new IllegalArgumentException("rejected braucht reason");
        }
        if (reason != null && reason.isEmpty()) {
            throw new IllegalArgumentException("reason darf nicht leer sein");
        }
    }

    public static Receipt accepted(UUID eventId, String receiver, Instant receivedAt) {
        return new Receipt(eventId, receiver, ReceiptStatus.ACCEPTED, null, receivedAt);
    }

    public static Receipt duplicate(UUID eventId, String receiver, Instant receivedAt) {
        return new Receipt(eventId, receiver, ReceiptStatus.DUPLICATE, null, receivedAt);
    }

    public static Receipt rejected(UUID eventId, String receiver, String reason, Instant receivedAt) {
        return new Receipt(eventId, receiver, ReceiptStatus.REJECTED, reason, receivedAt);
    }
}
