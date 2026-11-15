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
    private static final Duration CLAIM_LEASE = Duration.ofMinutes(2);

    private final OutboxStore store;
    private final EventSender sender;
    private final Clock clock;
    private final Duration claimLease;

    public OutboxRelay(OutboxStore store, EventSender sender, Clock clock) {
        this(store, sender, clock, CLAIM_LEASE);
    }

    public OutboxRelay(OutboxStore store, EventSender sender, Clock clock, Duration claimLease) {
        this.store = store;
        this.sender = sender;
        this.clock = clock;
        if (claimLease == null || claimLease.isNegative() || claimLease.isZero()) {
            throw new IllegalArgumentException("claimLease must be positive");
        }
        this.claimLease = claimLease;
    }

    /** Liefert die Anzahl der in diesem Lauf zugestellten Einträge. */
    public int runOnce() {
        Instant now = clock.instant();
        List<OutboxEntry> due = store.claimDue(now, BATCH, claimLease);
        int delivered = 0;
        for (OutboxEntry entry : due) {
            DeliveryResult result = sender.send(entry.eventId(), entry.payload());
            if (result == null) {
                store.markDeadLetter(entry.eventId());
                continue;
            }
            switch (result.status()) {
                case ACCEPTED, DUPLICATE -> {
                    if (entry.eventId().equals(result.receiptEventId())) {
                        store.delete(entry.eventId());
                        delivered++;
                    } else {
                        store.markDeadLetter(entry.eventId());
                    }
                }
                case RETRY -> {
                    int attempts = entry.attempts() + 1;
                    store.reschedule(entry.eventId(), attempts, now.plus(backoff(attempts)));
                }
                case REJECTED, INVALID_RECEIPT -> store.markDeadLetter(entry.eventId());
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
