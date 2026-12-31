package de.sdlc.outbox;

import java.util.UUID;

/** Typed result returned after the transport adapter validates an sdlc-receipt/v1 response. */
public record DeliveryResult(SendResult status, UUID receiptEventId) {
    public DeliveryResult {
        if (status == null) {
            throw new IllegalArgumentException("status fehlt");
        }
        if ((status == SendResult.ACCEPTED || status == SendResult.DUPLICATE || status == SendResult.REJECTED)
                && receiptEventId == null) {
            throw new IllegalArgumentException("Ein Receipt-Status benoetigt die event_id des Empfaenger-Receipts");
        }
    }

    public static DeliveryResult retry() {
        return new DeliveryResult(SendResult.RETRY, null);
    }

    public static DeliveryResult invalidReceipt(UUID reportedEventId) {
        return new DeliveryResult(SendResult.INVALID_RECEIPT, reportedEventId);
    }
}
