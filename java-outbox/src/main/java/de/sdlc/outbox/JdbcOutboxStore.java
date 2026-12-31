package de.sdlc.outbox;

import javax.sql.DataSource;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.time.Instant;
import java.time.Duration;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.UUID;

/**
 * JDBC-Speicher der Outbox (Tabelle {@code sdlc_outbox}, PostgreSQL). Verhält sich wie
 * {@link InMemoryOutboxStore}. Methoden ohne übergebene Verbindung laufen im Autocommit. Für atomare
 * Fachänderungen kann {@link #enqueue(Connection, OutboxEntry)} innerhalb der Transaktion des Senders
 * verwendet werden.
 *
 * <p>Die Tabelle legt {@link #createSchemaIfMissing()} über {@code sdlc-outbox-schema.sql} an, oder das
 * Migrationswerkzeug des Dienstes übernimmt dies mit demselben Skript.
 */
public final class JdbcOutboxStore implements OutboxStore {

    private static final String SCHEMA_RESOURCE = "/sdlc-outbox-schema.sql";

    private static final String ENQUEUE =
            "INSERT INTO sdlc_outbox (event_id, payload, next_attempt_at, attempts, dead_letter) "
                    + "VALUES (?, ?, ?, ?, ?) ON CONFLICT (event_id) DO NOTHING";
    private static final String DUE =
            "SELECT event_id, payload, next_attempt_at, attempts, dead_letter FROM sdlc_outbox "
                    + "WHERE dead_letter = FALSE AND next_attempt_at <= ? "
                    + "AND (claimed_until IS NULL OR claimed_until <= ?) "
                    + "ORDER BY next_attempt_at, created_at, event_id LIMIT ?";
    private static final String CLAIM_DUE =
            "SELECT event_id, payload, next_attempt_at, attempts, dead_letter FROM sdlc_outbox "
                    + "WHERE dead_letter = FALSE AND next_attempt_at <= ? "
                    + "AND (claimed_until IS NULL OR claimed_until <= ?) "
                    + "ORDER BY next_attempt_at, created_at, event_id LIMIT ? FOR UPDATE SKIP LOCKED";
    private static final String DELETE = "DELETE FROM sdlc_outbox WHERE event_id = ?";
    private static final String RESCHEDULE = "UPDATE sdlc_outbox SET attempts = ?, next_attempt_at = ?, claimed_until = NULL WHERE event_id = ?";
    private static final String DEAD_LETTER = "UPDATE sdlc_outbox SET dead_letter = TRUE, claimed_until = NULL WHERE event_id = ?";

    private final DataSource dataSource;

    public JdbcOutboxStore(DataSource dataSource) {
        this.dataSource = Objects.requireNonNull(dataSource, "dataSource fehlt");
    }

    /** Legt Tabelle und Index an, falls sie fehlen. Mehrfacher Aufruf ist unkritisch. */
    public void createSchemaIfMissing() {
        String script = readSchemaScript();
        try (Connection c = dataSource.getConnection(); Statement s = c.createStatement()) {
            s.execute(script);
        } catch (SQLException e) {
            throw new OutboxStoreException("sdlc_outbox-Schema konnte nicht angelegt werden", e);
        }
    }

    @Override
    public boolean enqueue(OutboxEntry entry) {
        try (Connection c = dataSource.getConnection(); PreparedStatement ps = c.prepareStatement(ENQUEUE)) {
            return enqueue(ps, entry);
        } catch (SQLException e) {
            throw new OutboxStoreException("Einreihen fehlgeschlagen: " + entry.eventId(), e);
        }
    }

    /**
     * Reiht das Ereignis über eine vom Aufrufer verwaltete Transaktionsverbindung ein.
     *
     * <p>Diese Methode ändert den Autocommit-Modus nicht, committet oder rollt nicht zurück und schließt
     * die Verbindung nicht. Der Aufrufer besitzt die Verbindung und muss die Fachänderung und diesen
     * Eintrag gemeinsam committen.
     *
     * @throws IllegalStateException wenn die Verbindung im Autocommit-Modus ist
     */
    public boolean enqueue(Connection transactionConnection, OutboxEntry entry) {
        Objects.requireNonNull(transactionConnection, "transactionConnection fehlt");
        Objects.requireNonNull(entry, "entry fehlt");
        try {
            if (transactionConnection.getAutoCommit()) {
                throw new IllegalStateException("enqueue(Connection, ...) benötigt eine aktive Transaktion");
            }
            try (PreparedStatement ps = transactionConnection.prepareStatement(ENQUEUE)) {
                return enqueue(ps, entry);
            }
        } catch (SQLException e) {
            throw new OutboxStoreException("Einreihen fehlgeschlagen: " + entry.eventId(), e);
        }
    }

    private static boolean enqueue(PreparedStatement ps, OutboxEntry entry) throws SQLException {
        ps.setObject(1, entry.eventId());
        ps.setString(2, entry.payload());
        ps.setObject(3, toOffsetDateTime(entry.nextAttemptAt()));
        ps.setInt(4, entry.attempts());
        ps.setBoolean(5, entry.deadLetter());
        return ps.executeUpdate() == 1;
    }

