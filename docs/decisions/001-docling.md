# ADR 001: Docling for document parsing
Date: 2026-12-08
Options: Docling, pypdf plus python-docx plus bs4, unstructured.
Decision: Docling behind a Parser interface (PDF, DOCX, HTML, layout, tables, OCR in one library).
Why: layout-aware tables come out as Markdown, page provenance is available, OCR is built in.
Timings (warm): text PDF 20.9s, scanned PDF 10.7s (about 5s/page OCR), DOCX 0.0s. First run is slower (model download and load, 185s).
Findings:
- Very sparse pages can be merged into one text item on another page.
- List enumerators ("2.", "4.") are stripped from list items.
- OCR is noisy ("Agreement" read as "Agreernent"), so citation checks need fuzzy matching.
- Parsing is too slow for a request path; use a worker or queue (Project 3).
Cost: heavy install (torch, transformers, opencv). Revisit trigger: if the deploy image or cold start is too big, evaluate docling-slim or a lighter adapter.