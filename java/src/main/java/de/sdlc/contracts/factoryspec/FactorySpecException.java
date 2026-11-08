package de.sdlc.contracts.factoryspec;

/** Fehler beim Parsen oder bei der Freigabeprüfung. {@link #code()} liefert den festen Fehlercode. */
public class FactorySpecException extends RuntimeException {

    private final ErrorCode code;

    public FactorySpecException(ErrorCode code, String message) {
        super(message == null || message.isEmpty() ? code.name() : code.name() + ": " + message);
        this.code = code;
    }

    public FactorySpecException(ErrorCode code) {
        this(code, null);
    }

    public ErrorCode code() {
        return code;
    }
}
