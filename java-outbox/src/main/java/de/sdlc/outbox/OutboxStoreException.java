package de.sdlc.outbox;

/** Fehler des Speichers, z. B. Datenbank nicht erreichbar. Der Relay lässt ihn bis zum Scheduler durchlaufen. */
public final class OutboxStoreException extends RuntimeException {

    public OutboxStoreException(String message, Throwable cause) {
        super(message, cause);
    }
}
