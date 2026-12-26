-- Postgres version of the ticket schema (the demo runs the same
-- shape on SQLite; see app/tickets.py). In production the policy
-- corpus would also live here with pgvector for embedding search:
--   CREATE EXTENSION IF NOT EXISTS vector;
--   policy_chunks(id TEXT PRIMARY KEY, category TEXT, title TEXT,
--                 body TEXT, embedding vector(384));

CREATE TABLE IF NOT EXISTS tickets (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category    TEXT NOT NULL DEFAULT 'Other'
                CHECK (category IN ('HR','IT','Payroll','Hardware',
                                    'Account','Access','Other')),
    priority    TEXT NOT NULL DEFAULT 'medium'
                CHECK (priority IN ('low','medium','high','urgent')),
    status      TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','in_progress','resolved',
                                  'escalated','closed')),
    requester   TEXT NOT NULL DEFAULT 'anonymous',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets (status);
CREATE INDEX IF NOT EXISTS idx_tickets_requester ON tickets (requester);
