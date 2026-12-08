CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE tenants (
    id   SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE index_versions (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    embedder    TEXT NOT NULL,
    dims        INT  NOT NULL,
    chunking    TEXT NOT NULL,
    is_active   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX one_active_index ON index_versions (is_active) WHERE is_active;

CREATE TABLE documents (
    id            SERIAL PRIMARY KEY,
    tenant_id     INT  NOT NULL REFERENCES tenants(id),
    source_name   TEXT NOT NULL,
    content_hash  TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'ingested'
                  CHECK (status IN ('ingested','indexed','failed')),
    file_type     TEXT NOT NULL DEFAULT '',
    error         TEXT,
    acl_tags      TEXT[] NOT NULL DEFAULT '{}',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, content_hash)
);

CREATE TABLE document_pages (
    document_id INT  NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page        INT  NOT NULL,
    text        TEXT NOT NULL,
    PRIMARY KEY (document_id, page)
);

CREATE TABLE chunks (
    id               BIGSERIAL PRIMARY KEY,
    document_id      INT  NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    tenant_id        INT  NOT NULL REFERENCES tenants(id),
    index_version_id INT  NOT NULL REFERENCES index_versions(id),
    acl_tags         TEXT[] NOT NULL DEFAULT '{}',
    page             INT,
    ord              INT  NOT NULL,
    text             TEXT NOT NULL,
    tsv              TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', text)) STORED,
    embedding        vector(384)
);
CREATE INDEX chunks_tenant   ON chunks (tenant_id, index_version_id);
CREATE INDEX chunks_acl_gin  ON chunks USING gin (acl_tags);
CREATE INDEX chunks_tsv_gin  ON chunks USING gin (tsv);
CREATE INDEX chunks_emb_hnsw ON chunks USING hnsw (embedding vector_cosine_ops);