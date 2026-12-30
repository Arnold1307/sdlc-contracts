package de.sdlc.contracts.events;

import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;

class ReceiptTest {

    private static final UUID EVENT_ID = UUID.fromString("3f2504e0-4f89-41d3-9a0c-0305e82c3301");
    private static final Instant NOW = Instant.parse("2026-11-08T09:30:01Z");

    @Test
    void acceptedHasNoReason() {
        Receipt r = Receipt.accepted(EVENT_ID, "actor", NOW);
        assertEquals(ReceiptStatus.ACCEPTED, r.status());
        assertNull(r.reason());
    }

    @Test
    void duplicateHasNoReason() {
        Receipt r = Receipt.duplicate(EVENT_ID, "actor", NOW);
        assertEquals(ReceiptStatus.DUPLICATE, r.status());
        assertNull(r.reason());
    }

    @Test
    void rejectedKeepsReason() {
        Receipt r = Receipt.rejected(EVENT_ID, "actor", "MISSING_CHECKSUM", NOW);
        assertEquals(ReceiptStatus.REJECTED, r.status());
        assertEquals("MISSING_CHECKSUM", r.reason());
    }

    @Test
    void rejectedWithoutReasonIsRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> Receipt.rejected(EVENT_ID, "actor", null, NOW));
    }

    @Test
    void rejectedWithEmptyReasonIsRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> Receipt.rejected(EVENT_ID, "actor", "", NOW));
    }

    @Test
    void wireValuesAreLowercase() {
        assertEquals("accepted", ReceiptStatus.ACCEPTED.wireValue());
        assertEquals("duplicate", ReceiptStatus.DUPLICATE.wireValue());
        assertEquals("rejected", ReceiptStatus.REJECTED.wireValue());
    }
}
