# ui/api_client.py - API communication utilities

import requests
import json
import time
from typing import Dict, Any, Optional, List

# API configuration
API_BASE = "http://127.0.0.1:8001"
API = "http://127.0.0.1:8001"

def call_api(endpoint: str, method: str = "GET", data: Optional[Dict[str, Any]] = None, 
             files: Optional[Dict] = None) -> Dict[str, Any]:
    """Generic API call function"""
    try:
        url = f"{API_BASE}{endpoint}"
        
        if method == "GET":
            response = requests.get(url, params=data, timeout=30)
        elif method == "POST":
            if files:
                response = requests.post(url, data=data, files=files, timeout=60)
            else:
                response = requests.post(url, json=data, timeout=60)
        elif method == "DELETE":
            response = requests.delete(url, json=data, timeout=30)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        if response.status_code == 200:
            return response.json()
        else:
            error_text = response.text
            try:
                error_json = response.json()
                error_detail = error_json.get('detail', error_text)
            except:
                error_detail = error_text
            
            return {
                "error": True,
                "status_code": response.status_code,
                "message": error_detail
            }
    except requests.exceptions.Timeout:
        return {"error": True, "message": "Request timed out"}
    except requests.exceptions.ConnectionError:
        return {"error": True, "message": "Cannot connect to server. Make sure the API is running."}
    except Exception as e:
        return {"error": True, "message": f"API Error: {str(e)}"}

def call_ask(query: str, k: int = 8) -> Dict[str, Any]:
    """Call the /ask endpoint"""
    return call_api("/ask", "POST", {"query": query, "k": k})

def call_web_ask(query: str, k: int = 6, max_results: int = 10, 
                max_pages: int = 5, persist: bool = False) -> Dict[str, Any]:
    """Call the /web_ask endpoint"""
    return call_api("/web_ask", "POST", {
        "query": query,
        "k": k,
        "max_results": max_results,
        "max_pages": max_pages,
        "persist": persist
    })

def call_compose(topic: str, outputs: List[str], notes: str = "", 
                minutes: int = 8, slides_count: int = 12, chart_kind: str = "bar",
                use_web: bool = True) -> Dict[str, Any]:
    """Call the /compose endpoint"""
    return call_api("/compose", "POST", {
        "inputs": {
            "topic": topic,
            "notes": notes,
            "minutes": minutes,
            "slides_count": slides_count,
            "chart_kind": chart_kind,
            "use_web": use_web
        },
        "outputs": outputs
    })

def call_omni(query: str) -> Dict[str, Any]:
    """Call the /omni endpoint"""
    return call_api("/omni", "POST", {"query": query})

def call_ingest_files(files: List) -> Dict[str, Any]:
    """Call the /ingest_files endpoint"""
    file_data = {}
    for i, file in enumerate(files):
        if hasattr(file, 'name'):
            file_data[f'files'] = (file.name, file, 'application/octet-stream')
    
    return call_api("/ingest_files", "POST", files=file_data)

def call_ingest_batch(items: List[Dict[str, str]], 
                     collection: str = "default", tags: str = "") -> Dict[str, Any]:
    """Call the /ingest_batch endpoint"""
    return call_api("/ingest_batch", "POST", {
        "items": items,
        "collection": collection,
        "tags": tags
    })

def call_artifacts() -> Dict[str, Any]:
    """Call the /artifacts endpoint"""
    return call_api("/artifacts", "GET")

def call_settings() -> Dict[str, Any]:
    """Call the /settings endpoint"""
    return call_api("/settings", "GET")

def call_health() -> Dict[str, Any]:
    """Call the /health endpoint"""
    return call_api("/health", "GET")

def call_suggest(query: str) -> Dict[str, Any]:
    """Call the /suggest endpoint"""
    return call_api("/suggest", "POST", {"query": query})

# Chat API functions
def call_chat_new(title: Optional[str] = None) -> Dict[str, Any]:
    """Create a new chat conversation"""
    data = {}
    if title:
        data["title"] = title
    return call_api("/chat/new", "POST", data)

def call_chat_list() -> Dict[str, Any]:
    """List all chat conversations"""
    return call_api("/chat/list", "GET")

def call_chat_get(conv_id: str) -> Dict[str, Any]:
    """Get a specific chat conversation"""
    return call_api(f"/chat/{conv_id}", "GET")

def call_chat_send(conv_id: str, message: str) -> Dict[str, Any]:
    """Send a message to a chat conversation"""
    return call_api(f"/chat/{conv_id}", "POST", {"message": message})

def call_chat_delete(conv_id: str) -> Dict[str, Any]:
    """Delete a chat conversation"""
    return call_api(f"/chat/{conv_id}", "DELETE")

def call_chat_title(conv_id: str, title: str) -> Dict[str, Any]:
    """Update chat conversation title"""
    return call_api(f"/chat/{conv_id}/title", "POST", {"title": title})

def call_dictate(audio_file) -> Dict[str, Any]:
    """Call the /dictate endpoint for speech-to-text"""
    files = {"audio": (audio_file.name, audio_file, "audio/wav")}
    return call_api("/dictate", "POST", files=files)
