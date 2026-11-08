package de.sdlc.contracts.events;

import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertThrows;

class SdlcEventTest {

    private static SdlcEvent event(String traceId, String eventType) {
        return new SdlcEvent(
                UUID.fromString("3f2504e0-4f89-41d3-9a0c-0305e82c3301"),
                eventType,
                Instant.parse("2026-11-08T09:30:00Z"),
                traceId,
                new SdlcEvent.Source("speclab", "speclab-prod-1"),
                null,
                Map.of());
    }

    @Test
    void validTraceIdIsAccepted() {
        event("4bf92f3577b34da6a3ce929d0e0e4736", "spec.approved");
    }

    @Test
    void traceIdWithUppercaseIsRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> event("4BF92F3577B34DA6A3CE929D0E0E4736", "spec.approved"));
    }

    @Test
    void traceIdWithWrongLengthIsRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> event("4bf92f3577b34da6a3ce929d0e0e47", "spec.approved"));
    }

    @Test
    void eventTypeMustBeDotted() {
        assertThrows(IllegalArgumentException.class,
                () -> event("4bf92f3577b34da6a3ce929d0e0e4736", "approved"));
    }
}
