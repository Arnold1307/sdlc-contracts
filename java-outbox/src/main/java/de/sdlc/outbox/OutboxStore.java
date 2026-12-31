package de.sdlc.outbox;

import java.time.Instant;
import java.time.Duration;
import java.util.List;
import java.util.UUID;

/**
 * Speicher der Outbox. Eine JDBC-Implementierung (Tabelle {@code sdlc_outbox}) folgt; die Schnittstelle
 * ist so gewählt, dass Einreihen, Auswahl und Löschen je Schritt atomar sein können.
 */
public interface OutboxStore {

    /** Reiht ein; liefert {@code false}, wenn dieselbe event_id bereits vorhanden ist (No-op). */
    boolean enqueue(OutboxEntry entry);

    /** Fällige, nicht als Dead-Letter markierte Einträge, älteste zuerst. */
    List<OutboxEntry> due(Instant now, int limit);

    /** Atomically leases due entries to one relay instance; expired leases are reclaimable. */
    List<OutboxEntry> claimDue(Instant now, int limit, Duration leaseDuration);

    /** Nach 2xx entfernen. */
    void delete(UUID eventId);

    /** Nach 5xx/Verbindungsfehler: Zähler erhöhen und nächsten Versuch setzen. */
    void reschedule(UUID eventId, int attempts, Instant nextAttemptAt);

    /** Nach 4xx: nicht mehr senden, aber sichtbar halten. */
    void markDeadLetter(UUID eventId);
}
