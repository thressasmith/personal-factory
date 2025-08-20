import feedparser
import asyncio
from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs
from .search import domain
from .ingest import persist_pages

def yt_id(url: str):
    """Extract YouTube video ID from URL"""
    # supports youtu.be and youtube.com/watch?v=
    u = urlparse(url)
    if "youtu" not in u.netloc: 
        return None
    if u.netloc == "youtu.be":
        return u.path.strip("/")
    qs = parse_qs(u.query)
    return qs.get("v", [None])[0]

def fetch_yt_transcript(video_url: str):
    """Fetch YouTube transcript for a video"""
    vid = yt_id(video_url)
    if not vid: 
        return None
    try:
        # Try English first, then any available language
        segs = YouTubeTranscriptApi.get_transcript(vid, languages=["en", "en-US"])
        text = "\n".join(s["text"] for s in segs if s.get("text"))
        title = f"YouTube Transcript {vid}"
        
        # Try to get video title from the transcript API
        try:
            transcript_list = YouTubeTranscriptApi.list_transcripts(vid)
            # This might not work, but we'll try
            title = f"YouTube Video {vid}"
        except:
            title = f"YouTube Transcript {vid}"
            
        return {"title": title, "text": text, "url": video_url}
    except Exception as e:
        print(f"Could not fetch transcript for {video_url}: {e}")
        return None

def fetch_rss_items(feed_url: str, limit: int = 10):
    """Fetch items from an RSS/Atom feed"""
    try:
        d = feedparser.parse(feed_url)
        items = []
        for e in d.entries[:limit]:
            url = e.get("link")
            title = e.get("title", "")
            summary = (e.get("summary") or "").strip()
            published = e.get("published", "")
            items.append({
                "url": url, 
                "title": title, 
                "summary": summary,
                "published": published
            })
        return items
    except Exception as e:
        print(f"Error fetching RSS feed {feed_url}: {e}")
        return []

async def ingest_rss(feed_url: str, limit: int = 10):
    """
    Ingest latest posts from an RSS feed
    
    Args:
        feed_url: RSS/Atom feed URL
        limit: Maximum number of items to fetch
    
    Returns:
        Dict with added/skipped URLs
    """
    items = fetch_rss_items(feed_url, limit)
    urls = [i["url"] for i in items if i.get("url")]
    
    if not urls:
        return {"added": [], "skipped": [], "note": "No URLs found in feed"}
    
    from .search import gather_pages
    pages = await gather_pages(urls, max_pages=limit)
    
    # Enhance pages with RSS metadata
    for page in pages:
        # Find matching RSS item
        matching_item = next((item for item in items if item["url"] == page["url"]), None)
        if matching_item and not page.get("title"):
            page["title"] = matching_item["title"]
    
    return persist_pages(pages, collection_name="personal_factory_docs")

def ingest_youtube(urls: list[str]):
    """
    Ingest YouTube video transcripts
    
    Args:
        urls: List of YouTube video URLs
    
    Returns:
        Dict with added/skipped URLs
    """
    pages = []
    for u in urls:
        ex = fetch_yt_transcript(u)
        if ex: 
            pages.append(ex)
    
    if not pages:
        return {"added": [], "skipped": urls, "note": "No transcripts found"}
    
    return persist_pages(pages, collection_name="personal_factory_docs")

def get_feed_info(feed_url: str):
    """Get basic information about an RSS feed"""
    try:
        d = feedparser.parse(feed_url)
        return {
            "title": d.feed.get("title", "Unknown Feed"),
            "description": d.feed.get("description", ""),
            "link": d.feed.get("link", ""),
            "total_entries": len(d.entries),
            "latest_entry": d.entries[0].get("published", "") if d.entries else ""
        }
    except Exception as e:
        return {"error": str(e)}

def test_youtube_transcript(video_url: str):
    """Test if a YouTube video has available transcripts"""
    vid = yt_id(video_url)
    if not vid:
        return {"error": "Invalid YouTube URL"}
    
    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(vid)
        available_languages = []
        for transcript in transcript_list:
            available_languages.append({
                "language": transcript.language,
                "language_code": transcript.language_code,
                "is_generated": transcript.is_generated
            })
        
        return {
            "video_id": vid,
            "has_transcripts": len(available_languages) > 0,
            "available_languages": available_languages
        }
    except Exception as e:
        return {"error": str(e), "video_id": vid}
