from typing import List
from sentence_transformers import SentenceTransformer
import numpy as np

# Global model instance
_model = None

def get_model():
    """Get or initialize the embedding model"""
    global _model
    if _model is None:
        try:
            _model = SentenceTransformer('BAAI/bge-small-en')
        except Exception:
            # Fallback to a more common model
            _model = SentenceTransformer('all-MiniLM-L6-v2')
    return _model

def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Embed a list of texts using sentence-transformers
    Returns list of embedding vectors as lists of floats
    """
    if not texts:
        return []
    
    model = get_model()
    
    # Generate embeddings
    embeddings = model.encode(texts, convert_to_tensor=False, normalize_embeddings=True)
    
    # Convert to list of lists
    if isinstance(embeddings, np.ndarray):
        embeddings = embeddings.tolist()
    
    return embeddings

def embed_single_text(text: str) -> List[float]:
    """Embed a single text string"""
    return embed_texts([text])[0]
