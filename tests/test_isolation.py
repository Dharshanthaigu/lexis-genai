import psycopg
import pytest

from lexis.index import builder
from lexis.ingest.pipeline import ingest_file
from lexis.retrieve import search
from lexis.settings import get_settings

pytestmark = pytest.mark.integration

FAKE_VEC = [0.1] * 384


def test_tenant_b_cannot_see_tenant_a(conn, make_tenant, tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "embed", lambda texts: [FAKE_VEC for _ in texts])
    monkeypatch.setattr(search, "embed", lambda texts: [FAKE_VEC for _ in texts])
    tenant_a, tenant_b = make_tenant(), make_tenant()
    f = tmp_path / "secret.pdf"
    f.write_bytes(b"isolation test")
    res = ingest_file(
        conn, tenant_a, f, ["legal"], parse=lambda p: [(1, "zebrafruit unique token")]
    )
    real_active = conn.execute("SELECT id FROM index_versions WHERE is_active").fetchone()[0]
    try:
        ivid = builder.create_index_version(conn, f"iso-{tenant_a}", activate=True)
        builder.index_document(conn, res.document_id, ivid)

        a_bm25 = search.bm25(conn, tenant_a, ["legal"], "zebrafruit", 10)
        a_dense = search.dense(conn, tenant_a, ["legal"], "zebrafruit", 10)
        b_bm25 = search.bm25(conn, tenant_b, ["legal"], "zebrafruit", 10)
        b_dense = search.dense(conn, tenant_b, ["legal"], "zebrafruit", 10)
        wrong_acl = search.bm25(conn, tenant_a, ["finance"], "zebrafruit", 10)
    finally:
        with psycopg.connect(get_settings().database_url, autocommit=True) as c:
            c.execute("UPDATE index_versions SET is_active = FALSE WHERE is_active")
            c.execute("UPDATE index_versions SET is_active = TRUE WHERE id = %s", (real_active,))

    assert len(a_bm25) == 1 and len(a_dense) >= 1  # owner sees it
    assert b_bm25 == [] and b_dense == []          # other tenant sees nothing
    assert wrong_acl == []                         # same tenant, wrong ACL tag