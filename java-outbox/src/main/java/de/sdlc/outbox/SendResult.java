package de.sdlc.outbox;

/** Ergebnis eines Zustellversuchs. */
public enum SendResult {
    /** 2xx: Empfänger hat das Ereignis angenommen oder als Duplikat erkannt. */
    ACCEPTED,
    DUPLICATE,
    /** 5xx, Zeitüberschreitung, Verbindungsfehler: später erneut versuchen. */
    RETRY,
    /** 4xx außer 429: dauerhaft abgelehnt, nicht erneut senden. */
    REJECTED,
    INVALID_RECEIPT
}
