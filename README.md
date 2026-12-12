# 🧪 Lab SOP & Instrument Troubleshooting Assistant (RAG)

> **Status:** 🚧 Active Development (Phase 1 Complete — Ingestion Pipeline Built)

A citation-grounded Retrieval-Augmented Generation (RAG) assistant designed for cGMP Quality Control (QC) laboratory workflows. This tool enables lab analysts to quickly query Standard Operating Procedures (SOPs) and instrument troubleshooting manuals with strict source citations to reduce out-of-specification (OOS) investigation and equipment downtime.

---

## ⚠️ Problem
Laboratory personnel frequently spend valuable time locating and interpreting SOPs during troubleshooting events.

Delays in identifying the correct procedure can increase instrument downtime, extend turnaround times, and contribute to workflow bottlenecks.

This project aims to provide rapid, citation-based access to approved procedures while maintaining traceability and compliance.

---

## 🎯 Project Goals
* **Zero-Hallucination Grounding:** Every troubleshooting step returned by the assistant is strictly anchored to verified SOP document IDs, revisions, and section headers.
* **Domain-Aware Chunking:** Preserves SOP metadata (`doc_id`, `title`, `version`, `effective_date`, `section`) during document ingestion rather than relying on naive fixed-character splitting.
* **End-to-End Architecture:** Built backend-first using Python, ChromaDB, Google Gemini API, FastAPI, Pydantic, and Streamlit.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Offline ["1. Offline Ingestion & Indexing Pipeline"]
        A["📄 Raw QC SOPs & Manuals<br/>(data/raw_sops/*.md)"] --> B["⚙️ Section & Metadata Parser<br/>(src/ingest.py)"]
        B --> C["📦 Structured Chunks + Metadata<br/>(data/processed/chunks.json)"]
        C --> D["🧠 Embedding Model<br/>(Google GenAI Embeddings)"]
        D --> E[("🗄️ ChromaDB Vector Store<br/>(Indexed Vectors + SOP Metadata)")]
    end

    subgraph Online ["2. Real-Time Troubleshooting & Citation Pipeline"]
        F["🧑‍🔬 Lab Analyst Query<br/>(Streamlit UI → FastAPI)"] --> G["🔍 Semantic Search<br/>(src/retrieve.py)"]
        E <-->|"Top-K Matching SOP Sections"| G
        G --> H["🤖 Grounded Generation<br/>(Gemini API + Pydantic Schema)"]
        H --> I["✅ Verified Response<br/>(Troubleshooting Steps + SOP ID & Section Citations)"]
    end

    style Offline fill:#f8fafc,stroke:#94a3b8,stroke-width:1px
    style Online fill:#f0fdf4,stroke:#86efac,stroke-width:1px
```

## 📂 Project Structure

```text
lab-sop-rag-assistant/
├── data/
│   ├── raw_sops/            # Markdown QC SOPs & instrument troubleshooting guides
│   └── processed/           # Parsed JSON chunks (gitignored)
├── docs/                    # Architecture diagrams and system design notes
├── evals/                   # Ground-truth Q&A test cases for retrieval accuracy
├── src/
│   └── ingest.py            # Parses SOP frontmatter metadata and splits by section
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🛠️ Tech Stack
* **Language:** Python 3.11+
* **Vector Database:** ChromaDB
* **LLM & Embeddings:** Google GenAI SDK (`google-genai`)
* **Backend API:** FastAPI + Uvicorn + Pydantic
* **Frontend UI:** Streamlit

---

## 🚀 Roadmap & Progress
- [x] **Phase 1: Data & Ingestion** — Created sample QC SOPs (`SOP-QC-014`, `SOP-EQ-008`) and built section-level metadata parser (`src/ingest.py`).
- [ ] **Phase 2: Vector Storage & Retrieval** — Embed processed chunks into ChromaDB and implement semantic search (`src/embed.py`, `src/retrieve.py`).
- [ ] **Phase 3: Citation-Grounded Generation** — Connect retrieved context to Gemini with strict Pydantic output schemas (`src/generate.py`).
- [ ] **Phase 4: API & Evaluation** — Expose FastAPI endpoints and run retrieval/citation accuracy benchmarks (`evals/`).
- [ ] **Phase 5: Frontend UI** — Build an interactive analyst interface in Streamlit.

---

## ⚙️ Local Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/rjayrms/lab-sop-rag-assistant.git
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

4. **Run the ingestion pipeline:**
   ```powershell
   python src/ingest.py
   ```
