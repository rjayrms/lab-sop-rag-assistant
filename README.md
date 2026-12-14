# 🧪 Lab SOP & Instrument Troubleshooting Assistant (RAG)

> **Status:** 🚧 Active Development (Phase 3 Complete — Citation-Grounded Generation Built)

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
* **End-to-End Architecture:** Built backend-first using Python, ChromaDB, Google Gemini API, FastAPI, Pydantic, and Streamlit.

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

## 📂 Project Structure

```text
lab-sop-rag-assistant/
├── data/
│   ├── raw_sops/            # Markdown QC SOPs & instrument troubleshooting guides
│   ├── processed/           # Parsed JSON chunks (gitignored)
│   └── chroma_db/           # Persistent ChromaDB vector store (gitignored)
├── docs/
│   └── engineering_notes.md # Debugging log & architectural decisions
├── evals/                   # Ground-truth Q&A test cases for retrieval accuracy
├── src/
│   ├── ingest.py            # Parses SOP metadata (UTF-8 BOM safe) & splits by section
│   ├── embed.py             # Generates Gemini embeddings & indexes into ChromaDB
│   ├── retrieve.py          # Performs top-K semantic vector search over indexed SOPs
│   └── generate.py          # Generates Pydantic-validated answers with SOP citations
├── .env                     # API keys (gitignored)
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
- [x] **Phase 2: Vector Storage & Retrieval** — Embedded processed chunks locally using Ollama (`nomic-embed-text`) into ChromaDB (`src/embed.py`) and built top-K semantic search (`src/retrieve.py`).
- [x] **Phase 3: Citation-Grounded Generation** — Connected retrieved context to local `gemma4:12b` via Ollama with strict Pydantic output schemas (`src/generate.py`).
- [x] **Phase 3: Citation-Grounded Generation** — Connected retrieved context to gemini-3.5-flash-lite with Pydantic output schemas and retry handling (`src/generate.py`).
- [ ] **Phase 4: API & Evaluation** — Expose FastAPI endpoints and run retrieval/citation accuracy benchmarks (`evals/`).
- [ ] **Phase 5: Frontend UI** — Build an interactive analyst interface in Streamlit.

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


5. **Run the ingestion & embedding pipeline:**
   ```powershell
   python src/ingest.py
   python src/embed.py
   python src/retrieve.py
   python src/generate.py
   ```
