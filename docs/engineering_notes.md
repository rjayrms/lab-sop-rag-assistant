🛠️ Engineering & Debugging Log


Bug #1: Windows UTF-8 BOM Corrupting Metadata Keys (\ufeffsop_id)

• Date: December 2026
• Affected Component: src/ingest.py → src/embed.py → ChromaDB Metadata
• Symptom: During Phase 2 embedding and retrieval verification, metadata lookups for meta.get("sop_id") silently fell back to default values, and ChromaDB stored the key as '\ufeffsop_id' instead of 'sop_id'.
• Root Cause: Markdown SOP files saved on Windows included an invisible UTF-8 Byte Order Mark (\ufeff) before the first character of the file (SOP_ID: ...). Reading with standard encoding="utf-8" preserved the BOM prefix on the first parsed metadata key.
• Resolution: Updated file_path.read_text(encoding="utf-8") in src/ingest.py to encoding="utf-8-sig", which automatically strips leading BOM bytes across Windows-authored Markdown files, then regenerated chunks.json and the ChromaDB index.

Issue #2: Deprecated Embedding Model (text-embedding-004 → gemini-embedding-001)

• Date: December 2026
• Affected Component: src/embed.py → src/retrieve.py (Google GenAI SDK)
• Symptom: Running src/embed.py failed with a google.genai.errors.ClientError: 404 NOT_FOUND error stating models/text-embedding-004 is not found for API version v1, or is not supported for embedContent.
• Root Cause: Google deprecated and retired the legacy text-embedding-004 model in January 2026 in favor of gemini-embedding-001.
• Resolution: Updated the model parameter in ai_client.models.embed_content() across src/embed.py (and matching query embeddings in src/retrieve.py) to "gemini-embedding-001" and re-indexed the ChromaDB collection so document and query vectors share the same embedding space.