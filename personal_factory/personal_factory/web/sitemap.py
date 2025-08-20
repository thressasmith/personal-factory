import httpx
import re
import asyncio
from .search import gather_pages
from .ingest import persist_pages

SITEMAP_RE = re.compile(r"<loc>(.*?)</loc>", re.I)

async def ingest_sitemap(sitemap_url: str, max_pages: int = 50):
    """
    Ingest pages from a sitemap.xml
    
    Args:
        sitemap_url: URL to sitemap.xml
        max_pages: Maximum number of pages to process
    
    Returns:
        Dict with added/skipped URLs
    """
    try:
        async with httpx.AsyncClient() as c:
            r = await c.get(sitemap_url, timeout=15, follow_redirects=True, headers={
                "User-Agent": "Mozilla/5.0 (compatible; personal-factory/1.0)"
            })
            r.raise_for_status()
            
            # Extract URLs from sitemap
            urls = SITEMAP_RE.findall(r.text)
            
            if not urls:
                return {"added": [], "skipped": [], "note": "No URLs found in sitemap"}
            
            # Limit to max_pages
            urls = urls[:max_pages]
            
            # Filter for likely HTML pages
            html_urls = []
            for url in urls:
                # Skip common non-HTML files
                if not any(url.lower().endswith(ext) for ext in [
                    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
                    '.zip', '.rar', '.tar', '.gz', '.jpg', '.jpeg', '.png', 
                    '.gif', '.svg', '.mp3', '.mp4', '.avi', '.mov', '.xml',
                    '.json', '.css', '.js', '.ico'
                ]):
                    html_urls.append(url)
            
            if not html_urls:
                return {"added": [], "skipped": urls, "note": "No HTML pages found in sitemap"}
            
            # Limit again after filtering
            html_urls = html_urls[:max_pages]
            
            # Gather and persist pages
            pages = await gather_pages(html_urls, max_pages=max_pages)
            
            if not pages:
                return {"added": [], "skipped": html_urls, "note": "No extractable content found"}
            
            return persist_pages(pages, collection_name="personal_factory_docs")
            
    except httpx.HTTPStatusError as e:
        return {"error": f"HTTP error fetching sitemap: {e.response.status_code}"}
    except httpx.RequestError as e:
        return {"error": f"Request error: {str(e)}"}
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}

def validate_sitemap_url(url: str) -> bool:
    """Check if URL looks like a valid sitemap"""
    return (
        url.lower().endswith(('.xml', 'sitemap.xml', 'sitemap')) or
        'sitemap' in url.lower()
    )

async def discover_sitemaps(domain_url: str) -> list[str]:
    """
    Try to discover sitemaps for a domain
    
    Args:
        domain_url: Base domain URL (e.g., https://example.com)
    
    Returns:
        List of potential sitemap URLs
    """
    if not domain_url.startswith(('http://', 'https://')):
        domain_url = f"https://{domain_url}"
    
    # Remove trailing slash
    domain_url = domain_url.rstrip('/')
    
    # Common sitemap locations
    sitemap_paths = [
        '/sitemap.xml',
        '/sitemap_index.xml', 
        '/sitemaps.xml',
        '/sitemap/sitemap.xml',
        '/wp-sitemap.xml',  # WordPress
        '/feeds/all.sitemap.xml'  # Some CMSs
    ]
    
    found_sitemaps = []
    
    # Check robots.txt first
    try:
        async with httpx.AsyncClient() as client:
            robots_url = f"{domain_url}/robots.txt"
            r = await client.get(robots_url, timeout=10, follow_redirects=True)
            if r.status_code == 200:
                # Look for Sitemap: directives in robots.txt
                for line in r.text.split('\n'):
                    if line.lower().startswith('sitemap:'):
                        sitemap_url = line.split(':', 1)[1].strip()
                        found_sitemaps.append(sitemap_url)
    except:
        pass
    
    # Check common locations
    async with httpx.AsyncClient() as client:
        for path in sitemap_paths:
            try:
                sitemap_url = f"{domain_url}{path}"
                r = await client.head(sitemap_url, timeout=5, follow_redirects=True)
                if r.status_code == 200:
                    found_sitemaps.append(sitemap_url)
            except:
                continue
    
    return list(set(found_sitemaps))  # Remove duplicates
