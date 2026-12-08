# Results

## Ingestion (2026-12-08)
Corpus: 25 CUAD v1 contracts (The Atticus Project, CC BY 4.0) + 4 synthetic samples, tenant `legal`.

| file_type | total | failed |
|-----------|-------|--------|
| pdf       | 28    | 0      |
| docx      | 1     | 0      |

Content quality: 431 pages stored, 19 near-empty pages (under 100 chars, 4.4%), average 3068 chars per page.
Worst documents: AIRTECH franchise agreement 6/16 near-empty, AURA SYSTEMS alliance agreement 5/19.

Known limits:
- "failed" only counts parser exceptions, so empty OCR output is recorded as ingested; the near-empty page count is the quality signal.
- RapidOCR returned empty results on 3 documents during the run.
- Docling dropped a few table cells during table reconstruction (logged as warnings).
- DOCX has no page numbers (all text stored on page 1).