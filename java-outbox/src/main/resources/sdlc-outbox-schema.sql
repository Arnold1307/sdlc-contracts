-- Outbox-Tabelle für sdlc-event/v1 (WS-06 T3, Spec A-2). Idempotent: mehrfaches Ausführen ist unkritisch.
-- In Produktion über das Migrationswerkzeug des Dienstes ausführen; JdbcOutboxStore.createSchemaIfMissing()
-- führt dasselbe Skript aus, wenn kein Migrationswerkzeug vorhanden ist.

CREATE TABLE IF NOT EXISTS sdlc_outbox (
    event_id        UUID        PRIMARY KEY,
    payload         TEXT        NOT NULL,
    next_attempt_at TIMESTAMPTZ NOT NULL,
    attempts        INTEGER     NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    dead_letter     BOOLEAN     NOT NULL DEFAULT FALSE,
    claimed_until   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE sdlc_outbox ADD COLUMN IF NOT EXISTS claimed_until TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS sdlc_outbox_due_idx ON sdlc_outbox (dead_letter, next_attempt_at);
