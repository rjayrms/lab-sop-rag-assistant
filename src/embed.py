import json
from pathlib import Path
import chromadb
import ollama


def main():
    # 1. Load the parsed SOP chunks created in Phase 1
    chunks_file = Path("data/processed/chunks.json")
    chunks = json.loads(chunks_file.read_text(encoding="utf-8"))
    print(f"Loaded {len(chunks)} chunks from {chunks_file}")

    # 2. Initialize persistent ChromaDB client & reset collection for clean re-runs
    chroma_client = chromadb.PersistentClient(path="data/chroma_db")
    collection_name = "lab_sops"

    existing_names = [c.name for c in chroma_client.list_collections()]
    if collection_name in existing_names:
        chroma_client.delete_collection(name=collection_name)

    collection = chroma_client.create_collection(name=collection_name)

    # 3. Embed each chunk locally via Ollama
    ids = []
    documents = []
    metadatas = []
    embeddings = []

    for idx, chunk in enumerate(chunks):
        combined_text = f"Section: {chunk['section']}\n\n{chunk['text']}"

        response = ollama.embed(
            model="nomic-embed-text",
            input=combined_text,
        )
        vector = response.embeddings[0]

        meta = {k: str(v) for k, v in chunk.items() if k != "text"}

        ids.append(f"chunk_{idx:03d}")
        documents.append(combined_text)
        metadatas.append(meta)
        embeddings.append(vector)
        print(f"Embedded [{idx + 1}/{len(chunks)}]: {meta.get('sop_id', 'SOP')} — {chunk['section']}")

    # 4. Store everything in ChromaDB
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    print(f"\nSuccessfully stored {collection.count()} vectors in data/chroma_db/")


if __name__ == "__main__":
    main()
