package de.sdlc.contracts.events;

/** Status einer Empfangsbestätigung (sdlc-receipt/v1). JSON-Werte sind klein geschrieben. */
public enum ReceiptStatus {
    ACCEPTED("accepted"),
    DUPLICATE("duplicate"),
    REJECTED("rejected");

    private final String wireValue;

    ReceiptStatus(String wireValue) {
        this.wireValue = wireValue;
    }

    /** Wert wie im JSON, z. B. {@code "accepted"}. */
    public String wireValue() {
        return wireValue;
    }
}
