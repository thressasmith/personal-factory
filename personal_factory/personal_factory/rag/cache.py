import json
import hashlib
import sqlite3
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

# Cache database path
CACHE_DB = Path("data/cache.db")

def _init_cache_db():
    """Initialize the cache database"""
    CACHE_DB.parent.mkdir(exist_ok=True)
    
    with sqlite3.connect(CACHE_DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS answer_cache (
                id TEXT PRIMARY KEY,
                query_hash TEXT,
                doc_ids_hash TEXT,
                query TEXT,
                answer_json TEXT,
                created_at TEXT,
                accessed_at TEXT,
                access_count INTEGER DEFAULT 1
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_query_hash ON answer_cache(query_hash)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON answer_cache(created_at)")

def _hash_input(query: str, doc_ids: List[str]) -> str:
    """Create a hash for the query and document IDs"""
    content = f"{query}:{':'.join(sorted(doc_ids))}"
    return hashlib.sha256(content.encode()).hexdigest()

def get_cached_answer(query: str, doc_ids: List[str]) -> Optional[Dict[str, Any]]:
    """
    Get cached answer for query + document combination
    
    Args:
        query: The search query
        doc_ids: List of document IDs that were used
    
    Returns:
        Cached answer dict or None if not found
    """
    _init_cache_db()
    
    cache_key = _hash_input(query, doc_ids)
    
    with sqlite3.connect(CACHE_DB) as conn:
        cursor = conn.execute("""
            SELECT answer_json, created_at 
            FROM answer_cache 
            WHERE query_hash = ? OR (query = ? AND doc_ids_hash = ?)
            ORDER BY created_at DESC 
            LIMIT 1
        """, (cache_key, query, _hash_input("", doc_ids)))
        
        result = cursor.fetchone()
        
        if result:
            answer_json, created_at = result
            
            # Check if cache is not too old (24 hours)
            cache_time = datetime.fromisoformat(created_at)
            if datetime.now() - cache_time < timedelta(hours=24):
                
                # Update access statistics
                conn.execute("""
                    UPDATE answer_cache 
                    SET accessed_at = ?, access_count = access_count + 1
                    WHERE query_hash = ?
                """, (datetime.now().isoformat(), cache_key))
                
                try:
                    return json.loads(answer_json)
                except json.JSONDecodeError:
                    pass
    
    return None

def set_cached_answer(query: str, doc_ids: List[str], answer: Dict[str, Any]) -> None:
    """
    Cache an answer for a query + document combination
    
    Args:
        query: The search query
        doc_ids: List of document IDs that were used
        answer: The answer dict to cache
    """
    _init_cache_db()
    
    cache_key = _hash_input(query, doc_ids)
    doc_ids_hash = _hash_input("", doc_ids)
    
    answer_json = json.dumps(answer, ensure_ascii=False)
    now = datetime.now().isoformat()
    
    with sqlite3.connect(CACHE_DB) as conn:
        conn.execute("""
            INSERT OR REPLACE INTO answer_cache 
            (id, query_hash, doc_ids_hash, query, answer_json, created_at, accessed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (cache_key, cache_key, doc_ids_hash, query, answer_json, now, now))

def clear_old_cache(days: int = 7) -> int:
    """
    Clear cache entries older than specified days
    
    Args:
        days: Number of days to keep
    
    Returns:
        Number of entries cleared
    """
    _init_cache_db()
    
    cutoff = (datetime.now() - timedelta(days=days)).isoformat()
    
    with sqlite3.connect(CACHE_DB) as conn:
        cursor = conn.execute("DELETE FROM answer_cache WHERE created_at < ?", (cutoff,))
        return cursor.rowcount

def get_cache_stats() -> Dict[str, Any]:
    """Get cache statistics"""
    _init_cache_db()
    
    with sqlite3.connect(CACHE_DB) as conn:
        cursor = conn.execute("""
            SELECT 
                COUNT(*) as total_entries,
                AVG(access_count) as avg_access_count,
                MAX(access_count) as max_access_count,
                COUNT(*) FILTER (WHERE accessed_at > datetime('now', '-1 day')) as accessed_today
            FROM answer_cache
        """)
        
        stats = cursor.fetchone()
        
        return {
            "total_entries": stats[0],
            "avg_access_count": round(stats[1] or 0, 2),
            "max_access_count": stats[2] or 0,
            "accessed_today": stats[3],
            "cache_file_size": CACHE_DB.stat().st_size if CACHE_DB.exists() else 0
        }

def search_cache(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Search cached answers by query text
    
    Args:
        query: Search term
        limit: Maximum results to return
    
    Returns:
        List of matching cache entries
    """
    _init_cache_db()
    
    with sqlite3.connect(CACHE_DB) as conn:
        cursor = conn.execute("""
            SELECT query, answer_json, created_at, access_count
            FROM answer_cache 
            WHERE query LIKE ?
            ORDER BY access_count DESC, created_at DESC
            LIMIT ?
        """, (f"%{query}%", limit))
        
        results = []
        for row in cursor.fetchall():
            try:
                answer = json.loads(row[1])
                results.append({
                    "query": row[0],
                    "summary": answer.get("summary", "")[:200],
                    "created_at": row[2],
                    "access_count": row[3]
                })
            except json.JSONDecodeError:
                continue
        
        return results
