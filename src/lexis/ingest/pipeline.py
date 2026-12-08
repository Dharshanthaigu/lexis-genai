import hashlib
from dataclasses import dataclass
from pathlib import Path

from lexis.ingest.parsers import ParseError, parse_file

INSERT_DOC = """
INSERT INTO documents (tenant_id, source_name, content_hash, file_type, acl_tags)
VALUES (%s, %s, %s, %s, %s)
ON CONFLICT (tenant_id, content_hash) DO NOTHING
RETURNING id
"""
SELECT_DOC = "SELECT id, status FROM documents WHERE tenant_id = %s AND content_hash = %s"
INSERT_PAGE = "INSERT INTO document_pages (document_id, page, text) VALUES (%s, %s, %s)"
MARK_FAILED = "UPDATE documents SET status = 'failed', error = %s WHERE id = %s"


@dataclass
class IngestResult:
    document_id: int
    status: str
    duplicate: bool


def ingest_file(conn, tenant_id, path, acl_tags, parse=parse_file) -> IngestResult:
    path = Path(path)
    content_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    file_type = path.suffix.lower().lstrip(".")

    row = conn.execute(
        INSERT_DOC, (tenant_id, path.name, content_hash, file_type, acl_tags)
    ).fetchone()
    conn.commit()  # persist the record before the risky parse step

    if row is None:  # same bytes already ingested for this tenant
        doc_id, status = conn.execute(SELECT_DOC, (tenant_id, content_hash)).fetchone()
        return IngestResult(doc_id, status, duplicate=True)

    doc_id = row[0]
    try:
        for page, text in parse(path):
            conn.execute(INSERT_PAGE, (doc_id, page, text))
        status = "ingested"
    except ParseError as exc:
        conn.execute(MARK_FAILED, (str(exc), doc_id))
        status = "failed"
    conn.commit()
    return IngestResult(doc_id, status, duplicate=False)