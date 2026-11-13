package de.sdlc.outbox;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.List;

/**
 * Versendet fällige Einträge einmal pro Lauf. Ein Scheduler ruft {@link #runOnce()} periodisch auf.
 *
 * <ul>
 *   <li>{@link SendResult#DELIVERED}: Eintrag wird gelöscht.</li>
 *   <li>{@link SendResult#RETRY}: Zähler steigt, nächster Versuch nach {@link #backoff(int)}.</li>
 *   <li>{@link SendResult#REJECTED}: Dead-Letter, wird nicht erneut gesendet.</li>
 * </ul>
 */
public final class OutboxRelay {

    static final int BATCH = 50;
    private static final Duration BASE = Duration.ofSeconds(2);
    private static final Duration CAP = Duration.ofMinutes(5);

    private final OutboxStore store;
    private final EventSender sender;
    private final Clock clock;

    public OutboxRelay(OutboxStore store, EventSender sender, Clock clock) {
        this.store = store;
        this.sender = sender;
        this.clock = clock;
    }

    /** Liefert die Anzahl der in diesem Lauf zugestellten Einträge. */
    public int runOnce() {
        Instant now = clock.instant();
        List<OutboxEntry> due = store.due(now, BATCH);
        int delivered = 0;
        for (OutboxEntry entry : due) {
            SendResult result = sender.send(entry.payload());
            switch (result) {
                case DELIVERED -> {
                    store.delete(entry.eventId());
                    delivered++;
                }
                case RETRY -> {
                    int attempts = entry.attempts() + 1;
                    store.reschedule(entry.eventId(), attempts, now.plus(backoff(attempts)));
                }
                case REJECTED -> store.markDeadLetter(entry.eventId());
            }
        }
        return delivered;
    }

    /** 2 s, 4 s, 8 s, … bis höchstens 5 min. */
    static Duration backoff(int attempts) {
        if (attempts >= 9) {
            return CAP;
        }
        Duration d = BASE.multipliedBy(1L << Math.max(0, attempts - 1));
        return d.compareTo(CAP) > 0 ? CAP : d;
    }
}
