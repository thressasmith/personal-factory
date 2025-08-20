import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
import uuid
import os
from pathlib import Path

from .embeddings import embed_texts, embed_single_text

# Global client instance
_client = None
_collection = None

def get_client():
    """Get or initialize ChromaDB client"""
    global _client
    if _client is None:
        # Create persistent storage directory
        persist_dir = Path(".chroma")
        persist_dir.mkdir(exist_ok=True)
        
        _client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=Settings(anonymized_telemetry=False)
        )
    return _client

def get_collection():
    """Get or create the main collection"""
    global _collection
    if _collection is None:
        client = get_client()
        _collection = client.get_or_create_collection(
            name="personal_factory_docs",
            metadata={"hnsw:space": "cosine"}
        )
    return _collection

def upsert(texts: List[str], metadata: List[Dict[str, Any]], ids: Optional[List[str]] = None):
    """
    Upsert texts with metadata into the vector store
    """
    if not texts:
        return
    
    # Generate embeddings
    embeddings = embed_texts(texts)
    
    # Generate IDs if not provided
    if ids is None:
        ids = [str(uuid.uuid4()) for _ in texts]
    
    # Get collection and upsert
    collection = get_collection()
    
    collection.upsert(
        documents=texts,
        embeddings=embeddings,
        metadatas=metadata,
        ids=ids
    )

def query(query_text: str, k: int = 6) -> List[Dict[str, Any]]:
    """
    Query the vector store for similar documents
    Returns list of dicts with text, score, metadata
    """
    if not query_text.strip():
        return []
    
    # Generate query embedding
    query_embedding = embed_single_text(query_text)
    
    # Query collection
    collection = get_collection()
    
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        include=["documents", "metadatas", "distances"]
    )
    
    # Format results
    docs = []
    if results["documents"] and results["documents"][0]:
        for i, doc in enumerate(results["documents"][0]):
            score = 1.0 - results["distances"][0][i]  # Convert distance to similarity
            metadata = results["metadatas"][0][i] if results["metadatas"] else {}
            
            docs.append({
                "text": doc,
                "score": score,
                "metadata": metadata
            })
    
    return docs

def clear_collection():
    """Clear all documents from the collection"""
    collection = get_collection()
    collection.delete()

def get_collection_stats():
    """Get basic stats about the collection"""
    collection = get_collection()
    count = collection.count()
    return {"document_count": count}

def get_chroma_client():
    """Get the ChromaDB client for direct collection management"""
    persist_dir = Path(".chroma")
    persist_dir.mkdir(exist_ok=True)
    
    client = chromadb.PersistentClient(
        path=str(persist_dir),
        settings=Settings(anonymized_telemetry=False)
    )
    return client
