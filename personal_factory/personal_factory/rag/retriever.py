from typing import List, Dict, Any
import numpy as np
from .store import query as store_query, get_chroma_client
from .embeddings import embed_texts

try:
    from rank_bm25 import BM25Okapi
    BM25_AVAILABLE = True
except ImportError:
    BM25_AVAILABLE = False

try:
    from sentence_transformers import CrossEncoder
    RERANKER_AVAILABLE = True
except ImportError:
    RERANKER_AVAILABLE = False

def retrieve(query: str, k: int = 6) -> List[Dict[str, Any]]:
    """
    Hybrid retrieval: dense embeddings + BM25 + reranking
    Returns list of dicts with text, score, metadata
    """
    if not query.strip():
        return []
    
    # Get more results for hybrid approach
    expanded_k = min(k * 8, 50)
    
    # Dense search (vector similarity)
    dense_results = store_query(query, k=expanded_k)
    
    # BM25 search (lexical similarity)
    bm25_results = []
    if BM25_AVAILABLE:
        bm25_results = bm25_search(query, k=expanded_k)
    
    # Combine and deduplicate results
    combined_results = combine_results(dense_results, bm25_results)
    
    # Apply credibility ranking
    combined_results = rank_with_credibility(combined_results)
    
    # Rerank with cross-encoder if available
    if RERANKER_AVAILABLE and len(combined_results) > 1:
        combined_results = rerank_with_cross_encoder(query, combined_results)
    
    # Return top k
    return combined_results[:k]

def rerank_results(query: str, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Rerank search results (stub implementation)
    TODO: Implement with bge-reranker or similar
    """
    # For now, just return results in same order
    # In the future, this would use a cross-encoder reranker
    return results

def dense_search(query: str, k: int = 6) -> List[Dict[str, Any]]:
    """Direct dense search interface"""
    return store_query(query, k=k)

def hybrid_search(query: str, k: int = 6, alpha: float = 0.7) -> List[Dict[str, Any]]:
    """
    Placeholder for hybrid dense + sparse search
    Currently just returns dense search results
    """
    # TODO: Implement BM25 + dense fusion
    return dense_search(query, k=k)

def retrieve_from_collection(chroma_client, collection_name: str, query: str, k: int = 6) -> List[Dict[str, Any]]:
    """
    Retrieve documents from a specific ChromaDB collection
    
    Args:
        chroma_client: ChromaDB client instance
        collection_name: Name of the collection to search
        query: Search query text
        k: Number of results to return
    
    Returns:
        List of documents with text, score, and metadata
    """
    from .embeddings import embed_single_text
    
    try:
        col = chroma_client.get_collection(collection_name)
        qemb = embed_single_text(query)
        res = col.query(query_embeddings=[qemb], n_results=k, include=["documents","metadatas","distances"])
        
        out = []
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        
        for text, meta, dist in zip(docs, metas, dists):
            # Convert distance to similarity score (1 - distance)
            score = 1.0 - float(dist) if dist is not None else 0.0
            out.append({
                "text": text,
                "score": score,
                "metadata": meta or {}
            })
        
        return out
    except Exception as e:
        print(f"Error retrieving from collection {collection_name}: {e}")
        return []

def rank_with_credibility(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Rank results considering both similarity score and credibility
    
    Args:
        results: List of dicts with text, score, metadata
    
    Returns:
        Sorted list prioritizing higher credibility sources
    """
    def ranking_key(r):
        # Get similarity score (higher is better)
        similarity = float(r.get("score", 0.0))
        
        # Get credibility score (higher is better)
        credibility = float(r.get("metadata", {}).get("credibility", 0.5))
        
        # Combine scores: boost credible sources
        # Base similarity score + credibility bonus
        combined_score = similarity + (credibility - 0.5) * 0.2
        
        # Return negative for descending sort (higher scores first)
        return -combined_score
    
    return sorted(results, key=ranking_key)

def bm25_search(query: str, k: int = 20) -> List[Dict[str, Any]]:
    """
    BM25 lexical search over stored documents
    """
    if not BM25_AVAILABLE:
        return []
    
    try:
        # Get all documents from ChromaDB
        client = get_chroma_client()
        collection = client.get_or_create_collection("personal_factory_docs")
        
        # Get all documents
        all_docs = collection.get(include=["documents", "metadatas"])
        
        if not all_docs["documents"]:
            return []
        
        # Tokenize documents for BM25
        tokenized_docs = []
        for doc in all_docs["documents"]:
            tokens = doc.lower().split()
            tokenized_docs.append(tokens)
        
        # Build BM25 index
        bm25 = BM25Okapi(tokenized_docs)
        
        # Search
        query_tokens = query.lower().split()
        scores = bm25.get_scores(query_tokens)
        
        # Get top k indices
        top_indices = np.argsort(scores)[::-1][:k]
        
        # Build results
        results = []
        for idx in top_indices:
            if scores[idx] > 0:  # Only include documents with positive scores
                results.append({
                    "text": all_docs["documents"][idx],
                    "score": float(scores[idx]),
                    "metadata": all_docs["metadatas"][idx] or {}
                })
        
        return results
    
    except Exception as e:
        print(f"BM25 search error: {e}")
        return []

def combine_results(dense_results: List[Dict], bm25_results: List[Dict]) -> List[Dict]:
    """
    Combine and deduplicate results from dense and BM25 search
    """
    seen_texts = set()
    combined = []
    
    # Add dense results first (usually higher quality)
    for result in dense_results:
        text = result.get("text", "")[:200]  # Use first 200 chars as key
        if text not in seen_texts:
            seen_texts.add(text)
            result["retrieval_method"] = "dense"
            combined.append(result)
    
    # Add unique BM25 results
    for result in bm25_results:
        text = result.get("text", "")[:200]
        if text not in seen_texts:
            seen_texts.add(text)
            # Normalize BM25 scores to 0-1 range for consistency
            result["score"] = min(result.get("score", 0) / 10.0, 1.0)
            result["retrieval_method"] = "bm25"
            combined.append(result)
    
    return combined

def rerank_with_cross_encoder(query: str, results: List[Dict], model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2") -> List[Dict]:
    """
    Rerank results using a cross-encoder model
    """
    if not RERANKER_AVAILABLE or len(results) <= 1:
        return results
    
    try:
        # Initialize cross-encoder
        cross_encoder = CrossEncoder(model_name)
        
        # Prepare query-document pairs
        pairs = []
        for result in results:
            text = result.get("text", "")[:512]  # Truncate for model limit
            pairs.append([query, text])
        
        # Get reranking scores
        rerank_scores = cross_encoder.predict(pairs)
        
        # Update results with rerank scores
        for i, result in enumerate(results):
            result["rerank_score"] = float(rerank_scores[i])
        
        # Sort by rerank score
        results.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
        
        return results
    
    except Exception as e:
        print(f"Reranking error: {e}")
        return results
