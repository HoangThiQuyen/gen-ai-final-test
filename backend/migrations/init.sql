-- Schema for Đề 01 (see plan "Database schema").
-- Run automatically by the Postgres container on first start (docker-entrypoint-initdb.d).
-- Permission + version columns live on documents; chunks only join to them,
-- so changing a document's visibility never requires re-writing its chunks.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT NOT NULL,
    department    TEXT NOT NULL CHECK (department IN ('HR', 'Sales', 'IT')),
    role          TEXT NOT NULL CHECK (role IN ('admin', 'manager', 'employee')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE documents (
    id             SERIAL PRIMARY KEY,
    code           TEXT NOT NULL,
    title          TEXT NOT NULL,
    version        INT  NOT NULL DEFAULT 1 CHECK (version >= 1),
    department     TEXT NOT NULL CHECK (department IN ('HR', 'Sales', 'IT')),
    visibility     TEXT NOT NULL CHECK (visibility IN ('public', 'department', 'restricted')),
    effective_from DATE NOT NULL,
    effective_to   DATE,                          -- NULL = still in force
    file_path      TEXT NOT NULL,
    mime_type      TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending', 'processing', 'ready', 'failed')),
    error_message  TEXT,
    page_count     INT,
    uploaded_by    INT REFERENCES users(id),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (code, version),
    CHECK (effective_to IS NULL OR effective_to > effective_from)
);
CREATE INDEX documents_filter_idx ON documents (status, department, visibility);

CREATE TABLE chunks (
    id          BIGSERIAL PRIMARY KEY,
    document_id INT  NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INT  NOT NULL,
    page        INT,                              -- NULL for MD/TXT/DOCX
    section     TEXT,
    content     TEXT NOT NULL,
    embedding   vector(1536),                     -- text-embedding-3-small
    tsv         tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED,
    UNIQUE (document_id, chunk_index)
);
CREATE INDEX chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX chunks_tsv_idx ON chunks USING gin (tsv);
CREATE INDEX chunks_document_idx ON chunks (document_id);

CREATE TABLE chats (
    id         SERIAL PRIMARY KEY,
    user_id    INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE messages (
    id            BIGSERIAL PRIMARY KEY,
    chat_id       INT  NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    role          TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content       TEXT NOT NULL,
    citations     JSONB NOT NULL DEFAULT '[]'::jsonb,
    answer_status TEXT CHECK (answer_status IN ('answered', 'not_found', 'conflict', 'error')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX messages_chat_idx ON messages (chat_id, id);

-- Only ids of chunks the user was allowed to see; never blocked content.
CREATE TABLE traces (
    id                BIGSERIAL PRIMARY KEY,
    user_id           INT REFERENCES users(id) ON DELETE SET NULL,
    message_id        BIGINT REFERENCES messages(id) ON DELETE SET NULL,
    query             TEXT NOT NULL,
    retrieval_mode    TEXT NOT NULL,
    chunk_ids         BIGINT[] NOT NULL DEFAULT '{}',
    model             TEXT,
    prompt_tokens     INT,
    completion_tokens INT,
    latency_ms        INT,
    status            TEXT NOT NULL,
    error             TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX traces_created_idx ON traces (created_at DESC);
