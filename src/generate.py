import ollama
from pydantic import BaseModel, Field
from retrieve import retrieve_sops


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
        "If the provided SOPs do not contain the answer, set is_grounded to False, state clearly "
        "that the approved SOPs do not cover the issue, and leave troubleshooting_steps empty. "
        "Always include exact SOP ID, Title, and Section citations for every claim."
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
        format=TroubleshootingResponse.model_json_schema(),
        options={"temperature": 0.1},
    )

    return TroubleshootingResponse.model_validate_json(response.message.content)


if __name__ == "__main__":
    test_queries = [
        "The analyzer is throwing an E-210 flow error. What steps should I take?",
        "How do I calibrate the centrifuge RPM sensor?",
    ]

    for query in test_queries:
        print("=" * 60)
        print(f"Query: {query}\n")

        result = generate_answer(query, top_k=2)

        print(f"Grounded in SOPs: {result.is_grounded}")
        print(f"Summary: {result.summary}")

        if result.troubleshooting_steps:
            print("\nTroubleshooting Steps:")
            for step in result.troubleshooting_steps:
                print(f"  - {step}")

        if result.citations:
            print("\nCitations:")
            for cite in result.citations:
                print(f"  * [{cite.sop_id}] {cite.title} — {cite.section}")
        print()
