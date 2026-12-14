import chromadb
import ollama


def retrieve_sops(query: str, top_k: int = 3) -> list[dict]:
    """Embeds a troubleshooting question locally and retrieves top_k matching SOP sections."""
    chroma_client = chromadb.PersistentClient(path="data/chroma_db")
    collection = chroma_client.get_collection(name="lab_sops")

    # Convert query into a vector using the exact same local embedding model
    response = ollama.embed(
        model="nomic-embed-text",
        input=query,
    )
    query_vector = response.embeddings[0]

    # Search ChromaDB for the closest SOP vectors
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
    )

    matches = []
    for chunk_id, distance, metadata, text in zip(
        results["ids"][0],
        results["distances"][0],
        results["metadatas"][0],
        results["documents"][0],
    ):
        matches.append({
            "chunk_id": chunk_id,
            "distance": round(distance, 4),
            "metadata": metadata,
            "text": text,
        })

    return matches


if __name__ == "__main__":
    test_query = "The analyzer is throwing an E-210 flow error. What steps should I take?"
    print(f"Query: {test_query}\n")

    matches = retrieve_sops(test_query, top_k=2)
    for rank, match in enumerate(matches, start=1):
        print(f"--- Match #{rank} (Distance: {match['distance']}) ---")
        print(f"Metadata: {match['metadata']}")
        print(f"Content Preview: {match['text'][:200]}...\n")
