import json
import random
import re
from pathlib import Path

import psycopg

from lexis.settings import get_settings

CUAD = Path(r"C:\dev\cuad\CUAD_v1\CUAD_v1.json")
OUT = Path("eval/golden.jsonl")
TEMPLATES = {
    "Parties": "Who are the parties to this agreement?",
    "Governing Law": "Which law governs this agreement?",
    "Agreement Date": "On what date was this agreement made?",
    "Expiration Date": "When does this agreement expire?",
    "Renewal Term": "What is the renewal term of this agreement?",
    "Termination For Convenience": "Can a party terminate this agreement for convenience?",
    "Cap On Liability": "Is there a cap on liability under this agreement?",
    "Anti-Assignment": "Are there restrictions on assigning this agreement?",
    "Audit Rights": "Does either party have audit rights?",
    "Exclusivity": "Does this agreement grant exclusivity?",
}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


data = json.loads(CUAD.read_text(encoding="utf-8"))["data"]
by_title = {norm(d["title"]): d for d in data}
answerable, unanswerable, matched, total_snippets, found = [], [], 0, 0, 0

with psycopg.connect(get_settings().database_url) as conn:
    docs = conn.execute("SELECT id, source_name FROM documents").fetchall()
    for doc_id, name in docs:
        entry = by_title.get(norm(Path(name).stem))
        if entry is None:
            continue
        matched += 1
        pages = conn.execute(
            "SELECT text FROM document_pages WHERE document_id = %s", (doc_id,)
        ).fetchall()
        text = norm(" ".join(t for (t,) in pages))
        stem = Path(name).stem
        for para in entry["paragraphs"]:
            for qa in para["qas"]:
                m = re.search(r'related to "([^"]+)"', qa["question"])
                cat = m.group(1) if m else qa["id"].rsplit("__", 1)[-1]
                if cat not in TEMPLATES:
                    continue
                question = f"For the agreement '{stem}': {TEMPLATES[cat]}"
                if qa.get("is_impossible") or not qa["answers"]:
                    unanswerable.append(
                        {"question": question, "type": "unanswerable", "doc": None,
                         "snippet": None, "category": cat, "scope": name}
                    )
                    continue
                snippet = " ".join(qa["answers"][0]["text"].split())[:150]
                total_snippets += 1
                if len(norm(snippet)) >= 40 and norm(snippet)[:50] in text:
                    found += 1
                    answerable.append(
                        {"question": question,
                         "type": "exact" if len(snippet) < 60 else "clause",
                         "doc": name, "snippet": snippet, "category": cat}
                    )

print(f"documents matched to CUAD labels: {matched}/{len(docs)}")
print(f"answer snippets found in parsed text: {found}/{total_snippets}")
print(f"candidates: {len(answerable)} answerable, {len(unanswerable)} unanswerable")
if matched == 0:
    print("no title matches; example titles:", [d["title"] for d in data[:2]], [n for _, n in docs[:2]])

rng = random.Random(7)
picked = rng.sample(answerable, min(40, len(answerable))) + rng.sample(
    unanswerable, min(10, len(unanswerable))
)
OUT.parent.mkdir(exist_ok=True)
with OUT.open("w", encoding="utf-8") as f:
    for i, row in enumerate(picked, 1):
        f.write(json.dumps({"id": f"q{i}", **row}, ensure_ascii=False) + "\n")
print(f"wrote {len(picked)} questions to {OUT}")