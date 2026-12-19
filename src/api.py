import os
import sys
import time
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import List, Optional
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import directly from the existing generate.py
from src.generate import generate_answer, TroubleshootingResponse, Citation
from src.ingest import parse_sop_file
from src.embed import upsert_chunks
# Import audit functions
from src.audit import get_recent_audits, init_audit_db, log_query
from contextlib import asynccontextmanager

app = FastAPI(title="SOP Troubleshooting API")

# --- Startup Hook for Audit DB Initialization ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_audit_db()
    yield

app = FastAPI(title="SOP Troubleshooting API", lifespan=lifespan)
# ---------------------------------------------

class AskRequest(BaseModel):
    query: str
    top_k: int = 3

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/ask", response_model=TroubleshootingResponse)
async def ask_question(request: AskRequest):
    start_time = time.perf_counter()

    try:
        response: TroubleshootingResponse = generate_answer(
            query=request.query, top_k=request.top_k
        )

        # Pull retrieved chunk IDs safely if retrieve_sops is available
        chunk_ids: List[str] = []
        try:
            from src.retrieve import retrieve_sops
            retrieved = retrieve_sops(query=request.query, top_k=request.top_k)
            chunk_ids = [
                str(item.get("id") or item.get("chunk_id"))
                for item in retrieved
                if isinstance(item, dict) and (item.get("id") or item.get("chunk_id"))
            ]
        except Exception:
            chunk_ids = []

        sop_ids = list(dict.fromkeys(c.sop_id for c in response.citations))
        latency_ms = int((time.perf_counter() - start_time) * 1000)

        log_query(
            query=request.query,
            chunk_ids=chunk_ids,
            sop_ids=sop_ids,
            is_grounded=response.is_grounded,
            citations=response.citations,
            inference_latency_ms=latency_ms,
        )

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")

@app.post("/upload")
async def upload_sop(
    file: UploadFile = File(...),
    sop_id: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    instrument: Optional[str] = Form(None),
    effective_date: Optional[str] = Form(None)
):
    # Validate file extension
    allowed_extensions = {".md", ".pdf", ".docx"}
    file_extension = Path(file.filename).suffix.lower()
    
    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed types: {', '.join(allowed_extensions)}"
        )
    
    # Create upload directory
    upload_dir = Path("data/raw_sops/uploaded")
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Save uploaded file
    saved_path = upload_dir / file.filename
    with open(saved_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # Build override metadata
    override_meta = {}
    if sop_id:
        override_meta["sop_id"] = sop_id
    if title:
        override_meta["title"] = title
    if instrument:
        override_meta["instrument"] = instrument
    if effective_date:
        override_meta["effective_date"] = effective_date
    
    # Parse the SOP file
    try:
        chunks = parse_sop_file(saved_path, override_meta=override_meta)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error parsing uploaded SOP: {str(e)}"
        )
    
    # Index chunks into ChromaDB
    try:
        indexed_count = upsert_chunks(chunks)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error indexing chunks: {str(e)}"
        )
    
    # Extract SOP ID from the first chunk if not provided
    extracted_sop_id = override_meta.get("sop_id", chunks[0].get("sop_id") if chunks else "Unknown")
    
    return {
        "status": "success",
        "filename": file.filename,
        "sop_id": extracted_sop_id,
        "chunks_indexed": indexed_count
    }

@app.get("/audits")
async def get_audits(limit: int = 50):
    """Retrieves the most recent audit logs for compliance review."""
    audits = get_recent_audits(limit=limit)
    return {"audits": audits}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)