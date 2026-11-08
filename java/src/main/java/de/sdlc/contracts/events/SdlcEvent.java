package de.sdlc.contracts.events;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Pattern;

/**
 * Ereignis-Umschlag nach sdlc-event/v1 (schemas/sdlc-event-v1.schema.json).
 * {@code specRef} ist {@code null}, wenn das Ereignis keine Spec betrifft.
 */
public record SdlcEvent(
        UUID eventId,
        String eventType,
        Instant occurredAt,
        String traceId,
        Source source,
        SpecRef specRef,
        Map<String, Object> payload) {

    private static final Pattern EVENT_TYPE = Pattern.compile("[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*");
    private static final Pattern TRACE_ID = Pattern.compile("[0-9a-f]{32}");
    private static final Pattern CHECKSUM = Pattern.compile("sha256:[0-9a-f]{64}");

    public SdlcEvent {
        if (eventId == null) {
            throw new IllegalArgumentException("eventId fehlt");
        }
        if (eventType == null || !EVENT_TYPE.matcher(eventType).matches()) {
            throw new IllegalArgumentException("eventType ungültig: " + eventType);
        }
        if (occurredAt == null) {
            throw new IllegalArgumentException("occurredAt fehlt");
        }
        if (traceId == null || !TRACE_ID.matcher(traceId).matches()) {
            throw new IllegalArgumentException("traceId muss 32 Hex-Kleinbuchstaben sein");
        }
        if (source == null) {
            throw new IllegalArgumentException("source fehlt");
        }
        if (payload == null) {
            throw new IllegalArgumentException("payload fehlt");
        }
        payload = Map.copyOf(payload);
    }

    /** Herkunft: System und Instanz des Absenders. */
    public record Source(String system, String instance) {
        public Source {
            if (system == null || system.isEmpty()) {
                throw new IllegalArgumentException("source.system fehlt");
            }
            if (instance == null || instance.isEmpty()) {
                throw new IllegalArgumentException("source.instance fehlt");
            }
        }
    }

    /** Verweis auf eine Spec in der Version, die übergeben wird. */
    public record SpecRef(String ref, int version, String checksum) {
        public SpecRef {
            if (ref == null || ref.isEmpty()) {
                throw new IllegalArgumentException("spec_ref.ref fehlt");
            }
            if (version < 1) {
                throw new IllegalArgumentException("spec_ref.version muss >= 1 sein");
            }
            if (checksum == null || !CHECKSUM.matcher(checksum).matches()) {
                throw new IllegalArgumentException("spec_ref.checksum ungültig");
            }
        }
    }
}
