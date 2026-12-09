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

## Golden set (2026-12-08)
Source: CUAD v1 expert annotations (CC BY 4.0), 10 clause categories, questions scoped to one agreement.
55 questions: 40 answerable, 10 no-clause unanswerable, 5 out-of-corpus unanswerable.
Parser alignment: 154/159 answer snippets found in parsed text (96.9%).
Kept 119 candidates after also dropping 35 snippets under 40 chars (too generic to label a chunk).
Limits: "no clause" differs from "not in corpus"; questions name the agreement, which eases retrieval.

## Retrieval baselines (2026-12-09, 40 labelled questions, tenant legal)
Metrics: hit@5 / MRR / nDCG@10. Relevance: chunk contains the first 50 normalised chars of the CUAD snippet.

| method | v3: plain chunks | v7: title-prefixed chunks |
|--------|------------------|---------------------------|
| bm25   | 0.150 / 0.099 / 0.124 | 0.275 / 0.229 / 0.274 |
| dense  | 0.300 / 0.227 / 0.264 | 0.375 / 0.276 / 0.344 |
| hybrid | 0.275 / 0.175 / 0.219 | 0.500 / 0.267 / 0.349 |

Spot check: not yet done (planned: q14, q27, q4, q2, q10, q1, q9, q42, q43, q44).
Incident: bm25 scored 0.000 first because websearch_to_tsquery ANDs all terms; fixed by OR-ing tokens.
Incident: isolation test cleanup violated one_active_index; fixed by clearing flags before setting one.
Finding: title-prefixed chunks lifted every method; hybrid best on hit@5.
Isolation: leak test passes for bm25, dense and wrong-ACL queries.
Limits: question text names the agreement and (in v7) so do the chunks, so gains are overstated; few-point differences on 40 questions are noise.