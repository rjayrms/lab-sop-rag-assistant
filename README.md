# 🧪 cGMP QC Lab SOP Troubleshooting Assistant

A local, air‑gapped Retrieval‑Augmented Generation (RAG) system designed for **Quality Control (QC) Laboratories** operating under **cGMP** compliance. The assistant retrieves approved Standard Operating Procedures (`.md`, `.pdf`, `.docx`) and generates structured, citation‑backed troubleshooting procedures with strict anti‑hallucination guardrails.

![UI Preview](docs/ui_preview1.png)

---

## 🎯 Problem & Motivation

In **cGMP‑regulated QC laboratories**, instrument faults (e.g., hematology analyzer aspiration errors or centrifuge temperature alarms) and out‑of‑spec (OOS) reagent checks require strict adherence to approved SOPs:

* **High Operational Cost of Manual Lookup** – Searching multi‑page SOPs mid‑run delays batch testing and product release.
* **Data Privacy & Compliance Constraints** – Proprietary laboratory procedures cannot be sent to external cloud LLM APIs.
* **Zero Tolerance for Hallucinations** – Unverified or fabricated troubleshooting steps create severe cGMP compliance and patient safety risks.

This project solves all three constraints with a **100 % local, air‑gapped RAG pipeline** that enforces structured step‑by‑step outputs, verifiable SOP section citations, and automatic refusal of out‑of‑scope queries.

---

## 🎯 Key Features

* **100 % Local & Air‑Gapped Inference** – Powered by **Ollama** (`gemma4:12b` + `nomic-embed-text`) and **ChromaDB** – no external API calls or cloud data exposure for proprietary SOPs.
* **Multi‑Format SOP Ingestion & Live Upload (`POST /upload`)** – Supports structured `.md`, `.pdf` (via `pymupdf4llm`), and `.docx` (via `python-docx`) SOPs with table preservation, overlapping sub‑section chunking, and incremental ChromaDB upsert indexing directly from the Streamlit sidebar.
* **Hybrid Retrieval & Revision Control** – Combines weighted dense semantic search (`0.7` via `nomic-embed-text`) with BM25 keyword matching (`0.3`) via Reciprocal Rank Fusion, strictly filtered to `status="Effective"` SOPs so exact error codes rank #1 and retired revisions never leak into answers.
* **Strict cGMP Grounding & Guardrails** – Enforces structured JSON outputs (`summary`, `troubleshooting_steps`, `citations`, `is_grounded`) and automatically refuses out‑of‑scope or unsupported queries (`is_grounded: false`).
* **Audit Logging (21 CFR Part 11)** – `src/audit.py` implements an append‑only SQLite logger (`data/sop_audit_log.db`) that records query timestamp, user query, retrieved chunk IDs & SOP IDs, `is_grounded`, citations, and inference latency. The `/audits` endpoint exposes the log, and the Streamlit sidebar includes a **21 CFR Part 11 Query Audit Log** expander with a `.csv` export button.
* **Analyst‑Ready Streamlit UI & Audit Export** – Displays diagnostic summaries, numbered step‑by‑step procedures, expandable SOP section citations, real‑time backend health monitoring, audit log viewer, and one‑click `.md` Q&A audit log downloads.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A["Controlled SOPs (.md, .pdf, .docx)"] --> B["src/ingest.py • Table Parser & Sub‑Chunker"]
    B --> C["src/embed.py • nomic-embed-text Upsert"]
    C --> D[("ChromaDB Vector Store")]

    E["Streamlit UI (app.py)"] -- "POST /upload" --> B
    E -- "POST /ask" --> F["FastAPI Backend (src/api.py)"]
    F --> G["src/retrieve.py • Hybrid Search (0.7 Vector + 0.3 BM25 + RRF)"]
    G <--> D
    G --> H["src/generate.py • gemma4:12b JSON (temp=0.0)"]
    H --> E

    I["src/audit.py • SQLite Audit Logger"] --> F
    I --> E
```

---

## 📊 Evaluation Benchmarks

Evaluated against a 7‑query cGMP laboratory benchmark (`evals/run_eval.py`) covering in‑scope equipment faults (`SOP‑EQ‑008`), reagent/QC release failures (`SOP‑QC‑014`), and out‑of‑scope negative controls:

| Metric | Score | Description |
| :--- | :--- | :--- |
| **Grounding Accuracy** | **85.71 %** | Correctly distinguishes SOP‑supported faults from out‑of‑scope queries (`is_grounded` flag) |
| **Citation Accuracy** | **80.0 %** | Accurately cites exact `sop_id` and section headers without fabricating references |

---

## 🚀 Roadmap & Progress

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

## ⚙️ Local Setup

### 1. Prerequisites
* Python 3.11+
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

## 🧪 Test Suite

Run the unit and integration tests with:

```bash
python -m pytest -v
```

All tests (`tests/test_audit.py`, `tests/test_api.py`) should pass (`3 passed`).

---

## 📁 Project Structure

```text
lab-sop-rag-assistant/
├── app.py                   # Streamlit analyst UI, chat, SOP upload, health monitor, audit log viewer, markdown export
├── requirements.txt         # Python dependencies
├── chroma_db/               # Local vector index (auto‑generated on embed, gitignored)
├── data/
│   ├── raw_sops/            # Controlled SOP files (.md, .pdf, .docx)
│   └── sop_audit_log.db     # SQLite audit log (created on first run)
├── docs/
│   ├── engineering_notes.md # Architecture & engineering log
│   └── ui_preview1.png      # Streamlit interface screenshot
├── evals/
│   └── run_eval.py          # Grounding & citation accuracy benchmark script
├── src/
│   ├── api.py               # FastAPI server (/health, /ask, /upload, /audits)
│   ├── embed.py             # Ollama nomic-embed-text & ChromaDB upsert indexing
│   ├── generate.py          # Gemma 4 structured JSON generation & guardrails
│   ├── ingest.py            # Multi‑format SOP parser (.md, .pdf, .docx) & chunker
│   ├── retrieve.py          # Hybrid BM25 + ChromaDB vector search (RRF)
│   └── audit.py             # Append‑only SQLite audit logger
├── tests/
│   ├── test_audit.py        # Unit tests for audit logger
│   └── test_api.py          # Integration tests for /ask and /audits
└── PROJECT_CONTEXT.md       # Updated project overview & status
```

---

*This `README.md` reflects the current state of the `lab-sop-rag-assistant` codebase as of the latest commit.*

---

## 🔒 Copyright & Proprietary Notice

Copyright © 2026 **Ralph Justin Ramos**. All rights reserved.

This repository is made publicly visible solely for portfolio, educational review, and evaluation purposes. No license or permission is granted to copy, reproduce, modify, distribute, or use any part of this codebase or its architecture in commercial or non-commercial projects without prior written permission from the author.
