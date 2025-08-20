# integrations/notion_client.py - Notion API integration
import os
from typing import Dict, Any, Optional, List
from pathlib import Path
import json
from datetime import datetime

from config.settings import NOTION_TOKEN, NOTION_DATABASE_ID


class NotionPusher:
    def __init__(self):
        self.token = NOTION_TOKEN
        self.database_id = NOTION_DATABASE_ID
        self.client = None
        
        if self.token:
            try:
                from notion_client import Client
                self.client = Client(auth=self.token)
            except ImportError:
                print("notion-client not installed")
    
    def is_configured(self) -> bool:
        """Check if Notion is properly configured"""
        return bool(self.client and self.token and self.database_id)
    
    def push_artifact(self, artifact: Dict[str, Any], run_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Push an artifact to Notion"""
        if not self.is_configured():
            return {"success": False, "error": "Notion not configured"}
        
        try:
            title = artifact.get("title", "Untitled Artifact")
            artifact_type = artifact.get("type", "unknown")
            path = artifact.get("path", "")
            content = self._extract_content(path, artifact_type)
            
            # Create page properties
            properties = {
                "Name": {"title": [{"text": {"content": title}}]},
                "Type": {"select": {"name": artifact_type.upper()}},
                "Created": {"date": {"start": datetime.now().isoformat()}},
                "Source": {"rich_text": [{"text": {"content": "Personal Factory"}}]}
            }
            
            # Add run context if available
            if run_context:
                query = run_context.get("query", "")
                tags = run_context.get("tags", [])
                if query:
                    properties["Query"] = {"rich_text": [{"text": {"content": query}}]}
                if tags:
                    properties["Tags"] = {"multi_select": [{"name": tag} for tag in tags[:10]]}
            
            # Create the page
            page_data = {
                "parent": {"database_id": self.database_id},
                "properties": properties
            }
            
            # Add content as blocks
            if content:
                page_data["children"] = self._content_to_blocks(content, artifact_type)
            
            response = self.client.pages.create(**page_data)
            
            return {
                "success": True,
                "notion_url": response.get("url", ""),
                "page_id": response.get("id", ""),
                "title": title
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _extract_content(self, path: str, artifact_type: str) -> str:
        """Extract text content from artifact file"""
        if not path or not os.path.exists(path):
            return ""
        
        try:
            if artifact_type in ["txt", "md"]:
                with open(path, 'r', encoding='utf-8') as f:
                    return f.read()
            elif artifact_type == "pdf":
                # For PDF, try to extract text (basic implementation)
                try:
                    import PyPDF2
                    with open(path, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        text = ""
                        for page in reader.pages[:5]:  # First 5 pages only
                            text += page.extract_text() + "\n"
                        return text[:8000]  # Limit to 8k chars
                except:
                    return f"[PDF content from {path}]"
            else:
                return f"[{artifact_type.upper()} content from {path}]"
        except:
            return ""
    
    def _content_to_blocks(self, content: str, artifact_type: str) -> List[Dict[str, Any]]:
        """Convert content to Notion blocks"""
        blocks = []
        
        if artifact_type == "md":
            # Basic markdown to Notion blocks conversion
            lines = content.split('\n')
            current_block = []
            
            for line in lines:
                line = line.strip()
                if not line:
                    if current_block:
                        blocks.append({
                            "object": "block",
                            "type": "paragraph",
                            "paragraph": {
                                "rich_text": [{"type": "text", "text": {"content": "\n".join(current_block)}}]
                            }
                        })
                        current_block = []
                    continue
                
                if line.startswith('# '):
                    if current_block:
                        blocks.append({
                            "object": "block",
                            "type": "paragraph", 
                            "paragraph": {"rich_text": [{"type": "text", "text": {"content": "\n".join(current_block)}}]}
                        })
                        current_block = []
                    
                    blocks.append({
                        "object": "block",
                        "type": "heading_1",
                        "heading_1": {
                            "rich_text": [{"type": "text", "text": {"content": line[2:]}}]
                        }
                    })
                elif line.startswith('## '):
                    if current_block:
                        blocks.append({
                            "object": "block", 
                            "type": "paragraph",
                            "paragraph": {"rich_text": [{"type": "text", "text": {"content": "\n".join(current_block)}}]}
                        })
                        current_block = []
                    
                    blocks.append({
                        "object": "block",
                        "type": "heading_2", 
                        "heading_2": {
                            "rich_text": [{"type": "text", "text": {"content": line[3:]}}]
                        }
                    })
                else:
                    current_block.append(line)
            
            if current_block:
                blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": [{"type": "text", "text": {"content": "\n".join(current_block)}}]}
                })
        else:
            # Simple text content
            # Split into chunks of 2000 chars (Notion limit)
            chunks = [content[i:i+2000] for i in range(0, len(content), 2000)]
            for chunk in chunks[:10]:  # Max 10 blocks
                blocks.append({
                    "object": "block",
                    "type": "paragraph", 
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": chunk}}]
                    }
                })
        
        return blocks
    
    def push_brief(self, title: str, content: str, tags: List[str] = None) -> Dict[str, Any]:
        """Push a brief/summary to Notion"""
        if not self.is_configured():
            return {"success": False, "error": "Notion not configured"}
        
        try:
            properties = {
                "Name": {"title": [{"text": {"content": title}}]},
                "Type": {"select": {"name": "BRIEF"}},
                "Created": {"date": {"start": datetime.now().isoformat()}},
                "Source": {"rich_text": [{"text": {"content": "Personal Factory"}}]}
            }
            
            if tags:
                properties["Tags"] = {"multi_select": [{"name": tag} for tag in tags[:10]]}
            
            # Split content into paragraphs
            blocks = []
            paragraphs = content.split('\n\n')
            for para in paragraphs[:20]:  # Max 20 paragraphs
                if para.strip():
                    blocks.append({
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"type": "text", "text": {"content": para.strip()}}]
                        }
                    })
            
            page_data = {
                "parent": {"database_id": self.database_id},
                "properties": properties,
                "children": blocks
            }
            
            response = self.client.pages.create(**page_data)
            
            return {
                "success": True,
                "notion_url": response.get("url", ""),
                "page_id": response.get("id", ""),
                "title": title
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}


# Global instance
notion_pusher = NotionPusher()
