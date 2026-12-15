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
* **Strict cGMP Grounding & Guardrails:** Enforces structured JSON outputs (`summary`, `troubleshooting_steps`, `citations`, `is_grounded`) and automatically refuses out-of-scope or unsupported queries (`is_grounded: false`).
* **Analyst-Ready Streamlit UI & Audit Export:** Displays diagnostic summaries, numbered step-by-step procedures, expandable SOP section citations, real-time backend health monitoring, and one-click `.md` Q&A audit log downloads.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A["Controlled SOPs (.md, .pdf, .docx)"] --> B["src/ingest.py • Table Parser & Chunker"]
    B --> C["src/embed.py • nomic-embed-text Upsert"]
    C --> D[("ChromaDB Vector Store")]

    E["Streamlit UI (app.py)"] -- "POST /upload" --> B
    E -- "POST /ask" --> F["FastAPI Backend (src/api.py)"]
    F --> G["src/retrieve.py • Top-K Search"]
    G <--> D
    G --> H["src/generate.py • gemma4:12b JSON"]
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

* [x] **Phase 1 — Ingestion & Chunking (`src/ingest.py`):** Section-aware Markdown parser preserving SOP ID, title, instrument, and effective date metadata.
* [x] **Phase 2 — Local Embeddings & Vector Store (`src/embed.py`):** Local vector indexing using `nomic-embed-text` and persistent ChromaDB storage.
* [x] **Phase 3 — Grounded Generation (`src/generate.py`):** Schema-enforced JSON troubleshooting responses via `gemma4:12b` (`think=False`) with out-of-scope refusal guardrails.
* [x] **Phase 4 — FastAPI Backend & Evaluation Suite (`src/api.py`, `evals/run_eval.py`):** REST endpoints (`/health`, `/ask`) and automated grounding/citation benchmarking.
* [x] **Phase 5 — Streamlit Analyst UI (`app.py`):** Interactive chat interface with numbered procedures, citation cards, health checks, and `.md` audit log export.

---

## 🔮 Future Enhancements (Production cGMP Scaling)

To transition this prototype from structured Markdown SOPs to full-scale controlled laboratory document libraries, the Phase 6 production roadmap tracks:

* [x] **Interactive SOP Upload Pipeline (`POST /upload`):** Streamlit sidebar file uploader (`st.file_uploader`) paired with a FastAPI ingestion endpoint for incremental `.pdf`, `.docx`, and `.md` indexing via deterministic ChromaDB `upsert` operations.
* [x] **Multi-Format & Table-Aware Parsing:** Integrated `PyMuPDF4LLM` and `python-docx` to extract official controlled SOPs while preserving troubleshooting decision tables.
* [x] **Sub-Section Chunking with Parent Metadata:** Automatic splitting of long SOP sections (>2,000 characters) into overlapping sub-chunks while inheriting parent `sop_id` and `section` metadata.
* [x] **Hybrid Retrieval (BM25 + Vector Search):** Combined dense semantic embeddings (`nomic-embed-text`) with `BM25Okapi` keyword matching via Reciprocal Rank Fusion (RRF) so exact instrument error codes (e.g., `E-104`, `CAL-02`) rank #1 across large corpora.
* [x] **cGMP Revision & Effective-Date Control:** Enforce metadata filtering (`status="Effective"`) so retired SOP revisions cannot leak into active troubleshooting steps.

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
├── data/
│   └── raw_sops/            # Controlled SOP source documents (.md, .pdf, .docx)
├── docs/
│   ├── engineering_notes.md # Architectural decisions & troubleshooting log
│   └── ui_preview.png       # Application screenshot
├── evals/
│   └── run_eval.py          # Grounding & citation accuracy benchmark script
└── src/
    ├── api.py               # FastAPI server (/health, /ask, /upload)
    ├── embed.py             # Ollama nomic-embed-text & ChromaDB upsert indexing
    ├── generate.py          # Gemma 4 structured JSON generation & guardrails
    ├── ingest.py            # Multi-format SOP parser (.md, .pdf, .docx) & chunker
    └── retrieve.py          # Hybrid BM25 + ChromaDB vector search (Reciprocal Rank Fusion)
```
