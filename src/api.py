import os
import sys
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

# Add project root to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import directly from the existing generate.py
from src.generate import generate_answer, TroubleshootingResponse

app = FastAPI(title="SOP Troubleshooting API")

class AskRequest(BaseModel):
    query: str
    top_k: int = 3

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/ask", response_model=TroubleshootingResponse)
async def ask_question(request: AskRequest):
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    try:
        result = generate_answer(query=request.query, top_k=request.top_k)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)