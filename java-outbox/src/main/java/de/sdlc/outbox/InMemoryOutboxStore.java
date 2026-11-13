package de.sdlc.outbox;

import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Speicher im Arbeitsspeicher; für Tests und als Referenz für die JDBC-Variante. Nicht thread-sicher. */
public final class InMemoryOutboxStore implements OutboxStore {

    private final Map<UUID, OutboxEntry> entries = new LinkedHashMap<>();

    @Override
    public boolean enqueue(OutboxEntry entry) {
        return entries.putIfAbsent(entry.eventId(), entry) == null;
    }

    @Override
    public List<OutboxEntry> due(Instant now, int limit) {
        List<OutboxEntry> due = new ArrayList<>();
        for (OutboxEntry e : entries.values()) {
            if (!e.deadLetter() && !e.nextAttemptAt().isAfter(now)) {
                due.add(e);
                if (due.size() == limit) {
                    break;
                }
            }
        }
        return due;
    }

    @Override
    public void delete(UUID eventId) {
        entries.remove(eventId);
    }

    @Override
    public void reschedule(UUID eventId, int attempts, Instant nextAttemptAt) {
        OutboxEntry e = entries.get(eventId);
        if (e != null) {
            entries.put(eventId, new OutboxEntry(e.eventId(), e.payload(), nextAttemptAt, attempts, e.deadLetter()));
        }
    }

    @Override
    public void markDeadLetter(UUID eventId) {
        OutboxEntry e = entries.get(eventId);
        if (e != null) {
            entries.put(eventId, new OutboxEntry(e.eventId(), e.payload(), e.nextAttemptAt(), e.attempts(), true));
        }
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
}
