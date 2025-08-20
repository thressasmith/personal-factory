# integrations/obsidian.py - Obsidian vault integration
import os
import shutil
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
import re

from config.settings import OBSIDIAN_VAULT_PATH


class ObsidianPusher:
    def __init__(self):
        self.vault_path = Path(OBSIDIAN_VAULT_PATH) if OBSIDIAN_VAULT_PATH else None
        self.factory_folder = None
        
        if self.vault_path and self.vault_path.exists():
            # Create Personal Factory folder in vault
            self.factory_folder = self.vault_path / "Personal Factory"
            self.factory_folder.mkdir(exist_ok=True)
            
            # Create subfolders
            (self.factory_folder / "Briefs").mkdir(exist_ok=True)
            (self.factory_folder / "Artifacts").mkdir(exist_ok=True)
            (self.factory_folder / "Attachments").mkdir(exist_ok=True)
    
    def is_configured(self) -> bool:
        """Check if Obsidian is properly configured"""
        return bool(self.vault_path and self.vault_path.exists() and self.factory_folder)
    
    def push_artifact(self, artifact: Dict[str, Any], run_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Push an artifact to Obsidian vault"""
        if not self.is_configured():
            return {"success": False, "error": "Obsidian vault not configured"}
        
        try:
            title = artifact.get("title", "Untitled Artifact")
            artifact_type = artifact.get("type", "unknown")
            path = artifact.get("path", "")
            
            # Clean title for filename
            clean_title = re.sub(r'[^\w\s-]', '', title).strip()
            clean_title = re.sub(r'[-\s]+', '-', clean_title)
            
            # Determine target folder and extension
            if artifact_type in ["txt", "md"]:
                target_folder = self.factory_folder / "Artifacts"
                target_ext = ".md"
                content = self._extract_and_format_content(path, artifact_type, run_context)
                is_markdown = True
            else:
                target_folder = self.factory_folder / "Attachments"
                target_ext = f".{artifact_type}"
                content = None
                is_markdown = False
            
            # Create unique filename
            timestamp = datetime.now().strftime("%Y%m%d-%H%M")
            target_filename = f"{clean_title}-{timestamp}{target_ext}"
            target_path = target_folder / target_filename
            
            # Ensure unique filename
            counter = 1
            while target_path.exists():
                base_name = f"{clean_title}-{timestamp}-{counter}"
                target_path = target_folder / f"{base_name}{target_ext}"
                counter += 1
            
            if is_markdown and content:
                # Write markdown content
                with open(target_path, 'w', encoding='utf-8') as f:
                    f.write(content)
            elif path and os.path.exists(path):
                # Copy file to vault
                shutil.copy2(path, target_path)
            else:
                return {"success": False, "error": "No content to copy"}
            
            # Create or update index note
            self._update_index_note(target_filename, title, artifact_type, run_context)
            
            return {
                "success": True,
                "obsidian_path": str(target_path.relative_to(self.vault_path)),
                "vault_path": str(target_path),
                "title": title,
                "filename": target_filename
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _extract_and_format_content(self, path: str, artifact_type: str, run_context: Dict[str, Any] = None) -> str:
        """Extract and format content for Obsidian"""
        content_parts = []
        
        # Add frontmatter
        frontmatter = ["---"]
        frontmatter.append(f"created: {datetime.now().isoformat()}")
        frontmatter.append("source: Personal Factory")
        frontmatter.append(f"type: {artifact_type}")
        
        if run_context:
            if run_context.get("query"):
                frontmatter.append(f"query: \"{run_context['query']}\"")
            if run_context.get("tags"):
                tag_list = ', '.join(run_context['tags'])
                frontmatter.append(f"tags: [{tag_list}]")
        
        frontmatter.append("---")
        frontmatter.append("")
        
        content_parts.extend(frontmatter)
        
        # Add main content
        if path and os.path.exists(path):
            try:
                if artifact_type in ["txt", "md"]:
                    with open(path, 'r', encoding='utf-8') as f:
                        file_content = f.read()
                    
                    if artifact_type == "md":
                        content_parts.append(file_content)
                    else:
                        # Wrap plain text in code block
                        content_parts.append("```")
                        content_parts.append(file_content)
                        content_parts.append("```")
                
                elif artifact_type == "pdf":
                    # For PDF, try to extract text and add as embedded file
                    content_parts.append(f"## PDF Content")
                    content_parts.append("")
                    content_parts.append(f"![[{os.path.basename(path)}]]")
                    content_parts.append("")
                    
                    try:
                        import PyPDF2
                        with open(path, 'rb') as f:
                            reader = PyPDF2.PdfReader(f)
                            text = ""
                            for page in reader.pages[:3]:  # First 3 pages
                                text += page.extract_text() + "\n"
                        
                        if text.strip():
                            content_parts.append("### Extracted Text Preview")
                            content_parts.append("```")
                            content_parts.append(text[:2000])  # Limit to 2k chars
                            content_parts.append("```")
                    except:
                        content_parts.append("*Text extraction failed*")
                
                else:
                    # For other types, add as embedded file
                    filename = os.path.basename(path)
                    content_parts.append(f"## {artifact_type.upper()} File")
                    content_parts.append("")
                    content_parts.append(f"![[{filename}]]")
                    
            except Exception as e:
                content_parts.append(f"*Error reading file: {e}*")
        
        return "\n".join(content_parts)
    
    def _update_index_note(self, filename: str, title: str, artifact_type: str, run_context: Dict[str, Any] = None):
        """Update or create index note for tracking artifacts"""
        try:
            index_path = self.factory_folder / "Factory Index.md"
            
            # Read existing content
            if index_path.exists():
                with open(index_path, 'r', encoding='utf-8') as f:
                    existing_content = f.read()
            else:
                existing_content = """# Personal Factory Index

This note tracks all artifacts generated by Personal Factory.

## Recent Artifacts

"""
            
            # Add new entry
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            new_entry = f"- {timestamp} - [[{filename}|{title}]] ({artifact_type.upper()})"
            
            if run_context and run_context.get("query"):
                new_entry += f" - *{run_context['query'][:50]}{'...' if len(run_context['query']) > 50 else ''}*"
            
            new_entry += "\n"
            
            # Insert at the beginning of the Recent Artifacts section
            if "## Recent Artifacts" in existing_content:
                parts = existing_content.split("## Recent Artifacts")
                if len(parts) >= 2:
                    header = parts[0] + "## Recent Artifacts\n\n"
                    rest = parts[1]
                    updated_content = header + new_entry + rest
                else:
                    updated_content = existing_content + "\n" + new_entry
            else:
                updated_content = existing_content + "\n" + new_entry
            
            # Write updated content
            with open(index_path, 'w', encoding='utf-8') as f:
                f.write(updated_content)
                
        except Exception as e:
            print(f"Failed to update index note: {e}")
    
    def push_brief(self, title: str, content: str, tags: List[str] = None) -> Dict[str, Any]:
        """Push a brief/summary to Obsidian vault"""
        if not self.is_configured():
            return {"success": False, "error": "Obsidian vault not configured"}
        
        try:
            # Clean title
            clean_title = re.sub(r'[^\w\s-]', '', title).strip()
            clean_title = re.sub(r'[-\s]+', '-', clean_title)
            
            # Create filename
            timestamp = datetime.now().strftime("%Y%m%d-%H%M")
            filename = f"{clean_title}-Brief-{timestamp}.md"
            target_path = self.factory_folder / "Briefs" / filename
            
            # Ensure unique filename
            counter = 1
            while target_path.exists():
                filename = f"{clean_title}-Brief-{timestamp}-{counter}.md"
                target_path = self.factory_folder / "Briefs" / filename
                counter += 1
            
            # Create content with frontmatter
            content_parts = []
            
            # Frontmatter
            content_parts.extend([
                "---",
                f"created: {datetime.now().isoformat()}",
                "source: Personal Factory",
                "type: brief",
                f"title: \"{title}\""
            ])
            
            if tags:
                tag_list = ', '.join(tags)
                content_parts.append(f"tags: [{tag_list}]")
            
            content_parts.extend(["---", "", f"# {title}", ""])
            
            # Add content
            content_parts.append(content)
            
            # Write file
            with open(target_path, 'w', encoding='utf-8') as f:
                f.write("\n".join(content_parts))
            
            # Update index
            run_context = {"tags": tags} if tags else None
            self._update_index_note(filename, title, "brief", run_context)
            
            return {
                "success": True,
                "obsidian_path": str(target_path.relative_to(self.vault_path)),
                "vault_path": str(target_path),
                "title": title,
                "filename": filename
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}


# Global instance
obsidian_pusher = ObsidianPusher()
