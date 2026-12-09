import psycopg
import pytest

from lexis.index import builder
from lexis.ingest.pipeline import ingest_file
from lexis.settings import get_settings

pytestmark = pytest.mark.integration


def test_index_document_copies_tenant_and_acl(conn, make_tenant, tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "embed", lambda texts: [[0.1] * 384 for _ in texts])
    t = make_tenant()
    f = tmp_path / "a.pdf"
    f.write_bytes(b"builder test")
    res = ingest_file(conn, t, f, ["legal"], parse=lambda p: [(1, "one two three four five")])
    ivid = builder.create_index_version(conn, f"test-{t}", activate=False)
    n = builder.index_document(conn, res.document_id, ivid)
    with psycopg.connect(get_settings().database_url) as c:
        rows = c.execute(
            "SELECT tenant_id, acl_tags, page FROM chunks WHERE document_id = %s",
            (res.document_id,),
        ).fetchall()
        status = c.execute(
            "SELECT status FROM documents WHERE id = %s", (res.document_id,)
        ).fetchone()[0]
    assert n == len(rows) == 1
    assert rows[0] == (t, ["legal"], 1)
    assert status == "indexed"