import re
import ollama
from pydantic import BaseModel, Field
from src.retrieve import retrieve_sops

class Citation(BaseModel):
    sop_id: str = Field(description="Official SOP document ID, e.g., SOP-EQ-008")
    title: str = Field(description="Title of the SOP document")
    section: str = Field(description="Exact section header where the procedure was found")

class TroubleshootingResponse(BaseModel):
    is_grounded: bool = Field(
        description="True if the answer is directly supported by the retrieved SOP context; False if not found."
    )
    summary: str = Field(
        description="Concise 1-2 sentence summary of the issue and recommended action."
    )
    troubleshooting_steps: list[str] = Field(
        description="Ordered, step-by-step troubleshooting instructions taken strictly from the SOPs."
    )
    citations: list[Citation] = Field(
        description="List of specific SOP documents and sections used to generate the answer."
    )

def format_context(matches: list[dict]) -> str:
    """Formats retrieved ChromaDB matches into a clearly labeled reference block."""
    context_blocks = []
    for match in matches:
        meta = match["metadata"]
        block = (
            f"--- SOURCE DOCUMENT ---\n"
            f"SOP ID: {meta.get('sop_id', 'Unknown')}\n"
            f"Title: {meta.get('title', 'Unknown')}\n"
            f"Instrument: {meta.get('instrument', 'General')}\n"
            f"Effective Date: {meta.get('effective_date', 'Unknown')}\n"
            f"Section: {meta.get('section', 'Unknown')}\n"
            f"Content:\n{match['text']}\n"
        )
        context_blocks.append(block)
    return "\n".join(context_blocks)

def generate_answer(query: str, top_k: int = 3, model_name: str = "gemma4:12b") -> TroubleshootingResponse:
    """Retrieves relevant SOP sections and generates a local citation-grounded response."""
    matches = retrieve_sops(query=query, top_k=top_k)
    formatted_context = format_context(matches)

    system_instruction = (
        "You are a cGMP Quality Control (QC) Laboratory Troubleshooting Assistant. "
        "Answer the analyst's question using ONLY the provided SOURCE DOCUMENT excerpts. "
        "Do NOT invent steps, thresholds, or procedures not explicitly stated in the text. "
        "If the provided SOPs do not contain the answer, set is_grounded to false, state clearly "
        "that the approved SOPs do not cover the issue, leave troubleshooting_steps as [], and leave citations as []. "
        "Respond ONLY with valid JSON matching this exact structure:\n"
        '{"is_grounded": true, "summary": "...", "troubleshooting_steps": ["step 1", "step 2"], '
        '"citations": [{"sop_id": "SOP-EQ-008", "title": "...", "section": "..."}]}'
    )

    user_prompt = (
        f"APPROVED SOP CONTEXT:\n{formatted_context}\n\n"
        f"ANALYST QUESTION:\n{query}"
    )

    response = ollama.chat(
        model=model_name,
        messages=[
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt},
        ],
        format="json",
        think=False,
        options={"temperature": 0.0},
    )

    raw_json = response.message.content.strip()
    raw_json = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_json, flags=re.DOTALL).strip()

    return TroubleshootingResponse.model_validate_json(raw_json)
