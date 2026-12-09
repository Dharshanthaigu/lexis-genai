import re

from lexis.index.builder import embed, vec_literal

ACTIVE = "(SELECT id FROM index_versions WHERE is_active)"
FILTER = f"tenant_id = %s AND acl_tags && %s AND index_version_id = {ACTIVE}"


def bm25(conn, tenant_id, acl_tags, question, k=10) -> list[int]:
    terms = re.findall(r"[A-Za-z0-9]+", question)
    query = " or ".join(terms)  # OR semantics: rank by how many terms match
    rows = conn.execute(
        "SELECT id FROM chunks, websearch_to_tsquery('english', %s) q "
        f"WHERE {FILTER} AND tsv @@ q ORDER BY ts_rank_cd(tsv, q) DESC LIMIT %s",
        (query, tenant_id, acl_tags, k),
    ).fetchall()
    return [r[0] for r in rows]

def dense(conn, tenant_id, acl_tags, question, k=10) -> list[int]:
    qvec = vec_literal(embed([question])[0])
    rows = conn.execute(
        f"SELECT id FROM chunks WHERE {FILTER} ORDER BY embedding <=> %s::vector LIMIT %s",
        (tenant_id, acl_tags, qvec, k),
    ).fetchall()
    return [r[0] for r in rows]


def rrf(lists: list[list[int]], k: int = 10, c: int = 60) -> list[int]:
    scores: dict[int, float] = {}
    for ranked in lists:
        for rank, cid in enumerate(ranked, start=1):
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (c + rank)
    return sorted(scores, key=scores.get, reverse=True)[:k]


def hybrid(conn, tenant_id, acl_tags, question, k=10) -> list[int]:
    return rrf(
        [
            bm25(conn, tenant_id, acl_tags, question, 50),
            dense(conn, tenant_id, acl_tags, question, 50),
        ],
        k,
    )