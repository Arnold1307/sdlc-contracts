package de.sdlc.outbox;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import javax.sql.DataSource;
import java.time.Instant;
import java.sql.Connection;
import java.sql.SQLException;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Verhalten von {@link JdbcOutboxStore} gegen echtes PostgreSQL (postgres:16-alpine). */
class JdbcOutboxStoreTest {

    private static final Instant T0 = Instant.parse("2026-11-13T10:00:00Z");
    private static final String PAYLOAD = "{\"event\":\"example\",\"contact\":\"alice@example.org\"}";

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
    void enqueue_with_same_event_id_twice_returns_false_and_keeps_one_row() {
        UUID id = UUID.randomUUID();

        assertTrue(store.enqueue(entry(id, T0)), "erstes Einreihen");
        assertFalse(store.enqueue(entry(id, T0)), "zweites Einreihen mit gleicher event_id ist ein No-op");
        assertEquals(1, store.due(T0, 10).size());
    }

    @Test
    void enqueue_on_callers_transaction_commits_with_business_change() throws SQLException {
        UUID id = UUID.randomUUID();

        try (Connection connection = ds.getConnection()) {
            connection.setAutoCommit(false);
            assertTrue(store.enqueue(connection, entry(id, T0)));
            assertFalse(PostgresTestDatabase.exists(ds, id), "uncommittete Outbox-Zeile bleibt unsichtbar");
            connection.commit();
        }

        assertTrue(PostgresTestDatabase.exists(ds, id));
    }

    @Test
    void enqueue_on_callers_transaction_rolls_back_with_business_change() throws SQLException {
        UUID id = UUID.randomUUID();

        try (Connection connection = ds.getConnection()) {
            connection.setAutoCommit(false);
            assertTrue(store.enqueue(connection, entry(id, T0)));
            connection.rollback();
        }

        assertFalse(PostgresTestDatabase.exists(ds, id));
    }

    @Test
    void enqueue_rejects_autocommit_connection() throws SQLException {
        try (Connection connection = ds.getConnection()) {
            assertThrows(IllegalStateException.class, () -> store.enqueue(connection, entry(UUID.randomUUID(), T0)));
        }
    }

    @Test
    void due_returns_only_entries_whose_time_has_come_and_never_dead_letters() {
        UUID fallig = UUID.randomUUID();
        UUID spaeter = UUID.randomUUID();
        UUID tot = UUID.randomUUID();
        store.enqueue(entry(fallig, T0));
        store.enqueue(entry(spaeter, T0.plusSeconds(60)));
        store.enqueue(entry(tot, T0));
        store.markDeadLetter(tot);

        assertEquals(List.of(fallig), ids(store.due(T0, 10)));
    }

    @Test
    void due_includes_entry_exactly_at_now() {
        UUID id = UUID.randomUUID();
        store.enqueue(entry(id, T0));

        assertEquals(List.of(id), ids(store.due(T0, 10)));
    }

    @Test
    void delete_removes_entry() {
        UUID id = UUID.randomUUID();
        store.enqueue(entry(id, T0));

        store.delete(id);

        assertTrue(store.due(T0.plusSeconds(86_400), 10).isEmpty());
        assertTrue(store.enqueue(entry(id, T0)), "nach dem Löschen ist die event_id wieder frei");
    }

    @Test
    void reschedule_sets_attempts_and_next_attempt_at() {
        UUID id = UUID.randomUUID();
        store.enqueue(entry(id, T0));
        Instant naechster = T0.plusSeconds(120);

        store.reschedule(id, 3, naechster);

        assertTrue(store.due(T0, 10).isEmpty(), "vor dem neuen Zeitpunkt nicht fällig");
        assertEquals(List.of(new OutboxEntry(id, PAYLOAD, naechster, 3, false)), store.due(naechster, 10));
    }

    @Test
    void mark_dead_letter_excludes_entry_from_due_but_keeps_row() {
        UUID id = UUID.randomUUID();
        store.enqueue(entry(id, T0));

        store.markDeadLetter(id);

        assertTrue(store.due(T0.plusSeconds(86_400), 10).isEmpty());
        assertEquals(Boolean.TRUE, PostgresTestDatabase.isDeadLetter(ds, id), "Zeile bleibt sichtbar");
    }

    @Test
    void due_orders_oldest_next_attempt_first_and_respects_limit() {
        UUID a = UUID.randomUUID();
        UUID b = UUID.randomUUID();
        UUID c = UUID.randomUUID();
        store.enqueue(entry(a, T0.minusSeconds(30)));
        store.enqueue(entry(c, T0.minusSeconds(60)));
        store.enqueue(entry(b, T0.minusSeconds(120)));

        assertEquals(List.of(b, c, a), ids(store.due(T0, 10)));
        assertEquals(List.of(b, c), ids(store.due(T0, 2)));
    }

    @Test
    void create_schema_is_idempotent() {
        assertDoesNotThrow(store::createSchemaIfMissing);
    }

    private static OutboxEntry entry(UUID id, Instant nextAttemptAt) {
        return new OutboxEntry(id, PAYLOAD, nextAttemptAt);
    }

    private static List<UUID> ids(List<OutboxEntry> entries) {
        return entries.stream().map(OutboxEntry::eventId).toList();
    }
}
