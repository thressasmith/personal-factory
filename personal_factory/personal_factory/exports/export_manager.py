"""
FREE-ONLY Export Manager
Enhanced export functionality with proper versioning using only free tools
"""
import os
import json
import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
import logging
import shutil
import tempfile

logger = logging.getLogger(__name__)

class FreeExportManager:
    """Enhanced export manager using only free tools and libraries"""
    
    def __init__(self, db_path: str = "exports.db"):
        self.db_path = db_path
        self.supported_formats = {
            "pdf": {"lib": "reportlab", "ext": ".pdf", "cost": "FREE"},
            "docx": {"lib": "python-docx", "ext": ".docx", "cost": "FREE"},
            "pptx": {"lib": "python-pptx", "ext": ".pptx", "cost": "FREE"},
            "xlsx": {"lib": "openpyxl", "ext": ".xlsx", "cost": "FREE"},
            "html": {"lib": "built-in", "ext": ".html", "cost": "FREE"},
            "json": {"lib": "built-in", "ext": ".json", "cost": "FREE"},
            "csv": {"lib": "built-in", "ext": ".csv", "cost": "FREE"},
            "md": {"lib": "built-in", "ext": ".md", "cost": "FREE"},
            "txt": {"lib": "built-in", "ext": ".txt", "cost": "FREE"},
            "mp3": {"lib": "pyttsx3", "ext": ".mp3", "cost": "FREE"},
            "wav": {"lib": "pyttsx3", "ext": ".wav", "cost": "FREE"},
            "png": {"lib": "matplotlib", "ext": ".png", "cost": "FREE"},
            "svg": {"lib": "matplotlib", "ext": ".svg", "cost": "FREE"}
        }
        self._init_db()
    
    def _init_db(self):
        """Initialize the enhanced export database"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS exports (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                format TEXT NOT NULL,
                version INTEGER NOT NULL,
                file_path TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                metadata_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                parent_id TEXT,
                tags_json TEXT,
                size_bytes INTEGER,
                dependencies_json TEXT,
                cost TEXT DEFAULT 'FREE'
            )
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS export_templates (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                format TEXT NOT NULL,
                template_data TEXT NOT NULL,
                description TEXT,
                created_at TEXT NOT NULL,
                cost TEXT DEFAULT 'FREE'
            )
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS export_history (
                id TEXT PRIMARY KEY,
                export_id TEXT NOT NULL,
                action TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                details_json TEXT,
                FOREIGN KEY (export_id) REFERENCES exports (id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def calculate_content_hash(self, content: Union[str, bytes, Path]) -> str:
        """Calculate SHA-256 hash of content"""
        sha256_hash = hashlib.sha256()
        
        if isinstance(content, Path):
            if content.exists():
                with open(content, "rb") as f:
                    for chunk in iter(lambda: f.read(4096), b""):
                        sha256_hash.update(chunk)
            else:
                return ""
        elif isinstance(content, str):
            sha256_hash.update(content.encode('utf-8'))
        elif isinstance(content, bytes):
            sha256_hash.update(content)
        
        return sha256_hash.hexdigest()
    
    def get_next_version(self, title: str, format_type: str) -> int:
        """Get the next version number for a title and format"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("""
            SELECT MAX(version) FROM exports 
            WHERE title = ? AND format = ?
        """, (title, format_type))
        result = cursor.fetchone()
        conn.close()
        
        return (result[0] or 0) + 1
    
    def create_export(
        self,
        title: str,
        content: Any,
        format_type: str,
        output_dir: str = "out",
        metadata: Dict[str, Any] = None,
        tags: List[str] = None,
        template_id: str = None
    ) -> Dict[str, Any]:
        """
        Create a new export using only FREE tools
        
        Args:
            title: Export title
            content: Content to export (varies by format)
            format_type: Export format (pdf, docx, pptx, etc.)
            output_dir: Output directory
            metadata: Additional metadata
            tags: Tags for organization
            template_id: Optional template to use
        """
        try:
            if format_type not in self.supported_formats:
                return {
                    "success": False,
                    "error": f"Unsupported format: {format_type}",
                    "supported_formats": list(self.supported_formats.keys())
                }
            
            # Create output directory
            os.makedirs(output_dir, exist_ok=True)
            
            # Get version
            version = self.get_next_version(title, format_type)
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()[:30]
            filename = f"{safe_title}_v{version}_{timestamp}.{format_type}"
            file_path = Path(output_dir) / filename
            
            # Create the export based on format
            result = self._create_format_specific_export(
                content, format_type, file_path, template_id
            )
            
            if not result["success"]:
                return result
            
            # Calculate content hash
            content_hash = self.calculate_content_hash(file_path)
            
            # Get file size
            file_size = file_path.stat().st_size if file_path.exists() else 0
            
            # Generate export ID
            export_id = f"{format_type}_{timestamp}_{content_hash[:8]}"
            
            # Store in database
            now = datetime.now().isoformat()
            metadata = metadata or {}
            tags = tags or []
            
            conn = sqlite3.connect(self.db_path)
            conn.execute("""
                INSERT INTO exports 
                (id, title, format, version, file_path, content_hash, metadata_json, 
                 created_at, updated_at, tags_json, size_bytes, cost)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                export_id, title, format_type, version, str(file_path),
                content_hash, json.dumps(metadata), now, now,
                json.dumps(tags), file_size, "FREE"
            ))
            conn.commit()
            conn.close()
            
            # Log the action
            self._log_action(export_id, "created", {
                "format": format_type,
                "version": version,
                "file_size": file_size
            })
            
            logger.info(f"FREE export created: {filename} (v{version})")
            
            return {
                "success": True,
                "export_id": export_id,
                "file_path": str(file_path),
                "version": version,
                "format": format_type,
                "size_bytes": file_size,
                "cost": "FREE",
                "message": f"Export created successfully using FREE tools"
            }
            
        except Exception as e:
            logger.error(f"Export creation failed: {e}")
            return {
                "success": False,
                "error": f"Export creation failed: {e}",
                "cost": "FREE"
            }
    
    def _create_format_specific_export(
        self, content: Any, format_type: str, file_path: Path, template_id: str = None
    ) -> Dict[str, Any]:
        """Create export based on specific format using FREE tools"""
        
        try:
            if format_type == "pdf":
                return self._create_pdf_export(content, file_path)
            elif format_type == "docx":
                return self._create_docx_export(content, file_path)
            elif format_type == "pptx":
                return self._create_pptx_export(content, file_path)
            elif format_type == "xlsx":
                return self._create_xlsx_export(content, file_path)
            elif format_type in ["html", "json", "csv", "md", "txt"]:
                return self._create_text_export(content, file_path, format_type)
            elif format_type in ["mp3", "wav"]:
                return self._create_audio_export(content, file_path, format_type)
            elif format_type in ["png", "svg"]:
                return self._create_image_export(content, file_path, format_type)
            else:
                return {"success": False, "error": f"Format {format_type} not implemented"}
                
        except ImportError as e:
            return {
                "success": False,
                "error": f"Required FREE library not installed: {e}",
                "suggestion": f"Install with: pip install {self.supported_formats[format_type]['lib']}"
            }
        except Exception as e:
            return {"success": False, "error": f"Export creation failed: {e}"}
    
    def _create_pdf_export(self, content: Any, file_path: Path) -> Dict[str, Any]:
        """Create PDF using FREE reportlab"""
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            
            doc = SimpleDocTemplate(str(file_path), pagesize=letter)
            styles = getSampleStyleSheet()
            story = []
            
            if isinstance(content, str):
                # Simple text content
                for paragraph in content.split('\n\n'):
                    if paragraph.strip():
                        story.append(Paragraph(paragraph, styles['Normal']))
                        story.append(Spacer(1, 12))
            elif isinstance(content, dict):
                # Structured content
                if 'title' in content:
                    story.append(Paragraph(content['title'], styles['Title']))
                    story.append(Spacer(1, 12))
                
                if 'sections' in content:
                    for section in content['sections']:
                        if 'heading' in section:
                            story.append(Paragraph(section['heading'], styles['Heading1']))
                        if 'content' in section:
                            story.append(Paragraph(section['content'], styles['Normal']))
                        story.append(Spacer(1, 12))
            
            doc.build(story)
            return {"success": True, "tool": "reportlab (FREE)"}
            
        except ImportError:
            # Fallback to simple text file
            with open(file_path.with_suffix('.txt'), 'w') as f:
                f.write(str(content))
            return {"success": True, "tool": "text fallback (FREE)"}
    
    def _create_docx_export(self, content: Any, file_path: Path) -> Dict[str, Any]:
        """Create DOCX using FREE python-docx"""
        try:
            from docx import Document
            
            doc = Document()
            
            if isinstance(content, str):
                for paragraph in content.split('\n\n'):
                    if paragraph.strip():
                        doc.add_paragraph(paragraph)
            elif isinstance(content, dict):
                if 'title' in content:
                    doc.add_heading(content['title'], 0)
                
                if 'sections' in content:
                    for section in content['sections']:
                        if 'heading' in section:
                            doc.add_heading(section['heading'], 1)
                        if 'content' in section:
                            doc.add_paragraph(section['content'])
            
            doc.save(str(file_path))
            return {"success": True, "tool": "python-docx (FREE)"}
            
        except ImportError:
            return {"success": False, "error": "python-docx not installed"}
    
    def _create_pptx_export(self, content: Any, file_path: Path) -> Dict[str, Any]:
        """Create PPTX using FREE python-pptx"""
        try:
            from pptx import Presentation
            from pptx.util import Inches
            
            prs = Presentation()
            
            if isinstance(content, dict) and 'sections' in content:
                # Title slide
                title_slide_layout = prs.slide_layouts[0]
                slide = prs.slides.add_slide(title_slide_layout)
                title = slide.shapes.title
                subtitle = slide.placeholders[1]
                
                title.text = content.get('title', 'Presentation')
                subtitle.text = content.get('subtitle', f"Generated on {datetime.now().strftime('%B %d, %Y')}")
                
                # Content slides
                for section in content['sections']:
                    bullet_slide_layout = prs.slide_layouts[1]
                    slide = prs.slides.add_slide(bullet_slide_layout)
                    
                    shapes = slide.shapes
                    title_shape = shapes.title
                    body_shape = shapes.placeholders[1]
                    
                    title_shape.text = section.get('heading', 'Section')
                    
                    tf = body_shape.text_frame
                    bullets = section.get('bullets', [section.get('content', '').split('\n')])
                    
                    for bullet in bullets:
                        if bullet.strip():
                            p = tf.add_paragraph()
                            p.text = bullet.strip()
                            p.level = 0
            
            prs.save(str(file_path))
            return {"success": True, "tool": "python-pptx (FREE)"}
            
        except ImportError:
            return {"success": False, "error": "python-pptx not installed"}
    
    def _create_xlsx_export(self, content: Any, file_path: Path) -> Dict[str, Any]:
        """Create XLSX using FREE openpyxl"""
        try:
            from openpyxl import Workbook
            
            wb = Workbook()
            ws = wb.active
            
            if isinstance(content, list):
                # List of rows
                for row_idx, row in enumerate(content, 1):
                    if isinstance(row, list):
                        for col_idx, cell_value in enumerate(row, 1):
                            ws.cell(row=row_idx, column=col_idx, value=cell_value)
                    else:
                        ws.cell(row=row_idx, column=1, value=str(row))
            elif isinstance(content, dict):
                # Dictionary data
                row_idx = 1
                for key, value in content.items():
                    ws.cell(row=row_idx, column=1, value=str(key))
                    ws.cell(row=row_idx, column=2, value=str(value))
                    row_idx += 1
            
            wb.save(str(file_path))
            return {"success": True, "tool": "openpyxl (FREE)"}
            
        except ImportError:
            return {"success": False, "error": "openpyxl not installed"}
    
    def _create_text_export(self, content: Any, file_path: Path, format_type: str) -> Dict[str, Any]:
        """Create text-based exports (HTML, JSON, CSV, MD, TXT)"""
        try:
            if format_type == "json":
                with open(file_path, 'w') as f:
                    json.dump(content, f, indent=2, ensure_ascii=False)
            elif format_type == "csv":
                import csv
                with open(file_path, 'w', newline='') as f:
                    writer = csv.writer(f)
                    if isinstance(content, list):
                        for row in content:
                            writer.writerow(row if isinstance(row, list) else [row])
                    else:
                        writer.writerow([str(content)])
            elif format_type == "html":
                html_content = f"""<!DOCTYPE html>
<html><head><title>Export</title></head>
<body><pre>{str(content)}</pre></body></html>"""
                with open(file_path, 'w') as f:
                    f.write(html_content)
            else:
                # MD or TXT
                with open(file_path, 'w') as f:
                    f.write(str(content))
            
            return {"success": True, "tool": "Python built-in (FREE)"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _create_audio_export(self, content: str, file_path: Path, format_type: str) -> Dict[str, Any]:
        """Create audio export using FREE pyttsx3"""
        try:
            import pyttsx3
            
            engine = pyttsx3.init()
            
            # Configure voice settings
            engine.setProperty('rate', 150)  # Speed
            engine.setProperty('volume', 0.8)  # Volume
            
            # Save to file
            engine.save_to_file(str(content), str(file_path))
            engine.runAndWait()
            
            return {"success": True, "tool": "pyttsx3 (FREE)"}
            
        except ImportError:
            return {"success": False, "error": "pyttsx3 not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _create_image_export(self, content: Any, file_path: Path, format_type: str) -> Dict[str, Any]:
        """Create image export using FREE matplotlib"""
        try:
            import matplotlib.pyplot as plt
            import matplotlib.patches as patches
            
            fig, ax = plt.subplots(figsize=(10, 8))
            
            if isinstance(content, str):
                # Text content as image
                ax.text(0.5, 0.5, content, ha='center', va='center', 
                       fontsize=12, wrap=True, transform=ax.transAxes)
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)
                ax.axis('off')
            elif isinstance(content, dict) and 'chart_data' in content:
                # Simple chart
                data = content['chart_data']
                if isinstance(data, dict):
                    ax.bar(data.keys(), data.values())
                    ax.set_title(content.get('title', 'Chart'))
            else:
                # Default placeholder
                ax.text(0.5, 0.5, f"Generated Export\n{datetime.now()}", 
                       ha='center', va='center', transform=ax.transAxes)
                ax.axis('off')
            
            plt.tight_layout()
            plt.savefig(file_path, format=format_type, dpi=150, bbox_inches='tight')
            plt.close()
            
            return {"success": True, "tool": "matplotlib (FREE)"}
            
        except ImportError:
            return {"success": False, "error": "matplotlib not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _log_action(self, export_id: str, action: str, details: Dict[str, Any]):
        """Log an action in the export history"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO export_history (id, export_id, action, timestamp, details_json)
            VALUES (?, ?, ?, ?, ?)
        """, (
            f"{export_id}_{action}_{datetime.now().timestamp()}",
            export_id, action, datetime.now().isoformat(), json.dumps(details)
        ))
        conn.commit()
        conn.close()
    
    def list_exports(self, format_filter: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List exports with optional filtering"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        query = "SELECT * FROM exports"
        params = []
        
        if format_filter:
            query += " WHERE format = ?"
            params.append(format_filter)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor = conn.execute(query, params)
        exports = []
        
        for row in cursor.fetchall():
            export = dict(row)
            export['metadata'] = json.loads(export['metadata_json'] or '{}')
            export['tags'] = json.loads(export['tags_json'] or '[]')
            del export['metadata_json']
            del export['tags_json']
            exports.append(export)
        
        conn.close()
        return exports
    
    def get_export_versions(self, title: str, format_type: str) -> List[Dict[str, Any]]:
        """Get all versions of an export"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        cursor = conn.execute("""
            SELECT * FROM exports 
            WHERE title = ? AND format = ?
            ORDER BY version DESC
        """, (title, format_type))
        
        versions = []
        for row in cursor.fetchall():
            export = dict(row)
            export['metadata'] = json.loads(export['metadata_json'] or '{}')
            export['tags'] = json.loads(export['tags_json'] or '[]')
            del export['metadata_json']
            del export['tags_json']
            versions.append(export)
        
        conn.close()
        return versions
    
    def get_supported_formats(self) -> Dict[str, Any]:
        """Get information about supported export formats"""
        return {
            "formats": self.supported_formats,
            "total_formats": len(self.supported_formats),
            "cost": "All formats are FREE",
            "note": "Using only open-source libraries and tools"
        }

# Global instance
free_export_manager = FreeExportManager()

# Convenience functions
def create_free_export(title: str, content: Any, format_type: str, **kwargs) -> Dict[str, Any]:
    """Create an export using only FREE tools"""
    return free_export_manager.create_export(title, content, format_type, **kwargs)

def list_free_exports(**kwargs) -> List[Dict[str, Any]]:
    """List exports created with FREE tools"""
    return free_export_manager.list_exports(**kwargs)
