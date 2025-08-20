from __future__ import annotations
import re, hashlib, time, uuid
from typing import List, Dict, Any
from rag.embeddings import embed_texts
from rag.store import get_chroma_client
from ingest.loaders import smart_chunk
from .search import domain

# simple de-dup registry in SQLite (piggyback on artifacts.db)
import sqlite3, datetime
DB = "artifacts.db"

def _conn(): 
    return sqlite3.connect(DB)

def _init():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS web_docs(
            id TEXT PRIMARY KEY,
            url TEXT,
            title TEXT,
            domain TEXT,
            content_hash TEXT,
            tokens INT,
            added_at TEXT,
            credibility REAL
        )""")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS web_docs_url ON web_docs(url)")
        c.execute("CREATE INDEX IF NOT EXISTS web_docs_domain ON web_docs(domain)")

def content_hash(text: str) -> str:
    return hashlib.sha1(re.sub(r"\s+", " ", text).strip().encode()).hexdigest()

def credibility_score(url: str, title: str, text: str) -> float:
    d = domain(url).lower()
    score = 0.5
    if d.endswith(".gov") or d.endswith(".edu"): 
        score += 0.3
    if any(k in d for k in ["nih", "who", "stanford", "harvard", "mit", "oxford", "mayo", "cdc"]):
        score += 0.1
    if len(text) > 2000: 
        score += 0.05
    if any(k in title.lower() for k in ["research", "study", "journal", "official"]):
        score += 0.05
    return min(score, 1.0)

def persist_pages(pages: List[Dict[str, Any]], collection_name="personal_factory_docs") -> Dict[str, Any]:
    """
    Persist web pages to the main knowledge base with deduplication
    
    Args:
        pages: List of dicts with title, text, url
        collection_name: ChromaDB collection name
    
    Returns:
        Dict with added and skipped URLs
    """
    _init()
    client = get_chroma_client()
    col = client.get_or_create_collection(collection_name)

    added, skipped = [], []
    for p in pages:
        url = p["url"]
        title = p.get("title") or domain(url)
        text = p["text"]
        ch = content_hash(text)
        cred = credibility_score(url, title, text)
        
        # Check for duplicates
        with _conn() as c:
            r = c.execute("SELECT id FROM web_docs WHERE content_hash=? OR url=?", (ch, url)).fetchone()
        if r:
            skipped.append(url)
            continue

        # chunk → embed
        chunks = smart_chunk(text)
        docs = [c["text"] for c in chunks]
        metas = [
            {
                "source": url, 
                "title": title, 
                "section_idx": i, 
                "kind": "web", 
                "credibility": cred,
                "domain": domain(url),
                "ingested_at": datetime.datetime.utcnow().isoformat()
            } 
            for i, _ in enumerate(docs)
        ]
        embs = embed_texts(docs)
        ids = [f"web_{uuid.uuid4().hex}_{i}" for i in range(len(docs))]
        
        # Add to ChromaDB
        col.add(embeddings=embs, documents=docs, metadatas=metas, ids=ids)

        # Record in SQLite
        with _conn() as c:
            c.execute("INSERT OR REPLACE INTO web_docs VALUES(?,?,?,?,?,?,?,?)",
                      (ids[0].split("_")[1], url, title, domain(url), ch, 
                       sum(len(d) for d in docs), datetime.datetime.utcnow().isoformat(), cred))
            c.commit()
        added.append(url)
    
    return {"added": added, "skipped": skipped}

def get_web_stats() -> Dict[str, Any]:
    """Get statistics about web documents in the knowledge base"""
    _init()
    with _conn() as c:
        total = c.execute("SELECT COUNT(*) FROM web_docs").fetchone()[0]
        domains = c.execute("SELECT domain, COUNT(*) FROM web_docs GROUP BY domain ORDER BY COUNT(*) DESC LIMIT 10").fetchall()
        avg_cred = c.execute("SELECT AVG(credibility) FROM web_docs").fetchone()[0] or 0
        recent = c.execute("SELECT COUNT(*) FROM web_docs WHERE added_at > datetime('now', '-7 days')").fetchone()[0]
    
    return {
        "total_documents": total,
        "top_domains": [{"domain": d[0], "count": d[1]} for d in domains],
        "average_credibility": round(avg_cred, 3),
        "added_last_7_days": recent
    }

def search_web_docs(query: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Search web documents by title, URL, or domain"""
    _init()
    with _conn() as c:
        results = c.execute("""
            SELECT url, title, domain, credibility, added_at 
            FROM web_docs 
            WHERE title LIKE ? OR url LIKE ? OR domain LIKE ?
            ORDER BY credibility DESC, added_at DESC 
            LIMIT ?
        """, (f"%{query}%", f"%{query}%", f"%{query}%", limit)).fetchall()
    
    return [
        {
            "url": r[0],
            "title": r[1], 
            "domain": r[2],
            "credibility": r[3],
            "added_at": r[4]
        } 
        for r in results
    ]
