from uuid import uuid4

import psycopg
import pytest

from lexis.settings import get_settings


@pytest.fixture
def conn():
    with psycopg.connect(get_settings().database_url) as c:
        yield c


@pytest.fixture
def make_tenant():
    created = []

    def _make() -> int:
        with psycopg.connect(get_settings().database_url, autocommit=True) as c:
            tid = c.execute(
                "INSERT INTO tenants (name) VALUES (%s) RETURNING id",
                (f"test-{uuid4().hex[:8]}",),
            ).fetchone()[0]
        created.append(tid)
        return tid

    yield _make
    with psycopg.connect(get_settings().database_url, autocommit=True) as c:
        for tid in created:
            c.execute("DELETE FROM documents WHERE tenant_id = %s", (tid,))
            c.execute("DELETE FROM tenants WHERE id = %s", (tid,))