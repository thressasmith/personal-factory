from pathlib import Path
from typing import Optional
import os
from datetime import datetime

def create_preview(path: Path, artifact_type: str) -> Optional[Path]:
    """
    Create a preview for an artifact file
    
    Args:
        path: Path to the source file
        artifact_type: Type of artifact (presentation, document, etc.)
    
    Returns:
        Path to preview file or None if preview creation failed
    """
    if not path.exists():
        return None
    
    # Create previews directory
    preview_dir = Path("out/previews")
    preview_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate preview filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    preview_name = f"preview_{path.stem}_{timestamp}"
    
    try:
        if artifact_type in ['presentation', 'pptx'] and path.suffix.lower() == '.pptx':
            return create_pptx_preview(path, preview_dir / f"{preview_name}.png")
        elif artifact_type in ['document', 'pdf'] and path.suffix.lower() == '.pdf':
            return create_pdf_preview(path, preview_dir / f"{preview_name}.png")
        elif artifact_type in ['spreadsheet', 'xlsx'] and path.suffix.lower() == '.xlsx':
            return create_xlsx_preview(path, preview_dir / f"{preview_name}.txt")
        elif artifact_type in ['audio', 'mp3'] and path.suffix.lower() in ['.mp3', '.wav']:
            return create_audio_preview(path, preview_dir / f"{preview_name}.png")
        elif artifact_type in ['chart', 'image'] and path.suffix.lower() in ['.png', '.jpg', '.jpeg']:
            return create_image_preview(path, preview_dir / f"{preview_name}.png")
        elif artifact_type in ['document', 'text'] and path.suffix.lower() == '.md':
            return create_markdown_preview(path, preview_dir / f"{preview_name}.html")
        else:
            return create_generic_preview(path, preview_dir / f"{preview_name}.txt")
    
    except Exception as e:
        print(f"Error creating preview for {path}: {e}")
        return create_fallback_preview(path, preview_dir / f"{preview_name}.txt")

def create_pptx_preview(path: Path, preview_path: Path) -> Path:
    """Create preview for PowerPoint files"""
    try:
        # Try to use pdf2image if available
        import pdf2image
        from pptx import Presentation
        
        # For now, create a simple text preview
        # In a full implementation, you could convert first slide to image
        prs = Presentation(str(path))
        
        preview_text = f"PowerPoint Presentation\n"
        preview_text += f"Slides: {len(prs.slides)}\n"
        preview_text += f"File: {path.name}\n\n"
        
        if prs.slides:
            first_slide = prs.slides[0]
            if hasattr(first_slide, 'shapes'):
                for shape in first_slide.shapes:
                    if hasattr(shape, 'text') and shape.text.strip():
                        preview_text += f"• {shape.text.strip()}\n"
        
        # Save as text preview
        preview_path = preview_path.with_suffix('.txt')
        with open(preview_path, 'w') as f:
            f.write(preview_text)
        
        return preview_path
    
    except ImportError:
        return create_fallback_preview(path, preview_path.with_suffix('.txt'))

def create_pdf_preview(path: Path, preview_path: Path) -> Path:
    """Create preview for PDF files"""
    try:
        # Try pdf2image if available
        import pdf2image
        
        # Convert first page to image
        images = pdf2image.convert_from_path(str(path), first_page=1, last_page=1)
        if images:
            images[0].save(preview_path, 'PNG')
            return preview_path
    
    except ImportError:
        pass
    
    # Fallback to text preview
    try:
        from pypdf import PdfReader
        
        reader = PdfReader(str(path))
        preview_text = f"PDF Document\n"
        preview_text += f"Pages: {len(reader.pages)}\n"
        preview_text += f"File: {path.name}\n\n"
        
        if reader.pages:
            first_page_text = reader.pages[0].extract_text()
            preview_text += "First page content:\n"
            preview_text += first_page_text[:500] + ("..." if len(first_page_text) > 500 else "")
        
        preview_path = preview_path.with_suffix('.txt')
        with open(preview_path, 'w') as f:
            f.write(preview_text)
        
        return preview_path
    
    except ImportError:
        return create_fallback_preview(path, preview_path.with_suffix('.txt'))

def create_xlsx_preview(path: Path, preview_path: Path) -> Path:
    """Create preview for Excel files"""
    try:
        import pandas as pd
        
        # Read first sheet
        df = pd.read_excel(path, nrows=10)  # First 10 rows
        
        preview_text = f"Excel Spreadsheet\n"
        preview_text += f"File: {path.name}\n"
        preview_text += f"Columns: {len(df.columns)}\n"
        preview_text += f"Sample data (first 10 rows):\n\n"
        preview_text += df.to_string()
        
        with open(preview_path, 'w') as f:
            f.write(preview_text)
        
        return preview_path
    
    except ImportError:
        return create_fallback_preview(path, preview_path)

