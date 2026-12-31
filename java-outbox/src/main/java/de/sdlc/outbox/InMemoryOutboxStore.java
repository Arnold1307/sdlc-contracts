package de.sdlc.outbox;

import java.time.Instant;
import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Speicher im Arbeitsspeicher; für Tests und als Referenz für die JDBC-Variante. Nicht thread-sicher. */
public final class InMemoryOutboxStore implements OutboxStore {

    private final Map<UUID, OutboxEntry> entries = new LinkedHashMap<>();
    private final Map<UUID, Instant> claims = new LinkedHashMap<>();

    @Override
    public boolean enqueue(OutboxEntry entry) {
        return entries.putIfAbsent(entry.eventId(), entry) == null;
    }

    @Override
    public List<OutboxEntry> due(Instant now, int limit) {
        List<OutboxEntry> due = new ArrayList<>();
        for (OutboxEntry e : entries.values()) {
            if (available(e, now)) {
                due.add(e);
                if (due.size() == limit) {
                    break;
                }
            }
        }
        return due;
    }

    @Override
    public List<OutboxEntry> claimDue(Instant now, int limit, Duration leaseDuration) {
        if (limit < 0 || leaseDuration.isZero() || leaseDuration.isNegative()) {
            throw new IllegalArgumentException("limit must be non-negative and leaseDuration positive");
        }
        if (limit == 0) {
            return List.of();
        }
        List<OutboxEntry> claimed = new ArrayList<>();
        for (OutboxEntry entry : entries.values()) {
            if (available(entry, now)) {
                claims.put(entry.eventId(), now.plus(leaseDuration));
                claimed.add(entry);
                if (claimed.size() == limit) {
                    break;
                }
            }
        }
        return claimed;
    }

    @Override
    public void delete(UUID eventId) {
        entries.remove(eventId);
        claims.remove(eventId);
    }

    @Override
    public void reschedule(UUID eventId, int attempts, Instant nextAttemptAt) {
        OutboxEntry e = entries.get(eventId);
        if (e != null) {
            entries.put(eventId, new OutboxEntry(e.eventId(), e.payload(), nextAttemptAt, attempts, e.deadLetter()));
        }
        claims.remove(eventId);
    }

    @Override
    public void markDeadLetter(UUID eventId) {
        OutboxEntry e = entries.get(eventId);
        if (e != null) {
            entries.put(eventId, new OutboxEntry(e.eventId(), e.payload(), e.nextAttemptAt(), e.attempts(), true));
        }
        claims.remove(eventId);
    }

    public boolean contains(UUID eventId) {
        return entries.containsKey(eventId);
    }

    public boolean isDeadLetter(UUID eventId) {
        OutboxEntry e = entries.get(eventId);
        return e != null && e.deadLetter();
    }

    public int size() {
        return entries.size();
    }

    private boolean available(OutboxEntry entry, Instant now) {
        Instant claimedUntil = claims.get(entry.eventId());
        return !entry.deadLetter() && !entry.nextAttemptAt().isAfter(now)
                && (claimedUntil == null || !claimedUntil.isAfter(now));
    }
}
