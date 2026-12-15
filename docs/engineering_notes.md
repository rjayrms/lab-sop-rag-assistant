# 🛠️ Engineering & Debugging Log

## Bug #1: Windows UTF-8 BOM Corrupting Metadata Keys (`\ufeffsop_id`)
* **Date:** December 2026
* **Affected Component:** `src/ingest.py` → `src/embed.py` → ChromaDB Metadata
* **Symptom:** During Phase 2 embedding and retrieval verification, metadata lookups for `meta.get("sop_id")` silently fell back to default values, and ChromaDB stored the key as `'\ufeffsop_id'` instead of `'sop_id'`.
* **Root Cause:** Markdown SOP files saved on Windows included an invisible UTF-8 Byte Order Mark (`\ufeff`) before the first character of the file (`SOP_ID: ...`). Reading with standard `encoding="utf-8"` preserved the BOM prefix on the first parsed metadata key.
* **Resolution:** Updated `file_path.read_text(encoding="utf-8")` in `src/ingest.py` to `encoding="utf-8-sig"`, which automatically strips leading BOM bytes across Windows-authored Markdown files, then regenerated `chunks.json` and the ChromaDB index.

---

## Issue #2: Deprecated Embedding Model (`text-embedding-004` → `gemini-embedding-001`)
* **Date:** December 2026
* **Affected Component:** `src/embed.py` → `src/retrieve.py` (Google GenAI SDK)
* **Symptom:** Running `src/embed.py` failed with a `google.genai.errors.ClientError: 404 NOT_FOUND` error stating `models/text-embedding-004 is not found for API version v1, or is not supported for embedContent`.
* **Root Cause:** Google deprecated and retired the legacy `text-embedding-004` model in January 2026 in favor of `gemini-embedding-001`.
* **Resolution:** Updated the `model` parameter in `ai_client.models.embed_content()` across `src/embed.py` (and matching query embeddings in `src/retrieve.py`) to `"gemini-embedding-001"` and re-indexed the ChromaDB collection so document and query vectors share the same embedding space.

---

## Issue #3: Retired Generation Model (`gemini-2.5-flash` → `gemini-3.5-flash-lite`)
* **Date:** December 2026
* **Affected Component:** `src/generate.py` (Google GenAI SDK)
* **Symptom:** Initial end-to-end RAG test in `src/generate.py` failed with a `google.genai.errors.ClientError: 404 NOT_FOUND` error stating `models/gemini-2.5-flash is no longer available to new users`.
* **Root Cause:** Google deprecated `gemini-2.5-flash` for new API users in favor of `gemini-3.5-flash-lite`.
* **Resolution:** Updated `model="gemini-3.5-flash-lite"` inside `ai_client.models.generate_content()` in `src/generate.py`.

---

## Issue #4: Transient `503 UNAVAILABLE` API Spikes During Generation
* **Date:** December 2026
* **Affected Component:** `src/generate.py`
* **Symptom:** Calling `generate_content()` intermittently raised `google.genai.errors.ServerError: 503 UNAVAILABLE` due to temporary server demand spikes.
* **Root Cause:** Cloud inference endpoints experience brief high-demand windows that require client-side fault tolerance.
* **Resolution:** Wrapped `ai_client.models.generate_content()` in a 3-attempt retry loop with exponential backoff (`2s`, `4s`) for transient `503` responses, improving pipeline resilience without crashing analyst queries.

---

## Architectural Decision #5: Migration to Local Offline Ollama Stack (`nomic-embed-text` + `gemma4:12b`)
* **Date:** December 2026
* **Affected Components:** `src/embed.py`, `src/retrieve.py`, `src/generate.py`, `requirements.txt`
* **Motivation:** Cloud inference endpoints introduced model deprecation churn (`text-embedding-004`, `gemini-2.5-flash`), transient `503` availability spikes, and external API dependencies unsuitable for air-gapped or data-sensitive cGMP laboratory environments.
* **Resolution:** Migrated both vector embeddings (`nomic-embed-text`) and structured Pydantic response generation (`gemma4:12b` via `format=TroubleshootingResponse.model_json_schema()`) to local Ollama (`ollama` Python SDK), eliminating external API keys and rebuilding `data/chroma_db/` locally.

