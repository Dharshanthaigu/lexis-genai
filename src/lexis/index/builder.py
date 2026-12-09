from pathlib import Path

from lexis.index.chunking import chunk_pages

MODEL_NAME = "all-MiniLM-L6-v2"
DIMS = 384
CHUNKING = "words-200-40-ctx"
SIZE, OVERLAP = 200, 40

_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # lazy: heavy import

        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed(texts: list[str]) -> list[list[float]]:
    return get_model().encode(texts, batch_size=64, normalize_embeddings=True).tolist()


def vec_literal(v: list[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in v) + "]"


def create_index_version(conn, name: str, activate: bool = True) -> int:
    if activate:
        conn.execute("UPDATE index_versions SET is_active = FALSE WHERE is_active")
    row = conn.execute(
        "INSERT INTO index_versions (name, embedder, dims, chunking, is_active) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (name, MODEL_NAME, DIMS, CHUNKING, activate),
    ).fetchone()
    conn.commit()
    return row[0]


def index_document(conn, doc_id: int, index_version_id: int) -> int:
    tenant_id, acl_tags, source_name = conn.execute(
        "SELECT tenant_id, acl_tags, source_name FROM documents WHERE id = %s", (doc_id,)
    ).fetchone()
    pages = conn.execute(
        "SELECT page, text FROM document_pages WHERE document_id = %s ORDER BY page",
        (doc_id,),
    ).fetchall()
    chunks = chunk_pages(pages, SIZE, OVERLAP)
    if not chunks:
        return 0
    title = Path(source_name).stem
    texts = [f"{title}: {c.text}" for c in chunks]
    vectors = embed(texts)
    for c, text, v in zip(chunks, texts, vectors, strict=True):
        conn.execute(
            "INSERT INTO chunks (document_id, tenant_id, index_version_id, acl_tags, "
            "page, ord, text, embedding) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector)",
            (doc_id, tenant_id, index_version_id, acl_tags, c.page, c.ord, text, vec_literal(v)),
        )
    conn.execute("UPDATE documents SET status = 'indexed' WHERE id = %s", (doc_id,))
    conn.commit()
    return len(chunks)