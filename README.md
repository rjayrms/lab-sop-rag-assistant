# 🧪 Lab SOP & Instrument Troubleshooting Assistant (RAG)

> **Status:** ✅ Complete (Phase 5 Complete — Streamlit Analyst UI & Audit Log Export Built)


## 📖 About
A citation-grounded Retrieval-Augmented Generation (RAG) assistant designed for cGMP Quality Control (QC) laboratory workflows. This tool enables lab analysts to quickly query Standard Operating Procedures (SOPs) and instrument troubleshooting manuals with strict source citations to reduce out-of-specification (OOS) investigation and equipment downtime.

---

## ⚠️ Problem
Laboratory personnel frequently spend valuable time locating and interpreting SOPs during troubleshooting events.

Delays in identifying the correct procedure can increase instrument downtime, extend turnaround times, and contribute to workflow bottlenecks.

This project aims to provide rapid, citation-based access to approved procedures while maintaining traceability and compliance.

---

## 🎯 Project Goals
* **Zero-Hallucination Grounding:** Every troubleshooting step returned by the assistant is strictly anchored to verified SOP document IDs, revisions, and section headers.
* **Domain-Aware Chunking:** Preserves SOP metadata (`sop_id`, `title`, `instrument`, `effective_date`, `section`) during document ingestion rather than relying on naive fixed-character splitting.
* **End-to-End Architecture:** Built backend-first using Python, ChromaDB, Ollama, FastAPI, Pydantic, and Streamlit.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Offline ["1. Offline Ingestion & Indexing Pipeline"]
        A["📄 Raw QC SOPs & Manuals<br/>(data/raw_sops/*.md)"] --> B["⚙️ Section & Metadata Parser<br/>(src/ingest.py)"]
        B --> C["📦 Structured Chunks + Metadata<br/>(data/processed/chunks.json)"]
        C --> D["🧠 Local Embedding Model<br/>(Ollama: nomic-embed-text)"]
        D --> E[("🗄️ ChromaDB Vector Store<br/>(data/chroma_db/)")]
    end

    subgraph Online ["2. Real-Time Troubleshooting & Citation Pipeline"]
        F["🧑‍🔬 Lab Analyst Query<br/>(Streamlit UI → FastAPI)"] --> G["🔍 Semantic Search<br/>(src/retrieve.py)"]
        E <-->|"Top-K Matching SOP Sections"| G
        G --> H["🤖 Local Grounded Generation<br/>(Ollama: gemma4:12b + Pydantic Schema)"]
        H --> I["✅ Verified Response<br/>(Troubleshooting Steps + SOP ID & Section Citations)"]
    end

    style Offline fill:#f8fafc,stroke:#94a3b8,stroke-width:1px
    style Online fill:#f0fdf4,stroke:#86efac,stroke-width:1px
```
---

## 🖥️ UI Preview

![cGMP QC Lab Troubleshooter Streamlit UI](docs/ui_preview.png)

---

## 📂 Project Structure

```text
lab-sop-rag-assistant/
├── data/
│   ├── raw_sops/            # Markdown QC SOPs & instrument troubleshooting guides
│   ├── processed/           # Parsed JSON chunks (gitignored)
│   └── chroma_db/           # Persistent ChromaDB vector store (gitignored)
├── docs/
│   └── engineering_notes.md # Debugging log & architectural decisions
├── evals/
│   └── run_eval.py          # Automated retrieval & grounding benchmark
├── src/
│   ├── ingest.py            # Section-aware SOP parser
│   ├── embed.py             # Local Ollama vector indexer
│   ├── retrieve.py          # Top-K semantic vector search
│   ├── generate.py          # Pydantic-grounded Gemma 4 generator
│   └── api.py               # FastAPI /health and /ask endpoints
├── app.py                   # Streamlit analyst UI & Markdown audit log exporter
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🛠️ Tech Stack
* **Language:** Python 3.11+
* **Vector Database:** ChromaDB
* **LLM & Embeddings (Local Offline):** Ollama (`nomic-embed-text`, `gemma4:12b`)
* **Backend API:** FastAPI + Uvicorn + Pydantic
* **Frontend UI:** Streamlit

---

## 🚀 Roadmap & Progress
- [x] **Phase 1: Data & Ingestion** — Created sample QC SOPs (`SOP-QC-014`, `SOP-EQ-008`) and built UTF-8 BOM-safe section-level metadata parser (`src/ingest.py`).
- [x] **Phase 2: Vector Storage & Retrieval** — Embedded processed chunks locally using Ollama (`nomic-embed-text`) into ChromaDB (`src/embed.py`) and built top-K semantic search (`src/retrieve.py`).
- [x] **Phase 3: Citation-Grounded Generation** — Connected retrieved context to local `gemma4:12b` via Ollama with strict Pydantic output schemas (`src/generate.py`).
- [x] **Phase 4: API & Evaluation** — Exposed FastAPI endpoints (`src/api.py`) and built automated retrieval/citation accuracy benchmarks (`evals/run_eval.py` — 85.7% grounding, 80.0% citation accuracy).
- [x] **Phase 5: Frontend UI** — Built an interactive analyst interface in Streamlit (`app.py`) with live backend health checks, adjustable Top-K retrieval, expandable SOP citations, out-of-scope guardrail alerts, and Markdown audit log export.

---

## 🔮 Future Enhancements (Production cGMP Scaling)

To transition this prototype from structured Markdown SOPs to full-scale controlled laboratory document libraries, the next development phase focuses on:

* **Interactive SOP Upload Pipeline (`POST /upload`):** Add a Streamlit sidebar file uploader (`st.file_uploader`) paired with a FastAPI ingestion endpoint for incremental `.pdf`, `.docx`, and `.md` indexing via deterministic ChromaDB `upsert` operations.
* **Multi-Format & Table-Aware Parsing:** Integrate `PyMuPDF4LLM` and `python-docx` to extract official controlled SOPs while preserving troubleshooting decision tables and stripping repeated page headers and footers.
* **Sub-Section Chunking with Parent Metadata:** Split long, multi-page SOP sections into overlapping ~500-token sub-chunks while inheriting parent `sop_id`, `revision`, and `section` metadata.
* **Hybrid Retrieval (BM25 + Vector Search):** Combine dense semantic embeddings with BM25 keyword matching so exact instrument error codes (e.g., `E-104`) and SOP IDs rank accurately across large corpora.
* **cGMP Revision & Effective-Date Control:** Enforce metadata filtering (`status="Effective"`) and automatically supersede prior document revisions upon upload so retired procedures are never retrieved.

---

## ⚙️ Local Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/rjayrms/lab-sop-rag-assistant
   cd lab-sop-rag-assistant
   ```

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Ensure Ollama models are pulled locally:**
   ```powershell
   ollama pull nomic-embed-text
   ollama pull gemma4:12b
   ```

5. **Run the ingestion & embedding pipeline:**
   ```powershell
   python src/ingest.py
   python src/embed.py
   python src/retrieve.py
   python src/generate.py
   ```

6. **Launch the FastAPI backend and Streamlit UI (in two separate terminals):**
   ```powershell
   uvicorn src.api:app --reload
   ```
   ```powershell
   streamlit run app.py
   ```
