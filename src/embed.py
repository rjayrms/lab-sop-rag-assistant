import json
import os
from pathlib import Path
import chromadb
from dotenv import load_dotenv
from google import genai    


def main():
    # 1. Load GEMINI_API_KEY from .env
    load_dotenv()
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("GEMINI_API_KEY not found. Add it to your .env file first.")

    # 2. Load the parsed SOP chunks created in Phase 1
    chunks_file = Path("data/processed/chunks.json")
    chunks = json.loads(chunks_file.read_text(encoding="utf-8"))
    print(f"Loaded {len(chunks)} chunks from {chunks_file}")

    # 3. Initialize Google GenAI client & persistent ChromaDB client
    ai_client = genai.Client()
    chroma_client = chromadb.PersistentClient(path="data/chroma_db")

    # Reset collection of re-runs so we don't create duplicate chunks
    collection_name = "lab_sops"
    existing_names = [c.name for c in chroma_client.list_collections()]
    if collection_name in existing_names:
        chroma_client.delete_collection(name=collection_name)

    collection = chroma_client.create_collection(name=collection_name)

    # 4. Prepare lists for ChromaDB batch insertion
    ids = []
    documents = []
    metadatas = []
    embeddings = []

    for idx, chunk in enumerate(chunks):
        # Combine section title + body test so embeddings capture both topic and details
        combined_text = f"Section: {chunk['section']}\n\n{chunk['text']}"

        #Generate vector embedding via Gemini
        response = ai_client.models.embed_content(
            model="gemini-embedding-001",
            contents=combined_text,
        )
        vector = response.embeddings[0].values

        #Separate metadata fields (everything except the raw 'text' body)
        meta = {k: str(v) for k, v in chunk.items() if k != "text"}

        ids.append(f"chunk_{idx:03d}")
        documents.append(combined_text)
        metadatas.append(meta)
        embeddings.append(vector)
        print(f"Embedded [{idx + 1}/{len(chunks)}]: {meta.get('sop_id', 'SOP')} - {chunk['section']}")

    # 5. Store everything in ChromaDB
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    print(f"\nSuccessfully stored {collection.count()} vectors in data/chroma_db/")


if __name__ == "__main__":
    main()