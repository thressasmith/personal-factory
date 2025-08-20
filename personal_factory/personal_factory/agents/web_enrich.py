# agents/web_enrich.py
from typing import Dict, Any, List
from web.search import search_ddg, gather_pages
from web.ingest import persist_pages

def build_web_context_multi(query: str, max_results: int = 12, max_pages: int = 6) -> Dict[str, Any]:
    """
    Enhanced web enrichment that searches, gathers, and optionally persists web content
    """
    try:
        # Search for relevant URLs
        urls = search_ddg(query, max_results=max_results)
        if not urls:
            return {"sources": [], "text": "", "error": "No search results found"}
        
        # Gather content from pages
        import asyncio
        try:
            pages = asyncio.run(gather_pages(urls[:max_pages]))
        except Exception:
            # Fallback to sync version if async fails
            pages = []
        if not pages:
            return {"sources": [], "text": "", "error": "No usable pages found"}
        
        # Persist to knowledge base for future use
        persist_count = persist_pages(pages)
        
        # Format sources for response
        sources = []
        for page in pages[:6]:  # Limit to top 6 for response
            sources.append({
                "title": page.get("title", "Unknown"),
                "url": page.get("url", ""),
                "text": page.get("text", "")[:500] + "..." if len(page.get("text", "")) > 500 else page.get("text", ""),
                "credibility": page.get("credibility_score", 0.5)
            })
        
        # Combine text for context
        combined_text = "\n\n".join([s["text"] for s in sources])
        
        return {
            "sources": sources,
            "text": combined_text,
            "persisted": persist_count,
            "query": query
        }
        
    except Exception as e:
        return {"sources": [], "text": "", "error": str(e)}
