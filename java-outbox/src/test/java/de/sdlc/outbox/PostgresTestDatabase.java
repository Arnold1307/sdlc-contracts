package de.sdlc.outbox;

import org.postgresql.ds.PGSimpleDataSource;
import org.testcontainers.containers.PostgreSQLContainer;

import javax.sql.DataSource;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.UUID;

/** Gemeinsamer PostgreSQL-Container (postgres:16-alpine) für die JDBC-Tests. Startet einmal pro Testlauf. */
final class PostgresTestDatabase {

    private static final PostgreSQLContainer<?> POSTGRES = new PostgreSQLContainer<>("postgres:16-alpine");

    static {
        POSTGRES.start();
    }

    private PostgresTestDatabase() {
    }

    static DataSource dataSource() {
        PGSimpleDataSource ds = new PGSimpleDataSource();
        ds.setUrl(POSTGRES.getJdbcUrl());
        ds.setUser(POSTGRES.getUsername());
        ds.setPassword(POSTGRES.getPassword());
        return ds;
    }

    /** Leert die Tabelle; das Schema muss vorher angelegt sein. */
    static void truncateOutbox(DataSource ds) {
        try (Connection c = ds.getConnection(); Statement s = c.createStatement()) {
            s.execute("TRUNCATE sdlc_outbox");
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Prüft direkt in der Tabelle, ob die Zeile existiert (unabhängig von dead_letter). */
    static boolean exists(DataSource ds, UUID eventId) {
        try (Connection c = ds.getConnection();
             PreparedStatement ps = c.prepareStatement("SELECT 1 FROM sdlc_outbox WHERE event_id = ?")) {
            ps.setObject(1, eventId);
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next();
            }
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Liefert den Wert von dead_letter, oder {@code null}, wenn die Zeile fehlt. */
    static Boolean isDeadLetter(DataSource ds, UUID eventId) {
        try (Connection c = ds.getConnection();
             PreparedStatement ps = c.prepareStatement("SELECT dead_letter FROM sdlc_outbox WHERE event_id = ?")) {
            ps.setObject(1, eventId);
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next() ? rs.getBoolean(1) : null;
            }
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }
}
