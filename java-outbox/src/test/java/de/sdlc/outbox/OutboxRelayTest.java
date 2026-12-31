package de.sdlc.outbox;

import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** WS-06 T3 (Spec A-2): Outbox für Java-Absender, mindestens einmal zustellen. */
class OutboxRelayTest {

    private final MutableClock clock = new MutableClock(Instant.parse("2026-11-13T10:00:00Z"));
    private final InMemoryOutboxStore store = new InMemoryOutboxStore();

    @Test
    void receiver_503_keeps_entry_and_redelivers_later_then_deletes_it() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{\"x\":1}", clock.instant()));
        ScriptedSender sender = new ScriptedSender(SendResult.RETRY, SendResult.ACCEPTED);
        OutboxRelay relay = new OutboxRelay(store, sender, clock);

        assertEquals(0, relay.runOnce(), "503 darf nicht als zugestellt zählen");
        assertTrue(store.contains(id), "Eintrag bleibt nach 503 erhalten");

        clock.advance(Duration.ofHours(1)); // Backoff abgelaufen
        assertEquals(1, relay.runOnce(), "zweiter Versuch wird zugestellt");
        assertFalse(store.contains(id), "nach 2xx ist der Eintrag gelöscht");
        assertEquals(2, sender.calls, "genau zwei Versendungen");
    }

    @Test
    void failed_entry_is_not_retried_before_its_backoff_has_passed() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{}", clock.instant()));
        ScriptedSender sender = new ScriptedSender(SendResult.RETRY, SendResult.ACCEPTED);
        OutboxRelay relay = new OutboxRelay(store, sender, clock);

        relay.runOnce();
        relay.runOnce(); // sofort erneut, ohne Zeitfortschritt

        assertEquals(1, sender.calls, "kein Versand innerhalb des Backoffs");
        assertTrue(store.contains(id));
    }

    @Test
    void same_event_id_is_stored_only_once() {
        UUID id = UUID.randomUUID();
        assertTrue(store.enqueue(new OutboxEntry(id, "{}", clock.instant())));
        assertFalse(store.enqueue(new OutboxEntry(id, "{}", clock.instant())), "zweites Einreihen ist ein No-op");
        assertEquals(1, store.size());
    }

    @Test
    void permanent_rejection_marks_dead_letter_instead_of_retrying_forever() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{}", clock.instant()));
        ScriptedSender sender = new ScriptedSender(SendResult.REJECTED);
        OutboxRelay relay = new OutboxRelay(store, sender, clock);

        relay.runOnce();
        clock.advance(Duration.ofDays(1));
        relay.runOnce();

        assertEquals(1, sender.calls, "abgelehnte Nachricht wird nicht erneut gesendet");
        assertTrue(store.isDeadLetter(id), "bleibt sichtbar als Dead-Letter");
    }

    @Test
    void duplicate_receipt_is_success_only_when_receipt_event_id_matches() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{}", clock.instant()));
        ScriptedSender sender = new ScriptedSender(SendResult.DUPLICATE);

        assertEquals(1, new OutboxRelay(store, sender, clock).runOnce());
        assertFalse(store.contains(id));
    }

    @Test
    void backoff_grows_with_attempts_and_is_capped() {
        assertEquals(Duration.ofSeconds(2), OutboxRelay.backoff(1));
        assertEquals(Duration.ofSeconds(4), OutboxRelay.backoff(2));
        assertEquals(Duration.ofMinutes(5), OutboxRelay.backoff(30), "Obergrenze 5 Minuten");
    }

    // ---- Hilfsklassen für die Tests ------------------------------------------

    static final class ScriptedSender implements EventSender {
        private final List<SendResult> script = new ArrayList<>();
        int calls;
        ScriptedSender(SendResult... results) {
            script.addAll(List.of(results));
        }

        @Override
        public DeliveryResult send(UUID expectedEventId, String payload) {
            calls++;
            SendResult status = script.isEmpty() ? SendResult.ACCEPTED : script.removeFirst();
            return status == SendResult.RETRY ? DeliveryResult.retry() : new DeliveryResult(status, expectedEventId);
        }
    }

    static final class MutableClock extends Clock {
        private Instant now;

        MutableClock(Instant start) {
            this.now = start;
        }

        void advance(Duration d) {
            now = now.plus(d);
        }

        @Override
        public Instant instant() {
            return now;
        }

        @Override
        public java.time.ZoneId getZone() {
            return ZoneOffset.UTC;
        }

        @Override
        public Clock withZone(java.time.ZoneId zone) {
            return this;
        }
    }
}
