"""
FREE-ONLY MCP (Model Context Protocol) Tools
Only uses completely free APIs, tools, and services
"""
import os
import json
import requests
from typing import Dict, Any, List, Optional
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class FreeMCPTools:
    """Collection of completely free MCP-compatible tools"""
    
    def __init__(self):
        self.tools = {
            "web_search_free": self._web_search_free,
            "wikipedia_search": self._wikipedia_search,
            "github_search": self._github_search,
            "arxiv_search": self._arxiv_search,
            "weather_free": self._weather_free,
            "news_free": self._news_free,
            "translate_free": self._translate_free,
            "qr_generate": self._qr_generate,
            "text_to_speech_free": self._text_to_speech_free,
            "image_generate_free": self._image_generate_free,
            "pdf_extract_free": self._pdf_extract_free,
            "file_operations": self._file_operations,
            "math_calculate": self._math_calculate,
            "json_validate": self._json_validate,
            "url_shortener_free": self._url_shortener_free,
            "cryptocurrency_free": self._cryptocurrency_free
        }
    
    def get_available_tools(self) -> List[str]:
        """Get list of available free tools"""
        return list(self.tools.keys())
    
    def execute_tool(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """Execute a free tool by name"""
        if tool_name not in self.tools:
            return {"error": f"Tool {tool_name} not found", "success": False}
        
        try:
            result = self.tools[tool_name](**kwargs)
            return {"result": result, "success": True, "cost": "FREE"}
        except Exception as e:
            logger.error(f"Tool {tool_name} failed: {e}")
            return {"error": str(e), "success": False, "cost": "FREE"}
    
    def _web_search_free(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """Free web search using DuckDuckGo"""
        try:
            # Use DuckDuckGo Instant Answer API (completely free)
            url = f"https://api.duckduckgo.com/?q={query}&format=json&no_html=1&skip_disambig=1"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            results = []
            
            # Extract instant answer
            if data.get("AbstractText"):
                results.append({
                    "title": data.get("Heading", "DuckDuckGo Result"),
                    "snippet": data["AbstractText"],
                    "url": data.get("AbstractURL", ""),
                    "source": "DuckDuckGo"
                })
            
            # Extract related topics
            for topic in data.get("RelatedTopics", [])[:max_results-1]:
                if isinstance(topic, dict) and topic.get("Text"):
                    results.append({
                        "title": topic.get("FirstURL", "").split("/")[-1].replace("_", " "),
                        "snippet": topic["Text"],
                        "url": topic.get("FirstURL", ""),
                        "source": "DuckDuckGo"
                    })
            
            return {"results": results, "query": query, "total": len(results)}
            
        except Exception as e:
            return {"error": str(e), "results": [], "query": query}
    
    def _wikipedia_search(self, query: str, max_results: int = 3) -> Dict[str, Any]:
        """Free Wikipedia search"""
        try:
            # Wikipedia API is completely free
            search_url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + query.replace(" ", "_")
            response = requests.get(search_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "title": data.get("title", ""),
                    "summary": data.get("extract", ""),
                    "url": data.get("content_urls", {}).get("desktop", {}).get("page", ""),
                    "thumbnail": data.get("thumbnail", {}).get("source", ""),
                    "source": "Wikipedia"
                }
            else:
                return {"error": "Page not found", "query": query}
                
        except Exception as e:
            return {"error": str(e), "query": query}
    
    def _github_search(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """Free GitHub repository search"""
        try:
            # GitHub API has free tier
            url = f"https://api.github.com/search/repositories?q={query}&sort=stars&order=desc&per_page={max_results}"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            results = []
            for repo in data.get("items", []):
                results.append({
                    "name": repo["full_name"],
                    "description": repo.get("description", ""),
                    "url": repo["html_url"],
                    "stars": repo["stargazers_count"],
                    "language": repo.get("language", ""),
                    "updated": repo["updated_at"]
                })
            
            return {"results": results, "query": query, "total": len(results)}
            
        except Exception as e:
            return {"error": str(e), "query": query}
    
    def _arxiv_search(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """Free arXiv paper search"""
        try:
            # arXiv API is completely free
            url = f"http://export.arxiv.org/api/query?search_query=all:{query}&start=0&max_results={max_results}"
            response = requests.get(url, timeout=15)
            
            # Parse XML response (simplified)
            content = response.text
            results = []
            
            # Basic XML parsing (would be better with proper XML parser)
            entries = content.split("<entry>")[1:]  # Skip first split
            
            for entry in entries[:max_results]:
                title_start = entry.find("<title>") + 7
                title_end = entry.find("</title>")
                title = entry[title_start:title_end].strip() if title_start > 6 else "Unknown"
                
                summary_start = entry.find("<summary>") + 9
                summary_end = entry.find("</summary>")
                summary = entry[summary_start:summary_end].strip() if summary_start > 8 else "No summary"
                
                id_start = entry.find("<id>") + 4
                id_end = entry.find("</id>")
                paper_id = entry[id_start:id_end].strip() if id_start > 3 else ""
                
                results.append({
                    "title": title,
                    "summary": summary[:300] + "..." if len(summary) > 300 else summary,
                    "url": paper_id,
                    "source": "arXiv"
                })
            
            return {"results": results, "query": query, "total": len(results)}
            
        except Exception as e:
            return {"error": str(e), "query": query}
    
    def _weather_free(self, location: str) -> Dict[str, Any]:
        """Free weather information"""
        try:
            # Use wttr.in - completely free weather service
            url = f"https://wttr.in/{location}?format=j1"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            current = data["current_condition"][0]
            return {
                "location": location,
                "temperature": current["temp_C"] + "°C",
                "condition": current["weatherDesc"][0]["value"],
                "humidity": current["humidity"] + "%",
                "wind": current["windspeedKmph"] + " km/h",
                "source": "wttr.in"
            }
            
        except Exception as e:
            return {"error": str(e), "location": location}
    
    def _news_free(self, query: str = "technology", max_results: int = 5) -> Dict[str, Any]:
        """Free news search"""
        try:
            # Use RSS feeds (completely free)
            rss_urls = {
                "technology": "https://feeds.feedburner.com/TechCrunch",
                "science": "https://feeds.feedburner.com/ScienceDaily",
                "general": "https://feeds.bbci.co.uk/news/rss.xml"
            }
            
            url = rss_urls.get(query.lower(), rss_urls["general"])
            response = requests.get(url, timeout=10)
            
            # Basic RSS parsing (simplified)
            content = response.text
            items = content.split("<item>")[1:][:max_results]
            
            results = []
            for item in items:
                title_start = item.find("<title>") + 7
                title_end = item.find("</title>")
                title = item[title_start:title_end] if title_start > 6 else "Unknown"
                
                link_start = item.find("<link>") + 6
                link_end = item.find("</link>")
                link = item[link_start:link_end] if link_start > 5 else ""
                
                results.append({
                    "title": title.strip(),
                    "url": link.strip(),
                    "source": "RSS Feed"
                })
            
            return {"results": results, "query": query, "total": len(results)}
            
        except Exception as e:
            return {"error": str(e), "query": query}
    
    def _translate_free(self, text: str, target_lang: str = "en") -> Dict[str, Any]:
        """Free translation (mock - would need free translation API)"""
        # This is a placeholder - you could integrate with free translation APIs
        return {
            "original": text,
            "translated": f"[Translated to {target_lang}] {text}",
            "source_lang": "auto",
            "target_lang": target_lang,
            "service": "Mock Translation"
        }
    
    def _qr_generate(self, text: str, size: str = "200x200") -> Dict[str, Any]:
        """Generate QR code using free service"""
        try:
            # Use qr-server.com (free QR code API)
            url = f"https://api.qrserver.com/v1/create-qr-code/?size={size}&data={text}"
            return {
                "qr_url": url,
                "text": text,
                "size": size,
                "service": "qr-server.com"
            }
        except Exception as e:
            return {"error": str(e), "text": text}
    
    def _text_to_speech_free(self, text: str, language: str = "en") -> Dict[str, Any]:
        """Free text-to-speech (local)"""
        try:
            # Use system TTS (completely free)
            import pyttsx3
            engine = pyttsx3.init()
            
            # Save to file
            output_file = f"tts_output_{hash(text) % 10000}.wav"
            engine.save_to_file(text, output_file)
            engine.runAndWait()
            
            return {
                "text": text,
                "audio_file": output_file,
                "language": language,
                "service": "pyttsx3 (local)"
            }
        except Exception as e:
            return {"error": str(e), "text": text}
    
    def _image_generate_free(self, prompt: str) -> Dict[str, Any]:
        """Free image generation (placeholder)"""
        # This would require integration with free image generation APIs
        # For now, return a placeholder
        return {
            "prompt": prompt,
            "image_url": "https://via.placeholder.com/512x512?text=Generated+Image",
            "service": "Placeholder (Free image generation would go here)",
            "note": "Integrate with Stable Diffusion API or similar free service"
        }
    
    def _pdf_extract_free(self, pdf_path: str) -> Dict[str, Any]:
        """Free PDF text extraction"""
        try:
            import pypdf
            
            with open(pdf_path, 'rb') as file:
                reader = pypdf.PdfReader(file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"
                
                return {
                    "file": pdf_path,
                    "text": text,
                    "pages": len(reader.pages),
                    "service": "pypdf (free)"
                }
        except Exception as e:
            return {"error": str(e), "file": pdf_path}
    
    def _file_operations(self, operation: str, **kwargs) -> Dict[str, Any]:
        """Free file operations"""
        try:
            if operation == "read":
                with open(kwargs["path"], 'r') as f:
                    content = f.read()
                return {"content": content, "path": kwargs["path"]}
            
            elif operation == "write":
                with open(kwargs["path"], 'w') as f:
                    f.write(kwargs["content"])
                return {"success": True, "path": kwargs["path"]}
            
            elif operation == "list":
                path = Path(kwargs.get("path", "."))
                files = [str(f) for f in path.iterdir()]
                return {"files": files, "path": str(path)}
            
            else:
                return {"error": f"Unknown operation: {operation}"}
                
        except Exception as e:
            return {"error": str(e), "operation": operation}
    
    def _math_calculate(self, expression: str) -> Dict[str, Any]:
        """Free mathematical calculations"""
        try:
            # Safe evaluation
            import ast
            import operator
            
            # Supported operations
            ops = {
                ast.Add: operator.add,
                ast.Sub: operator.sub,
                ast.Mult: operator.mul,
                ast.Div: operator.truediv,
                ast.Pow: operator.pow,
                ast.USub: operator.neg,
            }
            
            def eval_expr(node):
                if isinstance(node, ast.Num):
                    return node.n
                elif isinstance(node, ast.BinOp):
                    return ops[type(node.op)](eval_expr(node.left), eval_expr(node.right))
                elif isinstance(node, ast.UnaryOp):
                    return ops[type(node.op)](eval_expr(node.operand))
                else:
                    raise TypeError(node)
            
            result = eval_expr(ast.parse(expression, mode='eval').body)
            return {"expression": expression, "result": result, "service": "Python AST"}
            
        except Exception as e:
            return {"error": str(e), "expression": expression}
    
    def _json_validate(self, json_string: str) -> Dict[str, Any]:
        """Free JSON validation"""
        try:
            parsed = json.loads(json_string)
            return {
                "valid": True,
                "parsed": parsed,
                "type": type(parsed).__name__,
                "service": "Python JSON"
            }
        except Exception as e:
            return {
                "valid": False,
                "error": str(e),
                "json_string": json_string[:100] + "..." if len(json_string) > 100 else json_string
            }
    
    def _url_shortener_free(self, url: str) -> Dict[str, Any]:
        """Free URL shortening (mock)"""
        # This would integrate with free URL shortening services
        short_url = f"https://short.ly/{hash(url) % 100000}"
        return {
            "original_url": url,
            "short_url": short_url,
            "service": "Mock Shortener (integrate with is.gd or similar free service)"
        }
    
    def _cryptocurrency_free(self, symbol: str = "bitcoin") -> Dict[str, Any]:
        """Free cryptocurrency prices"""
        try:
            # CoinGecko has free API
            url = f"https://api.coingecko.com/api/v3/simple/price?ids={symbol}&vs_currencies=usd"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if symbol in data:
                return {
                    "symbol": symbol,
                    "price_usd": data[symbol]["usd"],
                    "service": "CoinGecko (free)"
                }
            else:
                return {"error": "Symbol not found", "symbol": symbol}
                
        except Exception as e:
            return {"error": str(e), "symbol": symbol}

# Global instance
free_mcp_tools = FreeMCPTools()

