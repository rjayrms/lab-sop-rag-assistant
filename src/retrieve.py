import os
import chromadb
from dotenv import load_dotenv
from google import genai

def retrieve_sops(query: str, top_k: int = 3) -> list[dict]:
    """Embeds a user troubleshooting question and retrieves the top_k matching SOP sections."""
    load_dotenv()
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("GEMINI_API_KEY not found. Add it to your .env file first.")

    # 1. Initialize Google GenAI client & open existing ChromaDB folder
    ai_client = genai.Client()
    chroma_client = chromadb.PersistentClient(path="data/chroma_db")
    collection = chroma_client.get_collection(name="lab_sops")

    # 2. Convert the analyst's question into a query vector using the exact same model
    response = ai_client.models.embed_content(
        model="gemini-embedding-001",
        contents=query,
    )
    query_vector = response.embeddings[0].values

    # 3. Search ChromaDB for the top_k closest SOP vectors
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
    )

    # 4. Package the parallel result lists into clean dictionaries
    matches = []
    for i in range(len(results["ids"][0])):
        matches.append({
            "chunk_id": results["ids"][0][i],
            "distance": round(results["distances"][0][i], 4),
            "metadata": results["metadatas"][0][i],
            "text": results["documents"][0][i],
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


    
    
    
    
    
    
    
    
    
    