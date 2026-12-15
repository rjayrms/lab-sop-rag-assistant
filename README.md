# 🧪 cGMP QC Lab SOP Troubleshooting Assistant

A local, air-gapped Retrieval-Augmented Generation (RAG) system designed for **Quality Control (QC) Laboratories** operating under **cGMP** compliance. The assistant retrieves approved Standard Operating Procedures (`.md`, `.pdf`, `.docx`) and generates structured, citation-backed troubleshooting procedures with strict anti-hallucination guardrails.

![UI Preview](docs/ui_preview1.png)

---

## 🎯 Problem & Motivation

In **cGMP-regulated Quality Control (QC) laboratories**, instrument faults (such as hematology analyzer aspiration errors or centrifuge temperature alarms) and out-of-specification (OOS) reagent checks require strict adherence to approved Standard Operating Procedures (SOPs):

* **High Operational Cost of Manual Lookup:** Searching multi-page SOPs mid-run delays batch testing and product release.
* **Data Privacy & Compliance Constraints:** Proprietary laboratory procedures cannot be sent to external cloud LLM APIs.
* **Zero Tolerance for Hallucinations:** Unverified or fabricated troubleshooting steps create severe cGMP compliance and patient safety risks.

This project solves all three constraints with a **100% local, air-gapped RAG pipeline** that enforces structured step-by-step outputs, verifiable SOP section citations, and automatic refusal of out-of-scope queries.

---

## 🎯 Key Features

* **100% Local & Air-Gapped Inference:** Powered by **Ollama** (`gemma4:12b` + `nomic-embed-text`) and **ChromaDB**—zero external API calls or cloud data exposure for proprietary laboratory SOPs.
* **Multi-Format SOP Ingestion & Live Upload (`POST /upload`):** Supports structured `.md`, `.pdf` (`PyMuPDF4LLM`), and `.docx` (`python-docx`) SOPs with table preservation, overlapping sub-section chunking, and incremental ChromaDB `upsert` indexing directly from the Streamlit sidebar.
* **Hybrid Retrieval & Revision Control:** Combines weighted dense semantic search (`0.7` via `nomic-embed-text`) with `BM25Okapi` keyword matching (`0.3`) via Reciprocal Rank Fusion (RRF), strictly filtered to `status="Effective"` SOPs so exact error codes rank #1 and retired revisions never leak into answers.
* **Strict cGMP Grounding & Guardrails:** Enforces structured JSON outputs (`summary`, `troubleshooting_steps`, `citations`, `is_grounded`) and automatically refuses out-of-scope or unsupported queries (`is_grounded: false`).
* **Analyst-Ready Streamlit UI & Audit Export:** Displays diagnostic summaries, numbered step-by-step procedures, expandable SOP section citations, real-time backend health monitoring, and one-click `.md` Q&A audit log downloads.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A["Controlled SOPs (.md, .pdf, .docx)"] --> B["src/ingest.py • Table Parser & Sub-Chunker"]
    B --> C["src/embed.py • nomic-embed-text Upsert"]
    C --> D[("ChromaDB Vector Store")]

    E["Streamlit UI (app.py)"] -- "POST /upload" --> B
    E -- "POST /ask" --> F["FastAPI Backend (src/api.py)"]
    F --> G["src/retrieve.py • Hybrid Search (0.7 Vector + 0.3 BM25 + Effective Filter)"]
    G <--> D
    G --> H["src/generate.py • gemma4:12b JSON (temp=0.0)"]
    H --> E
