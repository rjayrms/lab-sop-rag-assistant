# 🧪 Lab SOP & Instrument Troubleshooting Assistant (RAG)

> **Status:** 🚧 Active Development (Phase 1 Complete — Ingestion Pipeline Built)

A citation-grounded Retrieval-Augmented Generation (RAG) assistant designed for cGMP Quality Control (QC) laboratory workflows. This tool enables lab analysts to quickly query Standard Operating Procedures (SOPs) and instrument troubleshooting manuals with strict source citations to reduce out-of-specification (OOS) investigation and equipment downtime.

---

## 🎯 Project Goals
* **Zero-Hallucination Grounding:** Every troubleshooting step returned by the assistant is strictly anchored to verified SOP document IDs, revisions, and section headers.
* **Domain-Aware Chunking:** Preserves SOP metadata (`doc_id`, `title`, `version`, `effective_date`, `section`) during document ingestion rather than relying on naive fixed-character splitting.
* **End-to-End Architecture:** Built backend-first using Python, ChromaDB, Google Gemini API, FastAPI, Pydantic, and Streamlit.

---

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
   git clone https://github.com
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
