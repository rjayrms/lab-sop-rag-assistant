# 🧪 cGMP QC Lab SOP RAG Assistant

An air-gapped, local Retrieval-Augmented Generation (RAG) troubleshooting assistant designed for regulated Quality Control (QC) laboratory environments. Built with **Ollama** (`gemma4:12b` + `nomic-embed-text`), **ChromaDB**, **FastAPI**, and **Streamlit**, this application answers instrument error and maintenance queries strictly from approved Standard Operating Procedures (SOPs) with verifiable source citations and audit-ready Markdown exports.

---

## ✨ Key Features

- **100% Local & Air-Gapped Inference:** Runs completely offline via Ollama (`nomic-embed-text` for dense vector embeddings and `gemma4:12b` for structured JSON generation)—eliminating external API dependencies, cloud rate limits, and data privacy risks.
- **Grounded Troubleshooting & Hallucination Guardrails:** Enforces strict SOP grounding via Pydantic schema validation (`TroubleshootingResponse`). Out-of-scope queries trigger an explicit **Out-of-Scope / Ungrounded** warning banner with zero fabricated citations.
- **Verifiable SOP Citations:** Displays expandable citation cards mapping every answer to its exact `SOP ID`, document title, and section header for rapid analyst verification.
- **cGMP Audit Log Export:** One-click export downloads a timestamped `.md` session transcript containing analyst prompts, diagnostic summaries, grounding alerts, and cited SOP sections.
- **Automated RAG Evaluation Suite:** Includes a deterministic evaluation harness (`evals/run_eval.py`) to benchmark retrieval accuracy, citation grounding, and out-of-scope refusal behavior.

---

## 🏗️ System Architecture

```text
┌──────────────────────┐      HTTP POST /ask      ┌──────────────────────────┐
│   Streamlit UI       │ ───────────────────────► │   FastAPI Backend        │
│   (app.py)           │ ◄─────────────────────── │   (src/api.py)           │
└──────────────────────┘   JSON + Citations       └────────────┬─────────────┘
                                                               │
                                       ┌───────────────────────┴───────────────────────┐
                                       ▼                                               ▼
                        ┌─────────────────────────────┐                 ┌─────────────────────────────┐
                        │   Retrieval Pipeline        │                 │   Generation Pipeline       │
                        │   (src/retrieve.py)         │                 │   (src/generate.py)         │
                        │   • nomic-embed-text        │                 │   • gemma4:12b (Ollama)     │
                        │   • ChromaDB Vector Store   │                 │   • Pydantic Validation     │
                        └─────────────────────────────┘                 └─────────────────────────────┘
```

---

## 📂 Repository Structure

```text
lab-sop-rag-assistant/
├── app.py                     # Streamlit analyst UI & Markdown audit log exporter
├── data/
│   ├── sops/                  # Markdown cGMP SOP documents
│   ├── chunks.json            # Parsed metadata-enriched SOP chunks
│   └── chroma_db/             # Local persistent ChromaDB vector index
├── docs/
│   └── engineering_notes.md   # Architectural decisions & debugging log
├── evals/
│   └── run_eval.py            # Automated retrieval & grounding evaluation suite
├── src/
│   ├── ingest.py              # UTF-8-SIG SOP parser & metadata extractor
│   ├── embed.py               # Local Ollama embedding & ChromaDB indexer
│   ├── retrieve.py            # Top-K semantic search retriever
│   ├── generate.py            # Structured Pydantic RAG response generator
│   └── api.py                 # FastAPI REST endpoints (/ask, /health)
└── requirements.txt           # Python dependencies
```

---

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.10+**
- **Ollama** installed and running locally with the required models pulled:
  ```bash
  ollama pull nomic-embed-text
  ollama pull gemma4:12b
  ```

### 2. Installation
Clone the repository and install Python dependencies:
```bash
git clone https://github.com
cd lab-sop-rag-assistant
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Build the Local SOP Vector Index
Ingest the Markdown SOPs and populate the local ChromaDB vector database:
```bash
python src/ingest.py
python src/embed.py
```

### 4. Launch the Application
Start the FastAPI backend and Streamlit UI in two separate terminals:

**Terminal 1 — FastAPI Backend:**
```bash
uvicorn src.api:app --reload
```

**Terminal 2 — Streamlit Analyst UI:**
```bash
streamlit run app.py
```
Open `http://localhost:8501` in your browser to start troubleshooting.

---

## 🧪 Running Evaluations

Verify retrieval precision, citation matching, and out-of-scope refusal rates:
```bash
python evals/run_eval.py
```

---

## 🛠️ Engineering & Debugging Highlights

Detailed root-cause analyses and architectural trade-offs are documented in `docs/engineering_notes.md`, including:
- Stripping Windows UTF-8 BOM (`\ufeff`) prefixes corrupting ChromaDB metadata keys (`utf-8-sig`).
- Migrating from cloud endpoints to an offline Ollama stack (`nomic-embed-text` + `gemma4:12b`) to eliminate model deprecation churn and 503 availability spikes.
- Resolving empty JSON responses from `gemma4:12b` under strict schema mode by disabling thinking tokens (`think=False`) and enforcing regex-cleaned Pydantic validation.
- Building a browser-based Streamlit analyst UI with split inference timeouts and one-click Markdown audit log exports for cGMP traceability.