def create_audio_preview(path: Path, preview_path: Path) -> Path:
    """Create waveform preview for audio files using pydub + matplotlib"""
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        from pydub import AudioSegment
        
        # Load audio file
        audio = AudioSegment.from_file(str(path))
        
        # Get first 5 seconds for preview
        preview_audio = audio[:5000]  # 5 seconds in milliseconds
        
        # Convert to numpy array
        samples = np.array(preview_audio.get_array_of_samples())
        
        # Handle stereo audio
        if audio.channels == 2:
            samples = samples.reshape((-1, 2))
            samples = samples.mean(axis=1)  # Convert to mono
        
        # Downsample for visualization
        sample_rate = audio.frame_rate
        time_axis = np.linspace(0, len(samples) / sample_rate, len(samples))
        
        # Create waveform plot
        plt.figure(figsize=(12, 4))
        plt.plot(time_axis, samples, color='blue', linewidth=0.5)
        plt.title(f"Audio Waveform: {path.name}")
        plt.xlabel("Time (seconds)")
        plt.ylabel("Amplitude")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        # Save the plot
        plt.savefig(preview_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return preview_path
    
    except ImportError:
        # Fallback: create a simple placeholder waveform
        try:
            import matplotlib.pyplot as plt
            import numpy as np
            
            # Create synthetic waveform
            x = np.linspace(0, 5, 1000)
            y = np.sin(2 * np.pi * x) * np.exp(-x/3)
            
            plt.figure(figsize=(12, 4))
            plt.plot(x, y, color='blue')
            plt.title(f"Audio Preview: {path.name} (Placeholder)")
            plt.xlabel("Time (seconds)")
            plt.ylabel("Amplitude")
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(preview_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            return preview_path
        
        except ImportError:
            # Final fallback to text preview
            file_size = path.stat().st_size
            preview_text = f"Audio File\n"
            preview_text += f"File: {path.name}\n"
            preview_text += f"Size: {file_size:,} bytes\n"
            preview_text += f"Format: {path.suffix.upper()}\n"
            
            preview_path = preview_path.with_suffix('.txt')
            with open(preview_path, 'w') as f:
                f.write(preview_text)
            
            return preview_path
    
    except Exception as e:
        print(f"Error creating audio preview: {e}")
        # Fallback to text preview
        file_size = path.stat().st_size
        preview_text = f"Audio File\n"
        preview_text += f"File: {path.name}\n"
        preview_text += f"Size: {file_size:,} bytes\n"
        preview_text += f"Format: {path.suffix.upper()}\n"
        preview_text += f"Error: {str(e)}\n"
        
        preview_path = preview_path.with_suffix('.txt')
        with open(preview_path, 'w') as f:
            f.write(preview_text)
        
        return preview_path

def create_image_preview(path: Path, preview_path: Path) -> Path:
    """Create preview for image files (copy or resize)"""
    try:
        from PIL import Image
        
        # Open and resize image if needed
        with Image.open(path) as img:
            # Create thumbnail
            img.thumbnail((400, 300), Image.Resampling.LANCZOS)
            img.save(preview_path, 'PNG')
        
        return preview_path
    
    except ImportError:
        # Just copy the file
        import shutil
        shutil.copy2(path, preview_path)
        return preview_path

def create_markdown_preview(path: Path, preview_path: Path) -> Path:
    """Create HTML preview for Markdown files"""
    try:
        # Read markdown content
        with open(path, 'r', encoding='utf-8') as f:
            md_content = f.read()
        
        # Simple markdown to HTML conversion (basic)
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>{path.name}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1, h2, h3 {{ color: #333; }}
        pre {{ background: #f5f5f5; padding: 10px; }}
    </style>
</head>
<body>
<h1>Preview: {path.name}</h1>
<pre>{md_content[:2000]}{"..." if len(md_content) > 2000 else ""}</pre>
</body>
</html>
"""
        
        with open(preview_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return preview_path
    
    except Exception:
        return create_fallback_preview(path, preview_path.with_suffix('.txt'))

def create_generic_preview(path: Path, preview_path: Path) -> Path:
    """Create generic preview for unknown file types"""
    file_size = path.stat().st_size
    modified_time = datetime.fromtimestamp(path.stat().st_mtime)
    
    preview_text = f"File Preview\n"
    preview_text += f"Name: {path.name}\n"
    preview_text += f"Type: {path.suffix.upper() or 'Unknown'}\n"
    preview_text += f"Size: {file_size:,} bytes\n"
    preview_text += f"Modified: {modified_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
    
    # Try to read first few lines if it's a text file
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read(500)
            preview_text += f"\nFirst 500 characters:\n{content}"
    except (UnicodeDecodeError, PermissionError):
        preview_text += "\n(Binary file - cannot preview content)"
    
    with open(preview_path, 'w') as f:
        f.write(preview_text)
    
    return preview_path

def create_fallback_preview(path: Path, preview_path: Path) -> Path:
    """Create fallback preview when other methods fail"""
    preview_text = f"Preview not available\n"
    preview_text += f"File: {path.name}\n"
    preview_text += f"Type: {path.suffix or 'Unknown'}\n"
    preview_text += f"Size: {path.stat().st_size:,} bytes\n"
    
    with open(preview_path, 'w') as f:
        f.write(preview_text)
    
    return preview_path
