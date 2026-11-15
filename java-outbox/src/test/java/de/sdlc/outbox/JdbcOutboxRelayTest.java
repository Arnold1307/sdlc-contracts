package de.sdlc.outbox;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import javax.sql.DataSource;
import java.time.Duration;
import java.time.Instant;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Dieselben Relay-Szenarien wie {@link OutboxRelayTest}, aber mit dem JDBC-Speicher gegen PostgreSQL.
 * So ist belegt, dass beide Speicher dasselbe Verhalten zeigen.
 */
class JdbcOutboxRelayTest {

    private final OutboxRelayTest.MutableClock clock =
            new OutboxRelayTest.MutableClock(Instant.parse("2026-11-13T10:00:00Z"));

    private DataSource ds;
    private JdbcOutboxStore store;

    @BeforeEach
    void setUp() {
        ds = PostgresTestDatabase.dataSource();
        store = new JdbcOutboxStore(ds);
        store.createSchemaIfMissing();
        PostgresTestDatabase.truncateOutbox(ds);
    }

    @Test
    void receiver_503_keeps_entry_and_redelivers_later_then_deletes_it() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{\"x\":1}", clock.instant()));
        OutboxRelayTest.ScriptedSender sender =
                new OutboxRelayTest.ScriptedSender(SendResult.RETRY, SendResult.ACCEPTED);
        OutboxRelay relay = new OutboxRelay(store, sender, clock);

        assertEquals(0, relay.runOnce(), "503 darf nicht als zugestellt zählen");
        assertTrue(PostgresTestDatabase.exists(ds, id), "Eintrag bleibt nach 503 erhalten");

        clock.advance(Duration.ofHours(1)); // Backoff abgelaufen
        assertEquals(1, relay.runOnce(), "zweiter Versuch wird zugestellt");
        assertFalse(PostgresTestDatabase.exists(ds, id), "nach 2xx ist der Eintrag gelöscht");
        assertEquals(2, sender.calls, "genau zwei Versendungen");
    }

    @Test
    void failed_entry_is_not_retried_before_its_backoff_has_passed() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{}", clock.instant()));
        OutboxRelayTest.ScriptedSender sender =
                new OutboxRelayTest.ScriptedSender(SendResult.RETRY, SendResult.ACCEPTED);
        OutboxRelay relay = new OutboxRelay(store, sender, clock);

        relay.runOnce();
        relay.runOnce(); // sofort erneut, ohne Zeitfortschritt

        assertEquals(1, sender.calls, "kein Versand innerhalb des Backoffs");
        assertTrue(PostgresTestDatabase.exists(ds, id));
    }

    @Test
    void permanent_rejection_marks_dead_letter_instead_of_retrying_forever() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{}", clock.instant()));
        OutboxRelayTest.ScriptedSender sender = new OutboxRelayTest.ScriptedSender(SendResult.REJECTED);
        OutboxRelay relay = new OutboxRelay(store, sender, clock);

        relay.runOnce();
        clock.advance(Duration.ofDays(1));
        relay.runOnce();

        assertEquals(1, sender.calls, "abgelehnte Nachricht wird nicht erneut gesendet");
        assertEquals(Boolean.TRUE, PostgresTestDatabase.isDeadLetter(ds, id), "bleibt sichtbar als Dead-Letter");
    }

    @Test
    void simultaneous_relays_claim_each_due_event_only_once_and_expired_claims_are_recovered() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{}", clock.instant()));
        CountDownLatch start = new CountDownLatch(1);
        CountDownLatch finished = new CountDownLatch(2);
        AtomicInteger totalClaims = new AtomicInteger();
        Runnable claim = () -> {
            try {
                start.await();
                totalClaims.addAndGet(store.claimDue(clock.instant(), 50, Duration.ofMinutes(1)).size());
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } finally {
                finished.countDown();
            }
        };
        new Thread(claim, "outbox-relay-a").start();
        new Thread(claim, "outbox-relay-b").start();
        start.countDown();
        try {
            assertTrue(finished.await(10, TimeUnit.SECONDS));
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new AssertionError(e);
        }
        assertEquals(1, totalClaims.get(), "parallel relays must lease the event once");

        clock.advance(Duration.ofMinutes(2));
        assertEquals(id, store.claimDue(clock.instant(), 50, Duration.ofMinutes(1)).getFirst().eventId());
    }

    @Test
    void mismatched_receipt_event_id_is_dead_lettered_and_never_counted_as_delivered() {
        UUID id = UUID.randomUUID();
        store.enqueue(new OutboxEntry(id, "{}", clock.instant()));
        OutboxRelay relay = new OutboxRelay(store,
                (expectedEventId, payload) -> new DeliveryResult(SendResult.ACCEPTED, UUID.randomUUID()), clock);

        assertEquals(0, relay.runOnce());
        assertEquals(Boolean.TRUE, PostgresTestDatabase.isDeadLetter(ds, id));
    }
}
