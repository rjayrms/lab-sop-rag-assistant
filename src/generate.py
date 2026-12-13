import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from retrieve import retrieve_sops


# 1. Define strict Pydantic output schemas for cGMP traceability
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
    """Formats retrieved ChromaDB matches into a clearly labeled reference block for Gemini."""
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


def generate_answer(query: str, top_k: int = 3) -> TroubleshootingResponse:
    """Retrieves relevant SOP sections and generates a citation-grounded response."""
    load_dotenv()
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("GEMINI_API_KEY not found. Add it to your .env file first.")

    # Step 1: Retrieve top matching SOP chunks from ChromaDB
    matches = retrieve_sops(query=query, top_k=top_k)
    formatted_context = format_context(matches)

    # Step 2: Build strict cGMP system instructions
    system_instruction = (
        "You are a cGMP Quality Control (QC) Laboratory Troubleshooting Assistant. "
        "Answer the analyst's question using ONLY the provided SOURCE DOCUMENT excerpts. "
        "Do NOT invent steps, thresholds, or procedures not explicitly stated in the text. "
        "If the provided SOPs do not contain the answer, set is_grounded to False, state clearly "
        "that the approved SOPs do not cover the issue, and leave troubleshooting_steps empty. "
        "Always include exact SOP ID, Title, and Section citations for every claim."
    )

    prompt = (
        f"APPROVED SOP CONTEXT:\n{formatted_context}\n\n"
        f"ANALYST QUESTION:\n{query}"
    )

    # Step 3: Call Gemini with enforced Pydantic structured output
    ai_client = genai.Client()
        # Step 3: Call Gemini with enforced Pydantic structured output & retry on 503 spikes
    ai_client = genai.Client()
    for attempt in range(3):
        try:
            response = ai_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=TroubleshootingResponse,
                    temperature=0.1,
                ),
            )
            return response.parsed
        except Exception as e:
            if "503" in str(e) and attempt < 2:
                wait_seconds = 2 ** (attempt + 1)  # Waits 2s, then 4s
                print(f"Server busy (503). Retrying in {wait_seconds}s...")
                time.sleep(wait_seconds)
            else:
                raise

    # Return the validated Pydantic object
    return response.parsed


if __name__ == "__main__":
    queries = [
        "The analyzer is throwing an E-210 flow error. What steps should I take?",
        "How do I calibrate the centrifuge RPM sensor?",  # Not in any SOP!
    ]

    for q in queries:
        print("=" * 60)
        print(f"Query: {q}\n")
        result = generate_answer(q, top_k=2)

        print(f"Grounded in SOPs: {result.is_grounded}")
        print(f"Summary: {result.summary}")
        if result.troubleshooting_steps:
            print("Troubleshooting Steps:")
            for step in result.troubleshooting_steps:
                print(f"  - {step}")
        if result.citations:
            print("Citations:")
            for cite in result.citations:
                print(f"  * [{cite.sop_id}] {cite.title} — {cite.section}")
        print()