    @Override
    public List<OutboxEntry> due(Instant now, int limit) {
        try (Connection c = dataSource.getConnection(); PreparedStatement ps = c.prepareStatement(DUE)) {
            ps.setObject(1, toOffsetDateTime(now));
            ps.setObject(2, toOffsetDateTime(now));
            ps.setInt(3, limit);
            List<OutboxEntry> due = new ArrayList<>();
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) {
                    due.add(new OutboxEntry(
                            rs.getObject("event_id", UUID.class),
                            rs.getString("payload"),
                            rs.getObject("next_attempt_at", OffsetDateTime.class).toInstant(),
                            rs.getInt("attempts"),
                            rs.getBoolean("dead_letter")));
                }
            }
            return due;
        } catch (SQLException e) {
            throw new OutboxStoreException("Fällige Einträge konnten nicht gelesen werden", e);
        }
    }

    @Override
    public List<OutboxEntry> claimDue(Instant now, int limit, Duration leaseDuration) {
        Objects.requireNonNull(now, "now fehlt");
        Objects.requireNonNull(leaseDuration, "leaseDuration fehlt");
        if (limit < 0 || leaseDuration.isZero() || leaseDuration.isNegative()) {
            throw new IllegalArgumentException("limit must be non-negative and leaseDuration positive");
        }
        if (limit == 0) {
            return List.of();
        }
        OffsetDateTime leaseEnd = toOffsetDateTime(now.plus(leaseDuration));
        try (Connection connection = dataSource.getConnection()) {
            connection.setAutoCommit(false);
            try {
                List<OutboxEntry> claimed = new ArrayList<>();
                try (PreparedStatement select = connection.prepareStatement(CLAIM_DUE)) {
                    select.setObject(1, toOffsetDateTime(now));
                    select.setObject(2, toOffsetDateTime(now));
                    select.setInt(3, limit);
                    try (ResultSet rs = select.executeQuery()) {
                        while (rs.next()) {
                            claimed.add(readEntry(rs));
                        }
                    }
                }
                try (PreparedStatement update = connection.prepareStatement(
                        "UPDATE sdlc_outbox SET claimed_until = ? WHERE event_id = ?")) {
                    for (OutboxEntry entry : claimed) {
                        update.setObject(1, leaseEnd);
                        update.setObject(2, entry.eventId());
                        update.addBatch();
                    }
                    update.executeBatch();
                }
                connection.commit();
                return claimed;
            } catch (SQLException e) {
                connection.rollback();
                throw e;
            }
        } catch (SQLException e) {
            throw new OutboxStoreException("Faellige Eintraege konnten nicht beansprucht werden", e);
        }
    }

    @Override
    public void delete(UUID eventId) {
        executeForEvent(DELETE, eventId, "Löschen fehlgeschlagen: " + eventId);
    }

    @Override
    public void reschedule(UUID eventId, int attempts, Instant nextAttemptAt) {
        if (attempts < 0) {
            throw new IllegalArgumentException("attempts < 0");
        }
        try (Connection c = dataSource.getConnection(); PreparedStatement ps = c.prepareStatement(RESCHEDULE)) {
            ps.setInt(1, attempts);
            ps.setObject(2, toOffsetDateTime(nextAttemptAt));
            ps.setObject(3, eventId);
            ps.executeUpdate();
        } catch (SQLException e) {
            throw new OutboxStoreException("Rescheduling fehlgeschlagen: " + eventId, e);
        }
    }

    @Override
    public void markDeadLetter(UUID eventId) {
        executeForEvent(DEAD_LETTER, eventId, "Dead-Letter-Markierung fehlgeschlagen: " + eventId);
    }

    private void executeForEvent(String sql, UUID eventId, String errorMessage) {
        try (Connection c = dataSource.getConnection(); PreparedStatement ps = c.prepareStatement(sql)) {
            ps.setObject(1, eventId);
            ps.executeUpdate();
        } catch (SQLException e) {
            throw new OutboxStoreException(errorMessage, e);
        }
    }

    private static OutboxEntry readEntry(ResultSet rs) throws SQLException {
        return new OutboxEntry(
                rs.getObject("event_id", UUID.class),
                rs.getString("payload"),
                rs.getObject("next_attempt_at", OffsetDateTime.class).toInstant(),
                rs.getInt("attempts"),
                rs.getBoolean("dead_letter"));
    }

    private static OffsetDateTime toOffsetDateTime(Instant instant) {
        return OffsetDateTime.ofInstant(Objects.requireNonNull(instant, "Zeitpunkt fehlt"), ZoneOffset.UTC);
    }

    private static String readSchemaScript() {
        try (InputStream in = JdbcOutboxStore.class.getResourceAsStream(SCHEMA_RESOURCE)) {
            if (in == null) {
                throw new IllegalStateException("Ressource fehlt: " + SCHEMA_RESOURCE);
            }
            return new String(in.readAllBytes(), StandardCharsets.UTF_8);
        } catch (IOException e) {
            throw new OutboxStoreException("Schema-Skript konnte nicht gelesen werden", e);
        }
    }
}