```

---

## 📊 Evaluation Benchmarks

Evaluated against a 7-query cGMP laboratory benchmark (`evals/run_eval.py`) covering in-scope equipment faults (`SOP-EQ-008`), reagent/QC release failures (`SOP-QC-014`), and out-of-scope negative controls:

| Metric | Score | Description |
| :--- | :--- | :--- |
| **Grounding Accuracy** | **85.71%** | Correctly distinguishes SOP-supported faults from out-of-scope queries (`is_grounded` flag) |
| **Citation Accuracy** | **80.0%** | Accurately cites exact `sop_id` and section headers without fabricating references |

---

## 🚀 Roadmap & Progress

* [x] **Phase 1 — Ingestion & Chunking:** Built a section-aware parser capturing SOP identifiers, titles, instruments, and effective dates.
* [x] **Phase 2 — Vector Store:** Set up local semantic indexing with persistent ChromaDB storage.
* [x] **Phase 3 — Guardrailed Generation:** Enforced structured JSON outputs with automatic refusal for unsupported queries.
* [x] **Phase 4 — API & Evaluation:** Added REST endpoints and automated grounding and citation benchmarks.
* [x] **Phase 5 — Analyst UI:** Created an interactive web interface with numbered procedures, citation cards, health status checks, and Markdown log exports.
* [x] **Phase 6 — Production Scaling:** Added live sidebar file uploads, PDF/DOCX table extraction, overlapping sub-chunking, weighted Hybrid Search (`0.7` vector + `0.3` BM25 via RRF), and active `Effective` status filtering.

---

## 🔮 Future Enhancements (Enterprise cGMP Readiness)

With core multi-format ingestion, hybrid search, and revision filtering complete, future iterations target enterprise quality management integration:

* [ ] **Role-Based Access Control (RBAC):** Separate standard analyst query access from QA administrator privileges for uploading, superseding, or retiring controlled SOP revisions.
* [ ] **Tamper-Evident Audit Database:** Persist all troubleshooting queries, timestamps, retrieved chunk IDs, and generated JSON payloads into an immutable SQLite/PostgreSQL audit log for 21 CFR Part 11 readiness.
* [ ] **Expanded Multi-Document Evaluation Suite:** Scale `evals/run_eval.py` beyond 7 baseline queries to benchmark cross-SOP reasoning, multi-page PDF troubleshooting matrices, and superseded-version conflict tests.
* [ ] **Automated Document Lifecycle Sync:** Watch a controlled network folder or document management system (DMS) webhook to automatically re-index newly approved SOP revisions and archive retired ones.

---

## ⚙️ Local Setup

### 1. Prerequisites
* Python 3.11+
* [Ollama](https://ollama.com) installed locally with the following models pulled:
  ```bash
  ollama pull gemma4:12b
  ollama pull nomic-embed-text
  ```

### 2. Installation
```bash
git clone https://github.com/rjayrms/lab-sop-rag-assistant
cd lab-sop-rag-assistant
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Build Initial Vector Index
```bash
python src/ingest.py
python src/embed.py
```

### 4. Run Backend & Analyst UI
Open two terminals inside `lab-sop-rag-assistant` (with `.venv` activated):

* **Terminal 1 (FastAPI Backend):**
  ```bash
  uvicorn src.api:app --reload
  ```
* **Terminal 2 (Streamlit UI):**
  ```bash
  streamlit run app.py
  ```

---

## 📁 Project Structure

```text
lab-sop-rag-assistant/
├── app.py                   # Streamlit analyst UI, sidebar SOP uploader & audit export
├── requirements.txt         # Python dependencies
├── chroma_db/               # Local vector index (auto-generated on embed, gitignored)
├── data/
│   └── raw_sops/            # Controlled SOP files (.md, .pdf, .docx)
├── docs/
│   ├── engineering_notes.md # Architecture & engineering log
│   └── ui_preview1.png      # Streamlit interface screenshot
├── evals/
│   └── run_eval.py          # Grounding & citation accuracy benchmark script
└── src/
    ├── api.py               # FastAPI server (/health, /ask, /upload)
    ├── embed.py             # Ollama nomic-embed-text & ChromaDB upsert indexing
    ├── generate.py          # Gemma 4 structured JSON generation & guardrails
    ├── ingest.py            # Multi-format SOP parser (.md, .pdf, .docx) & chunker
    └── retrieve.py          # Hybrid BM25 + ChromaDB vector search (Reciprocal Rank Fusion)
```
