import re


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def is_relevant(chunk_text: str, snippet: str) -> bool:
    key = norm(snippet)[:50]
    return bool(key) and key in norm(chunk_text)