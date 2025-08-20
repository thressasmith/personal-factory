# integrations/google_docs.py - Google Docs API integration
import os
import json
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime

from config.settings import GOOGLE_CREDENTIALS_PATH, GOOGLE_FOLDER_ID


class GoogleDocsPusher:
    def __init__(self):
        self.credentials_path = GOOGLE_CREDENTIALS_PATH
        self.folder_id = GOOGLE_FOLDER_ID
        self.docs_service = None
        self.drive_service = None
        
        if self.credentials_path and os.path.exists(self.credentials_path):
            try:
                from google.oauth2.service_account import Credentials
                from googleapiclient.discovery import build
                
                credentials = Credentials.from_service_account_file(
                    self.credentials_path,
                    scopes=[
                        'https://www.googleapis.com/auth/documents',
                        'https://www.googleapis.com/auth/drive'
                    ]
                )
                
                self.docs_service = build('docs', 'v1', credentials=credentials)
                self.drive_service = build('drive', 'v3', credentials=credentials)
                
            except ImportError:
                print("Google API client not installed")
            except Exception as e:
                print(f"Google Docs auth failed: {e}")
    
    def is_configured(self) -> bool:
        """Check if Google Docs is properly configured"""
        return bool(self.docs_service and self.drive_service)
    
    def push_artifact(self, artifact: Dict[str, Any], run_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Push an artifact to Google Docs"""
        if not self.is_configured():
            return {"success": False, "error": "Google Docs not configured"}
        
        try:
            title = artifact.get("title", "Untitled Artifact")
            artifact_type = artifact.get("type", "unknown")
            path = artifact.get("path", "")
            content = self._extract_content(path, artifact_type)
            
            # Create Google Doc
            doc_title = f"{title} - {datetime.now().strftime('%Y%m%d')}"
            
            # Create document
            doc = self.docs_service.documents().create(body={'title': doc_title}).execute()
            doc_id = doc['documentId']
            
            # Add content
            if content:
                requests = self._content_to_requests(content, run_context)
                if requests:
                    self.docs_service.documents().batchUpdate(
                        documentId=doc_id,
                        body={'requests': requests}
                    ).execute()
            
            # Move to folder if specified
            if self.folder_id:
                try:
                    self.drive_service.files().update(
                        fileId=doc_id,
                        addParents=self.folder_id,
                        fields='id, parents'
                    ).execute()
                except:
                    pass  # Folder move is optional
            
            # Get shareable link
            doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
            
            return {
                "success": True,
                "google_docs_url": doc_url,
                "doc_id": doc_id,
                "title": doc_title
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
                # For PDF, try to extract text
                try:
                    import PyPDF2
                    with open(path, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        text = ""
                        for page in reader.pages[:10]:  # First 10 pages
                            text += page.extract_text() + "\n"
                        return text[:20000]  # Limit to 20k chars
                except:
                    return f"[PDF content from {path}]"
            else:
                return f"[{artifact_type.upper()} content from {path}]"
        except:
            return ""
    
    def _content_to_requests(self, content: str, run_context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Convert content to Google Docs API requests"""
        requests = []
        index = 1  # Start at index 1 (after title)
        
        # Add metadata header
        if run_context:
            query = run_context.get("query", "")
            tags = run_context.get("tags", [])
            
            if query:
                requests.append({
                    'insertText': {
                        'location': {'index': index},
                        'text': f"Generated from: {query}\n"
                    }
                })
                index += len(f"Generated from: {query}\n")
                
                # Style the metadata
                requests.append({
                    'updateTextStyle': {
                        'range': {'startIndex': 1, 'endIndex': index},
                        'textStyle': {'italic': True, 'foregroundColor': {'color': {'rgbColor': {'blue': 0.5}}}}
                    }
                })
            
            if tags:
                tag_text = f"Tags: {', '.join(tags)}\n\n"
                requests.append({
                    'insertText': {
                        'location': {'index': index},
                        'text': tag_text
                    }
                })
                index += len(tag_text)
        
        # Add main content
        if content:
            # Split content into sections
            sections = content.split('\n\n')
            
            for section in sections:
                if not section.strip():
                    continue
                
                section_text = section.strip() + '\n\n'
                
                # Check if it's a heading
                if section.strip().startswith('#'):
                    # Remove markdown and add as heading
                    heading_text = section.strip().lstrip('#').strip() + '\n'
                    
                    requests.append({
                        'insertText': {
                            'location': {'index': index},
                            'text': heading_text
                        }
                    })
                    
                    # Style as heading
                    start_idx = index
                    end_idx = index + len(heading_text) - 1
                    
                    requests.append({
                        'updateParagraphStyle': {
                            'range': {'startIndex': start_idx, 'endIndex': end_idx},
                            'paragraphStyle': {'namedStyleType': 'HEADING_2'}
                        }
                    })
                    
                    index += len(heading_text)
                else:
                    # Regular paragraph
                    requests.append({
                        'insertText': {
                            'location': {'index': index},
                            'text': section_text
                        }
                    })
                    index += len(section_text)
        
        return requests
    
    def push_brief(self, title: str, content: str, tags: List[str] = None) -> Dict[str, Any]:
        """Push a brief/summary to Google Docs"""
        if not self.is_configured():
            return {"success": False, "error": "Google Docs not configured"}
        
        try:
            doc_title = f"{title} - Brief - {datetime.now().strftime('%Y%m%d')}"
            
            # Create document
            doc = self.docs_service.documents().create(body={'title': doc_title}).execute()
            doc_id = doc['documentId']
            
            # Prepare content with tags
            run_context = {"tags": tags} if tags else None
            requests = self._content_to_requests(content, run_context)
            
            if requests:
                self.docs_service.documents().batchUpdate(
                    documentId=doc_id,
                    body={'requests': requests}
                ).execute()
            
            # Move to folder if specified
            if self.folder_id:
                try:
                    self.drive_service.files().update(
                        fileId=doc_id,
                        addParents=self.folder_id,
                        fields='id, parents'
                    ).execute()
                except:
                    pass
            
            doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
            
            return {
                "success": True,
                "google_docs_url": doc_url,
                "doc_id": doc_id,
                "title": doc_title
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}


# Global instance
google_docs_pusher = GoogleDocsPusher()
