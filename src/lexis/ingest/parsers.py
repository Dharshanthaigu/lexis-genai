from pathlib import Path

Page = tuple[int, str]
SUPPORTED = {".pdf", ".docx", ".html"}


class ParseError(Exception):
    """The single failure type the pipeline sees."""


_converter = None


def _get_converter():
    global _converter
    if _converter is None:
        from docling.document_converter import DocumentConverter  # lazy: heavy import

        _converter = DocumentConverter()
    return _converter


def _docling_parse(path: Path) -> list[Page]:
    try:
        doc = _get_converter().convert(path).document
        buckets: dict[int, list[str]] = {}
        for item, _level in doc.iterate_items():
            if type(item).__name__ == "TableItem":
                text = item.export_to_markdown(doc=doc)
            else:
                text = getattr(item, "text", "") or ""
            if not text.strip():
                continue
            prov = getattr(item, "prov", None)
            page = prov[0].page_no if prov else 1  # DOCX has no pages -> page 1
            buckets.setdefault(page, []).append(text)
        for p in doc.pages:
            buckets.setdefault(p, [])  # keep blank pages so numbers match the source
    except Exception as exc:
        raise ParseError(f"docling failed: {exc}") from exc
    if not any(buckets.values()):
        raise ParseError("no pages extracted")
    return [(p, "\n\n".join(parts)) for p, parts in sorted(buckets.items())]


def parse_file(path: Path) -> list[Page]:
    path = Path(path)
    if path.suffix.lower() not in SUPPORTED:
        raise ParseError(f"unsupported file type: {path.suffix or 'none'}")
    return _docling_parse(path)