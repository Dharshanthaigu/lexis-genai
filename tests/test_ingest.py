import psycopg
import pytest

from lexis.ingest.parsers import ParseError
from lexis.ingest.pipeline import ingest_file
from lexis.settings import get_settings

pytestmark = pytest.mark.integration


def rows(sql, *params):
    # a fresh connection, so only committed data is visible
    with psycopg.connect(get_settings().database_url) as c:
        return c.execute(sql, params).fetchall()


def fake_ok(path):
    return [(1, "page one text"), (2, "page two text")]


def fake_fail(path):
    raise ParseError("boom")


def test_same_file_twice_is_idempotent(conn, make_tenant, tmp_path):
    t = make_tenant()
    f = tmp_path / "a.pdf"
    f.write_bytes(b"same bytes")
    first = ingest_file(conn, t, f, [], parse=fake_ok)
    second = ingest_file(conn, t, f, [], parse=fake_ok)
    assert not first.duplicate
    assert second.duplicate
    assert second.document_id == first.document_id
    assert rows("SELECT count(*) FROM documents WHERE tenant_id = %s", t)[0][0] == 1


def test_same_file_under_two_tenants_gives_two_rows(conn, make_tenant, tmp_path):
    t1, t2 = make_tenant(), make_tenant()
    f = tmp_path / "a.pdf"
    f.write_bytes(b"same bytes")
    r1 = ingest_file(conn, t1, f, [], parse=fake_ok)
    r2 = ingest_file(conn, t2, f, [], parse=fake_ok)
    assert r1.document_id != r2.document_id
    assert not r2.duplicate


def test_pages_are_stored(conn, make_tenant, tmp_path):
    t = make_tenant()
    f = tmp_path / "a.pdf"
    f.write_bytes(b"x")
    res = ingest_file(conn, t, f, [], parse=fake_ok)
    got = rows(
        "SELECT page, text FROM document_pages WHERE document_id = %s ORDER BY page",
        res.document_id,
    )
    assert got == [(1, "page one text"), (2, "page two text")]
    assert res.status == "ingested"


def test_parse_error_marks_failed_and_does_not_raise(conn, make_tenant, tmp_path):
    t = make_tenant()
    f = tmp_path / "bad.pdf"
    f.write_bytes(b"x")
    res = ingest_file(conn, t, f, [], parse=fake_fail)
    assert res.status == "failed"
    status, error, file_type = rows(
        "SELECT status, error, file_type FROM documents WHERE id = %s", res.document_id
    )[0]
    assert status == "failed"
    assert "boom" in error
    assert file_type == "pdf"


def test_unsupported_extension_is_failed(conn, make_tenant, tmp_path):
    t = make_tenant()
    f = tmp_path / "x.xyz"
    f.write_bytes(b"data")
    res = ingest_file(conn, t, f, [])
    assert res.status == "failed"


@pytest.mark.slow
def test_real_pdf_two_pages(conn, make_tenant, tmp_path):
    from reportlab.pdfgen import canvas

    t = make_tenant()
    f = tmp_path / "real.pdf"
    c = canvas.Canvas(str(f))
    for page_lines in (
        ["Termination clause"] + [f"Termination detail line {i}" for i in range(12)],
        ["Liability clause"] + [f"Liability detail line {i}" for i in range(12)],
    ):
        y = 750
        for line in page_lines:
            c.drawString(72, y, line)
            y -= 20
        c.showPage()
    c.save()
    res = ingest_file(conn, t, f, [])
    got = rows(
        "SELECT page, text FROM document_pages WHERE document_id = %s ORDER BY page",
        res.document_id,
    )
    assert [p for p, _ in got] == [1, 2]
    assert "Termination" in got[0][1] and "Liability" not in got[0][1]
    assert "Liability" in got[1][1]


@pytest.mark.slow
def test_real_corrupt_pdf_is_failed(conn, make_tenant, tmp_path):
    t = make_tenant()
    f = tmp_path / "corrupt.pdf"
    f.write_bytes(b"this is not a pdf at all" * 10)
    res = ingest_file(conn, t, f, [])
    assert res.status == "failed"