# PROJECT_CONTEXT.md

## 1. System Overview

The **cGMP QC Lab SOP Troubleshooter** is a fully local, air‑gapped Retrieval‑Augmented Generation (RAG) system that:

| Layer | Responsibility |
|-------|----------------|
| **Ingestion** | `src/ingest.py` parses `.md`, `.pdf` (via `pymupdf4llm`), and `.docx` (via `python-docx`) SOPs, extracts structured metadata (SOP ID, title, instrument, effective date), and splits documents into overlapping chunks. |
| **Embedding** | `src/embed.py` uses the Ollama `nomic-embed-text` model to embed each chunk and upserts the vectors into a persistent **ChromaDB** store. |
| **Retrieval** | `src/retrieve.py` performs a hybrid search: a weighted dense vector query (0.7) combined with BM25 keyword matching (0.3) via Reciprocal Rank Fusion, filtered to `status="Effective"` SOPs. |
| **Generation** | `src/generate.py` calls the Ollama `gemma4:12b` model to produce a strict JSON payload (`summary`, `troubleshooting_steps`, `citations`, `is_grounded`). |
| **API** | `src/api.py` exposes `/health`, `/ask`, `/upload`, **and `/audits`** endpoints. |
| **Audit Logging** | `src/audit.py` implements an append‑only SQLite audit logger (`data/sop_audit_log.db`) that records query timestamp, user query, retrieved chunk IDs & SOP IDs, `is_grounded`, citations, and inference latency. |
| **UI** | `app.py` (Streamlit) provides a chat interface, SOP upload sidebar, health monitoring, audit log viewer, and markdown export. |

The end‑to‑end flow for a user query is:

1. **Upload SOP** → Sidebar → `POST /upload` → Ingestion → Embedding → ChromaDB.
2. **Ask Question** → `POST /ask` → Retrieval → Generation → JSON → UI formatting → Chat display.
3. **Audit Log** → `GET /audits` → `app.py` displays recent queries and allows CSV export.

## 2. Tech Stack (from `requirements.txt`)

| Package | Purpose |
|---------|---------|
| `chromadb` | Vector store |
| `ollama` | Local LLM & embedding models |
| `pydantic` | Data validation |
| `fastapi` | API framework |
| `uvicorn` | ASGI server |
| `streamlit` | Web UI |
| `requests` | HTTP client |
| `pymupdf4llm` | PDF parsing for ingestion |
| `python-docx` | DOCX parsing & generation |
| `python-multipart` | File upload handling |
| `rank_bm25` | BM25 keyword scoring |

## 3. File Map & Key Data Structures

| File | Purpose | Public Functions / Signatures |
|------|---------|--------------------------------|
| `app.py` | Streamlit UI, chat, SOP upload, health check, audit log viewer, markdown export | `fetch_health() -> Dict[str, Any]`<br>`fetch_recent_audits(limit: int = 25) -> List[Dict[str, Any]]`<br>`format_troubleshooting_response(result: Dict[str, Any]) -> str`<br>`render_metadata(metadata: Dict[str, Any]) -> None` |
| `src/api.py` | FastAPI backend | `AskRequest(BaseModel): query: str, top_k: int = 3`<br>`GET /health`<br>`POST /ask`<br>`POST /upload`<br>`GET /audits` |
| `src/audit.py` | Append‑only SQLite audit logger | `init_audit_db(db_path: Path = DEFAULT_AUDIT_DB) -> None`<br>`log_query(query: str, chunk_ids: List[str], sop_ids: List[str], is_grounded: bool, citations: List[Citation], inference_latency_ms: int, db_path: Path = DEFAULT_AUDIT_DB, timestamp_utc: str | None = None) -> int`<br>`get_recent_audits(limit: int = 50, db_path: Path = DEFAULT_AUDIT_DB) -> List[Dict[str, Any]]` |
| `src/generate.py` | LLM generation logic | `generate_answer(query: str, top_k: int = 3, model_name: str = "gemma4:12b") -> TroubleshootingResponse` |
| `src/ingest.py` | SOP parsing & chunking | `parse_sop_file(file_path: Path, override_meta: Optional[Dict] = None) -> List[Dict]` |
| `src/embed.py` | Vector upsert | `upsert_chunks(chunks: List[Dict], db_path: str = "data/chroma_db", collection_name: str = "lab_sops") -> int` |
| `src/retrieve.py` | Hybrid retrieval | `retrieve_sops(query: str, top_k: int = 3, db_path: str = "data/chroma_db", collection_name: str = "lab_sops", rrf_k: int = 60) -> List[Dict[str, Any]]` |
| `tests/test_audit.py` | Unit tests for audit logger | `test_log_and_retrieve_query_audit(tmp_path)`<br>`test_get_recent_audits_missing_db_returns_empty(tmp_path)` |
| `tests/test_api.py` | Integration tests for `/ask` and `/audits` | `test_ask_and_audit(client, tmp_path)` |

**Session State Keys (Streamlit)**

- `messages` – list of chat messages (`{"role": str, "content": str, "metadata"?: dict}`)
- `top_k` – integer slider value (default 3)
- `last_health_check` – `datetime` of the most recent health check
- `audit_log` – list of recent audit records (used by the audit log viewer)

## 4. Current Status & Next Hardening Priorities

| Feature | Status | Notes |
|---------|--------|-------|
| **Ingestion & Indexing** | ✅ Completed | SOPs can be uploaded and indexed into ChromaDB. |
| **Retrieval** | ✅ Completed | Hybrid BM25 + vector search with RRF weighting. |
| **Generation** | ✅ Completed | `gemma4:12b` produces grounded JSON responses. |
| **API** | ✅ Completed | `/health`, `/ask`, `/upload`, **and `/audits`** endpoints operational. |
| **Audit Logging** | ✅ Completed | `src/audit.py` records every query; `/audits` endpoint returns recent logs. |
| **UI** | ✅ Completed | Chat, SOP upload, health monitor, audit log viewer, markdown export all functional. |
| **Unit & Integration Tests** | ✅ Completed | `tests/test_audit.py` and `tests/test_api.py` pass (`3 passed`). |
| **Security & Hardening** | 🔜 Planned | Add authentication, input sanitization, HTTPS, and stricter file validation. |
| **Performance** | 🔜 Planned | Benchmark retrieval latency, tune RRF weights, and add caching. |
| **Documentation** | 🔜 Planned | Expand README with developer guide and SOP ingestion workflow. |

--- 

*This `PROJECT_CONTEXT.md` reflects the current state of the `lab-sop-rag-assistant` codebase as of the latest commit.*

--- 