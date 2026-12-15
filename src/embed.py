import json
from pathlib import Path
from typing import Dict, List
import chromadb
import ollama


def upsert_chunks(
    chunks: List[Dict],
    db_path: str = "data/chroma_db",
    collection_name: str = "lab_sops",
) -> int:
    """Purges stale chunks for incoming SOP IDs and upserts updated vectors into ChromaDB."""
    if not chunks:
        return 0

    chroma_client = chromadb.PersistentClient(path=db_path)
    collection = chroma_client.get_or_create_collection(name=collection_name)

    # Remove stale chunks per SOP ID before upserting updated revisions
    unique_sop_ids = {str(chunk.get("sop_id", "SOP")) for chunk in chunks}
    for sop_id in unique_sop_ids:
        collection.delete(where={"sop_id": sop_id})

    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[Dict[str, str]] = []
    embeddings: List[List[float]] = []

    # Track per-SOP index so IDs stay deterministic even across multi-SOP batches
    sop_counters: Dict[str, int] = {}

    for chunk in chunks:
        sop_id = str(chunk.get("sop_id", "SOP"))
        idx = sop_counters.get(sop_id, 0)
        sop_counters[sop_id] = idx + 1

        combined_text = f"Section: {chunk['section']}\n\n{chunk['text']}"
        response = ollama.embed(
            model="nomic-embed-text",
            input=combined_text,
        )
        vector = response.embeddings[0]

        meta = {k: str(v) for k, v in chunk.items() if k != "text"}

        ids.append(f"{sop_id}__{idx:03d}")
        documents.append(combined_text)
        metadatas.append(meta)
        embeddings.append(vector)
        print(f"Embedded [{sop_id}__{idx:03d}]: {chunk['section']}")

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    return len(ids)


def main():
    chunks_file = Path("data/processed/chunks.json")
    if not chunks_file.exists():
        print(f"Error: {chunks_file} not found. Run src/ingest.py first.")
        return

    chunks = json.loads(chunks_file.read_text(encoding="utf-8"))
    print(f"Loaded {len(chunks)} chunks from {chunks_file}")

    count = upsert_chunks(chunks)
    print(f"\nSuccessfully upserted {count} vectors into data/chroma_db/")


if __name__ == "__main__":
    main()
