CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id           SERIAL PRIMARY KEY,
    corpus       TEXT NOT NULL,
    ext_id       TEXT NOT NULL,
    title        TEXT NOT NULL,
    source       TEXT,
    url          TEXT,
    published_at TIMESTAMPTZ,
    body         TEXT NOT NULL,
    UNIQUE (corpus, ext_id)
);

-- One row per chunk per strategy. start/end span the indexed unit, ctx_* the
-- passage the generator sees (they differ only for sentence-window).
-- index_text = optional title prefix + unit text; it feeds tsv and the embedding.
CREATE TABLE IF NOT EXISTS chunks (
    id         BIGSERIAL PRIMARY KEY,
    doc_id     INT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    collection TEXT NOT NULL,  -- '<corpus>/<strategy>[+variant]'
    strategy   TEXT NOT NULL,
    ord        INT NOT NULL,
    start_char INT NOT NULL,
    end_char   INT NOT NULL,
    ctx_start  INT NOT NULL,
    ctx_end    INT NOT NULL,
    heading    TEXT,
    text       TEXT NOT NULL,
    index_text TEXT NOT NULL,
    n_tokens   INT NOT NULL,
    tsv        tsvector GENERATED ALWAYS AS (to_tsvector('english', index_text)) STORED,
    embedding  vector(768),
    UNIQUE (collection, doc_id, ord)
);

CREATE INDEX IF NOT EXISTS chunks_collection ON chunks (collection);
-- HNSW indexes are partial, one per collection, built by rag.ingest.
CREATE INDEX IF NOT EXISTS chunks_tsv ON chunks USING GIN (tsv);
