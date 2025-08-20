import os
import re
import hashlib
from typing import List, Dict, Union, Set
from pathlib import Path

def load_pdf(path_or_bytes: Union[str, bytes]) -> str:
    """Load text from PDF file or bytes"""
    try:
        from pypdf import PdfReader
        import io
        
        if isinstance(path_or_bytes, bytes):
            reader = PdfReader(io.BytesIO(path_or_bytes))
        else:
            reader = PdfReader(path_or_bytes)
        
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        
        return clean_text(text)
    
    except ImportError:
        raise ImportError("pypdf is required for PDF loading")
    except Exception as e:
        raise Exception(f"Error loading PDF: {str(e)}")

def load_url(url: str) -> str:
    """Load text from URL using trafilatura"""
    try:
        import trafilatura
        
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            raise Exception("Failed to fetch URL")
        
        text = trafilatura.extract(downloaded)
        if not text:
            raise Exception("Failed to extract text from URL")
        
        return clean_text(text)
    
    except ImportError:
        raise ImportError("trafilatura is required for URL loading")
    except Exception as e:
        raise Exception(f"Error loading URL: {str(e)}")

def load_text(text: str) -> str:
    """Pass-through for plain text, with cleaning"""
    return clean_text(text)

def clean_text(text: str) -> str:
    """Clean and normalize text"""
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove common boilerplate patterns
    text = re.sub(r'<script.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)  # Remove remaining HTML tags
    
    # Normalize unicode
    text = text.encode('utf-8', errors='ignore').decode('utf-8')
    
    # Strip and ensure single spacing
    text = ' '.join(text.split())
    
    return text.strip()

def dedup_chunks(chunks: List[str], similarity_threshold: float = 0.8) -> List[str]:
    """
    Remove near-duplicate chunks using simple overlap detection
    
    Args:
        chunks: List of text chunks
        similarity_threshold: Overlap threshold (0.8 = 80% similar)
    
    Returns:
        Deduplicated list of chunks
    """
    if not chunks:
        return chunks
    
    # Normalize chunks for comparison
    normalized = []
    for chunk in chunks:
        # Simple normalization: lowercase, remove extra whitespace
        norm = re.sub(r'\s+', ' ', chunk.lower().strip())
        normalized.append(norm)
    
    # Keep track of which chunks to keep
    keep_indices = set()
    
    for i, chunk_a in enumerate(normalized):
        is_duplicate = False
        words_a = set(chunk_a.split())
        
        # Compare with previously kept chunks
        for j in keep_indices:
            if j >= i:
                continue
                
            chunk_b = normalized[j]
            words_b = set(chunk_b.split())
            
            # Calculate Jaccard similarity (intersection / union)
            if len(words_a) == 0 and len(words_b) == 0:
                similarity = 1.0
            elif len(words_a) == 0 or len(words_b) == 0:
                similarity = 0.0
            else:
                intersection = len(words_a & words_b)
                union = len(words_a | words_b)
                similarity = intersection / union if union > 0 else 0.0
            
            if similarity >= similarity_threshold:
                is_duplicate = True
                break
        
        if not is_duplicate:
            keep_indices.add(i)
    
    # Return deduplicated chunks
    return [chunks[i] for i in sorted(keep_indices)]

def smart_chunk(text: str, target: int = 1000, overlap: int = 150) -> List[Dict]:
    """
    Intelligently chunk text into overlapping segments
    Returns list of dicts with text, section_idx, start, end
    """
    if not text or len(text.strip()) == 0:
        return []
    
    # Split into paragraphs first
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    
    chunks = []
    current_chunk = ""
    current_start = 0
    section_idx = 0
    
    for paragraph in paragraphs:
        # If adding this paragraph would exceed target size, finalize current chunk
        max_chunk_size = target + 200
        min_chunk_size = target - 200
        if current_chunk and len(current_chunk) + len(paragraph) > max_chunk_size:
            if len(current_chunk) >= min_chunk_size:
                chunks.append({
                    "text": current_chunk.strip(),
                    "section_idx": section_idx,
                    "start": current_start,
                    "end": current_start + len(current_chunk)
                })
                
                # Start new chunk with overlap
                overlap_text = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
                current_chunk = overlap_text + " " + paragraph
                current_start = current_start + len(current_chunk) - len(overlap_text) - len(paragraph) - 1
                section_idx += 1
            else:
                # Current chunk too small, just add paragraph
                current_chunk += " " + paragraph if current_chunk else paragraph
        else:
            # Add paragraph to current chunk
            current_chunk += " " + paragraph if current_chunk else paragraph
    
    # Add final chunk if it exists and meets minimum size
    if current_chunk and len(current_chunk.strip()) >= min_chunk_size:
        chunks.append({
            "text": current_chunk.strip(),
            "section_idx": section_idx,
            "start": current_start,
            "end": current_start + len(current_chunk)
        })
    elif current_chunk and chunks:
        # Merge small final chunk with last chunk
        chunks[-1]["text"] += " " + current_chunk.strip()
        chunks[-1]["end"] = current_start + len(current_chunk)
    elif current_chunk:
        # Only chunk and it's small - keep it anyway
        chunks.append({
            "text": current_chunk.strip(),
            "section_idx": section_idx,
            "start": current_start,
            "end": current_start + len(current_chunk)
        })
    
    # Deduplicate chunks
    chunk_texts = [chunk["text"] for chunk in chunks]
    deduped_texts = dedup_chunks(chunk_texts)
    
    # Rebuild chunks with deduplication
    final_chunks = []
    for i, deduped_text in enumerate(deduped_texts):
        # Find the original chunk
        for original_chunk in chunks:
            if original_chunk["text"] == deduped_text:
                final_chunks.append({
                    "text": deduped_text,
                    "section_idx": i,
                    "start": original_chunk["start"],
                    "end": original_chunk["end"]
                })
                break
    
    return final_chunks
