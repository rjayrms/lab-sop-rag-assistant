import re
from typing import Any, Dict, List
import chromadb
import ollama
from rank_bm25 import BM25Okapi


def _tokenize(text: str) -> List[str]:
    """Tokenizes text while keeping hyphenated error codes (e.g., E-104, CAL-02) intact."""
    return re.findall(r"[a-z0-9-]+", text.lower())


def retrieve_sops(
    query: str,
    top_k: int = 3,
    db_path: str = "data/chroma_db",
    collection_name: str = "lab_sops",
    rrf_k: int = 60,
) -> List[Dict[str, Any]]:
    """Retrieves top_k SOP chunks using Hybrid Search (ChromaDB Vector + BM25 via RRF)."""
    if not query or not query.strip():
        return []

    chroma_client = chromadb.PersistentClient(path=db_path)
    collection = chroma_client.get_or_create_collection(name=collection_name)

    all_records = collection.get(
        where={"status": "Effective"},
        include=["documents", "metadatas"],
    )
    doc_ids = all_records.get("ids") or []
    documents = all_records.get("documents") or []
    metadatas = all_records.get("metadatas") or []

    total_docs = len(doc_ids)
    if total_docs == 0:
        return []

    candidate_k = min(max(top_k * 3, 10), total_docs)

    # 1. Dense Semantic Vector Search
    query_embedding = ollama.embed(
        model="nomic-embed-text",
        input=query,
    ).embeddings[0]

    vec_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=candidate_k,
        where={"status": "Effective"},
        include=["distances"],
    )


    vec_ids = (vec_results.get("ids") or [[]])[0]
    vec_distances = (vec_results.get("distances") or [[]])[0]
    distance_map: Dict[str, float] = {
        doc_id: float(dist) for doc_id, dist in zip(vec_ids, vec_distances)
    }

    # 2. Sparse Lexical BM25 Search (in-memory over current collection)
    tokenized_corpus = [_tokenize(doc) for doc in documents]
    bm25 = BM25Okapi(tokenized_corpus)
    query_tokens = _tokenize(query)
    bm25_scores = bm25.get_scores(query_tokens)

    bm25_ranked_indices = sorted(
        range(total_docs),
        key=lambda idx: bm25_scores[idx],
        reverse=True,
    )[:candidate_k]
    bm25_ids = [doc_ids[idx] for idx in bm25_ranked_indices if bm25_scores[idx] > 0]

    # 3. Weighted Reciprocal Rank Fusion (0.7 Vector + 0.3 BM25)
    rrf_scores: Dict[str, float] = {}
    for rank, doc_id in enumerate(vec_ids, start=1):
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 0.7 / (rrf_k + rank)

    for rank, doc_id in enumerate(bm25_ids, start=1):
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 0.3 / (rrf_k + rank)


    ranked_doc_ids = sorted(
        rrf_scores.keys(),
        key=lambda doc_id: rrf_scores[doc_id],
        reverse=True,
    )[:top_k]

    record_lookup = {
        doc_id: (doc, meta)
        for doc_id, doc, meta in zip(doc_ids, documents, metadatas)
    }

    retrieved: List[Dict[str, Any]] = []
    for doc_id in ranked_doc_ids:
        doc_text, meta = record_lookup[doc_id]
        retrieved.append({
            "id": doc_id,
            "document": doc_text,
            "text": doc_text,
            "metadata": meta,
            "distance": distance_map.get(doc_id, 0.0),
            "rrf_score": rrf_scores[doc_id],
        })

    return retrieved


retrieve_chunks = retrieve_sops

if __name__ == "__main__":
    sample = retrieve_sops("How do I fix error E-104?", top_k=2)
    for item in sample:
        meta = item["metadata"]
        print(f"[{meta.get('sop_id')}] {meta.get('section')} (rrf={item['rrf_score']:.4f})")
