-- Conversation summaries: cross-session intelligence
CREATE TABLE IF NOT EXISTS conversation_summaries (
    id                  SERIAL PRIMARY KEY,
    session_id          TEXT NOT NULL,
    slug                TEXT NOT NULL,              -- which bot persona
    source              TEXT NOT NULL,              -- interface origin (slack, registerabot, zoom)
    user_id             TEXT NOT NULL,              -- who was talking
    user_label          TEXT,                       -- human-friendly name if known
    summary             TEXT NOT NULL,              -- bot-generated session summary
    topics              TEXT[] DEFAULT '{}',         -- searchable topic tags
    projects            TEXT[] DEFAULT '{}',         -- project identifiers mentioned
    status              TEXT NOT NULL DEFAULT 'pending',  -- pending, approved, rejected
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at         TIMESTAMPTZ,
    session_started_at  TIMESTAMPTZ,
    session_ended_at    TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_convsumm_slug ON conversation_summaries(slug);
CREATE INDEX IF NOT EXISTS idx_convsumm_status ON conversation_summaries(status);
CREATE INDEX IF NOT EXISTS idx_convsumm_user ON conversation_summaries(user_id);
CREATE INDEX IF NOT EXISTS idx_convsumm_created ON conversation_summaries(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_convsumm_topics ON conversation_summaries USING GIN(topics);
CREATE INDEX IF NOT EXISTS idx_convsumm_projects ON conversation_summaries USING GIN(projects);