---

## Issue #6: `gemma4:12b` Empty JSON Content Under Strict Schema Mode
* **Date:** December 2026
* **Affected Component:** `src/generate.py` (Ollama `gemma4:12b`)
* **Symptom:** Passing `format=TroubleshootingResponse.model_json_schema()` to `gemma4:12b` caused the model to spend tokens in thinking mode and return an empty `response.message.content` string (`ValidationError: EOF while parsing a value`).
* **Resolution:** Set `think=False` and `format="json"` in `ollama.chat()`, added an explicit JSON structure template to the system prompt, and stripped any Markdown fences via regex before calling `TroubleshootingResponse.model_validate_json()`.

---

## Architectural Decision #7: Streamlit Analyst UI & Audit Log Export (Phase 5)
* **Date:** December 2026
* **Affected Components:** `app.py`, `requirements.txt`
* **Motivation:** Laboratory analysts in regulated cGMP environments need an intuitive, browser-based interface to query equipment SOPs, inspect exact source citations (`sop_id` and section headers), and export timestamped session records for quality documentation without relying on external cloud services.
* **Resolution:** Built `app.py` using Streamlit connected to the local FastAPI backend (`POST /ask` and `GET /health`) with split client timeouts (`5s` for health checks vs. `120s` for `gemma4:12b` inference), explicit out-of-scope guardrail alerts (`is_grounded: False`), and a one-click timestamped Markdown Audit Log export (`sop_troubleshooting_YYYYMMDD_HHMM.md`).

---

## Architectural Decision #8: Multi-Format SOP Ingestion, Upload Endpoint & Local Coding Pipe Guardrails (Phase 6)
* **Date:** December 2026
* **Affected Components:** `src/ingest.py`, `src/embed.py`, `src/api.py`, `app.py`, `requirements.txt`
* **Motivation:** Supporting controlled `.pdf` and `.docx` SOPs alongside `.md` requires table-aware parsing, sub-section chunking, incremental ChromaDB `upsert` indexing without stale revision collisions, and a browser-based upload workflow; additionally, local multi-model code generation (`Gemma` + `Qwen`) exhibited context truncation and stubbed regressions when full source files were not injected directly.
* **Resolution:** Extended `src/ingest.py` with `pymupdf4llm` and `python-docx` parsers plus overlapping sub-section chunking (`1800`/`200` chars), updated `src/embed.py` to purge stale `sop_id` vectors before deterministic `upsert`, added `POST /upload` in `src/api.py` paired with an expandable Streamlit sidebar uploader in `app.py`, and hardened the local Open WebUI builder pipe with live `PROJECT_DIR` file reading, automated Python `ast.parse()` stub detection, and a 5-stage `Gemma` fallback verification loop.

---

## Architectural Decision #9: Weighted Hybrid Retrieval (RRF) & cGMP Revision Control (Phase 6)
* **Date:** December 2026
* **Affected Components:** `src/ingest.py`, `src/retrieve.py`, `requirements.txt`
* **Motivation:** Pure dense vector search (`nomic-embed-text`) can miss exact alphanumeric instrument fault codes (e.g., `E-104`, `CAL-02`) across large SOP libraries, while unguarded vector queries risk retrieving retired or superseded SOP revisions that violate cGMP compliance.
* **Resolution:** Added `status` metadata extraction (`default="Effective"`) in `src/ingest.py`, enforced strict `where={"status": "Effective"}` ChromaDB metadata filtering in `src/retrieve.py`, and implemented weighted Reciprocal Rank Fusion (RRF) combining dense semantic search (`0.7` weight) with `rank-bm25` (`BM25Okapi`, `0.3` weight) so exact error codes rank #1 while retired documents remain excluded from analyst responses.

