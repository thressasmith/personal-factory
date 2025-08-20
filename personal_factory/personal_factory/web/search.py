# web/search.py
from __future__ import annotations
import asyncio, re, uuid, time
from typing import List, Dict, Any
import httpx
from ddgs import DDGS
import trafilatura
import tldextract

SAFE_EXT = (".html", ".htm", "", "/")
DEFAULT_TIMEOUT = 15.0

def _is_probably_html(url: str) -> bool:
    return url.endswith(SAFE_EXT) and not any(url.lower().endswith(ext) for ext in (
        ".pdf",".doc",".docx",".ppt",".pptx",".xls",".xlsx",".zip",".jpg",".png",".gif",".mp4",".mp3",".wav"
    ))

def domain(url: str) -> str:
    e = tldextract.extract(url)
    return ".".join([p for p in [e.domain, e.suffix] if p])

def search_ddg(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    # Free, no key. If you prefer an API later: Tavily, SerpAPI, Bing Search, Brave.
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=max_results, safesearch="moderate"))
    out = []
    seen = set()
    for r in results:
        url = r.get("href") or r.get("url") or ""
        if not url or url in seen: 
            continue
        seen.add(url)
        out.append({
            "title": r.get("title",""),
            "snippet": r.get("body",""),
            "url": url
        })
    return out

async def fetch_html(client: httpx.AsyncClient, url: str) -> str:
    try:
        r = await client.get(url, timeout=DEFAULT_TIMEOUT, follow_redirects=True, headers={
            "User-Agent": "Mozilla/5.0 (compatible; personal-factory/1.0)"
        })
        if r.status_code >= 400:
            return ""
        if "text/html" not in r.headers.get("content-type",""):
            return ""
        return r.text
    except Exception:
        return ""

def extract_text(html: str, url: str) -> Dict[str, Any]:
    downloaded = trafilatura.extract(html, include_comments=False, include_tables=True, output_format="txt")
    if not downloaded:
        return {"title":"", "text":"", "url":url}
    
    # Extract metadata including title
    try:
        metadata = trafilatura.bare_extraction(html, include_comments=False, include_tables=True)
        title = ""
        if metadata and hasattr(metadata, 'title'):
            title = metadata.title
        elif metadata and isinstance(metadata, dict):
            title = metadata.get("title", "")
    except Exception:
        title = ""
    
    return {"title": title or domain(url), "text": downloaded.strip(), "url": url}

async def gather_pages(urls: List[str], max_pages: int = 8) -> List[Dict[str, Any]]:
    urls = [u for u in urls if _is_probably_html(u)]
    urls = urls[:max_pages]
    out = []
    async with httpx.AsyncClient() as client:
        htmls = await asyncio.gather(*[fetch_html(client, u) for u in urls])
    for u, h in zip(urls, htmls):
        if not h: 
            continue
        ex = extract_text(h, u)
        if ex.get("text"):
            out.append(ex)
    return out

def filter_urls(urls: List[str], allow_domains: List[str] | None = None, block_domains: List[str] | None = None) -> List[str]:
    allow_domains = [d.lower() for d in (allow_domains or [])]
    block_domains = [d.lower() for d in (block_domains or [])]
    out = []
    for u in urls:
        d = domain(u).lower()
        if block_domains and any(b in d for b in block_domains):
            continue
        if allow_domains and not any(a in d for a in allow_domains):
            continue
        out.append(u)
    return out
