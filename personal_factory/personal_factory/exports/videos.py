# exports/videos.py - Video generation combining slides and audio
import os
import subprocess
from pathlib import Path
import datetime as dt
from typing import List, Optional
import json

def make_video(slides_path: str, audio_path: str, output_dir: str = None) -> Optional[str]:
    """
    Combine slides and audio into a narrated video presentation
    """
    try:
        import ffmpeg
    except ImportError:
        print("ffmpeg-python not available, using subprocess fallback")
        return make_video_subprocess(slides_path, audio_path, output_dir)
    
    try:
        # Create output directory
        if output_dir is None:
            output_dir = Path("out") / dt.date.today().isoformat()
        else:
            output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Convert slides to images
        slide_images = convert_slides_to_images(slides_path)
        
        if not slide_images:
            print(f"No slide images generated from {slides_path}")
            return None
        
        # Get audio duration
        audio_duration = get_audio_duration(audio_path)
        if audio_duration <= 0:
            print(f"Invalid audio duration: {audio_duration}")
            return None
        
        # Calculate duration per slide
        slide_duration = max(2.0, audio_duration / len(slide_images))  # At least 2 seconds per slide
        
        # Generate output filename
        timestamp = dt.datetime.now().strftime("%H%M%S")
        output_filename = f"presentation_video_{timestamp}.mp4"
        output_path = output_dir / output_filename
        
        # Create video using ffmpeg
        return create_video_from_images_and_audio(slide_images, audio_path, str(output_path), slide_duration)
        
    except Exception as e:
        print(f"Video creation failed: {e}")
        return None

def make_video_subprocess(slides_path: str, audio_path: str, output_dir: str = None) -> Optional[str]:
    """
    Fallback video creation using subprocess calls to ffmpeg
    """
    try:
        # Create output directory
        if output_dir is None:
            output_dir = Path("out") / dt.date.today().isoformat()
        else:
            output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Convert slides to images
        slide_images = convert_slides_to_images(slides_path)
        
        if not slide_images:
            print(f"No slide images generated from {slides_path}")
            return None
        
        # Get audio duration
        audio_duration = get_audio_duration(audio_path)
        if audio_duration <= 0:
            print(f"Invalid audio duration: {audio_duration}")
            return None
        
        # Calculate duration per slide
        slide_duration = max(2.0, audio_duration / len(slide_images))
        
        # Generate output filename
        timestamp = dt.datetime.now().strftime("%H%M%S")
        output_filename = f"presentation_video_{timestamp}.mp4"
        output_path = output_dir / output_filename
        
        # Create video using subprocess
        return create_video_subprocess(slide_images, audio_path, str(output_path), slide_duration)
        
    except Exception as e:
        print(f"Video creation failed: {e}")
        return None

def convert_slides_to_images(slides_path: str) -> List[str]:
    """Convert PowerPoint slides to individual images"""
    
    if not os.path.exists(slides_path):
        print(f"Slides file not found: {slides_path}")
        return create_generic_slide_placeholders()
    
    try:
        # Try to convert PPTX to images using python-pptx and PIL
        from pptx import Presentation
        from PIL import Image, ImageDraw, ImageFont
        
        # Create output directory for slide images
        slides_dir = Path(slides_path).parent / "slide_images"
        slides_dir.mkdir(exist_ok=True)
        
        try:
            # Load presentation
            prs = Presentation(slides_path)
            slide_images = []
            
            # Convert each slide to image
            for i, slide in enumerate(prs.slides):
                # Create a basic image representation of the slide
                img_path = slides_dir / f"slide_{i+1:02d}.png"
                create_slide_image_from_content(slide, str(img_path), i+1, len(prs.slides))
                slide_images.append(str(img_path))
            
            return slide_images
            
        except Exception as e:
            print(f"PowerPoint conversion failed: {e}")
            return create_generic_slide_placeholders()
            
    except ImportError:
        print("python-pptx not available, creating placeholder slides")
        return create_generic_slide_placeholders()

def create_slide_image_from_content(slide, output_path: str, slide_num: int, total_slides: int):
    """Create a basic image representation of a slide"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        
        # Create image
        width, height = 1920, 1080  # Full HD
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to get default font
        try:
            title_font = ImageFont.truetype("Arial.ttf", 72)
            content_font = ImageFont.truetype("Arial.ttf", 48)
            small_font = ImageFont.truetype("Arial.ttf", 36)
        except:
            title_font = ImageFont.load_default()
            content_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Extract text from slide
        slide_title = "Slide Title"
        slide_content = []
        
        # Get text from slide shapes
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                text = shape.text.strip()
                if len(text) > 50:  # Likely content
                    slide_content.append(text[:100] + "..." if len(text) > 100 else text)
                elif not slide_title or slide_title == "Slide Title":  # Likely title
                    slide_title = text[:50] + "..." if len(text) > 50 else text
        
        # Draw background gradient
        for y in range(height):
            color_intensity = int(240 + (y / height) * 15)
            color = (color_intensity, color_intensity, 255)
            draw.line([(0, y), (width, y)], fill=color)
        
        # Draw slide number
        slide_num_text = f"{slide_num} / {total_slides}"
        draw.text((width - 200, 50), slide_num_text, fill='#333333', font=small_font)
        
        # Draw title
        title_bbox = draw.textbbox((0, 0), slide_title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (width - title_width) // 2
        draw.text((title_x, 150), slide_title, fill='#1e293b', font=title_font)
        
        # Draw content
        y_offset = 300
        for i, content in enumerate(slide_content[:5]):  # Max 5 content items
            content_bbox = draw.textbbox((0, 0), content, font=content_font)
            content_width = content_bbox[2] - content_bbox[0]
            
            # Center if short, left-align if long
            if content_width < width * 0.8:
                content_x = (width - content_width) // 2
            else:
                content_x = width * 0.1
                # Wrap long text
                words = content.split()
                lines = []
                current_line = []
                for word in words:
                    test_line = ' '.join(current_line + [word])
                    test_bbox = draw.textbbox((0, 0), test_line, font=content_font)
                    if test_bbox[2] - test_bbox[0] > width * 0.8:
                        if current_line:
                            lines.append(' '.join(current_line))
                            current_line = [word]
                        else:
                            lines.append(word)
                    else:
                        current_line.append(word)
                if current_line:
                    lines.append(' '.join(current_line))
                
                # Draw multiple lines
                for line in lines[:3]:  # Max 3 lines per content item
                    draw.text((content_x, y_offset), line, fill='#374151', font=content_font)
                    y_offset += 60
                y_offset += 40
                continue
            
            draw.text((content_x, y_offset), content, fill='#374151', font=content_font)
            y_offset += 120
        
        # Add Personal Factory branding
        brand_text = "Generated by Personal Factory"
        draw.text((50, height - 80), brand_text, fill='#6b7280', font=small_font)
        
        # Save image
        img.save(output_path, 'PNG', quality=95)
        
    except Exception as e:
        print(f"Slide image creation failed: {e}")
        create_placeholder_slide_image(output_path, slide_num, total_slides)

def create_placeholder_slide_image(output_path: str, slide_num: int, total_slides: int):
    """Create a placeholder slide image when conversion fails"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        
        width, height = 1920, 1080
        img = Image.new('RGB', (width, height), color='#f8fafc')
        draw = ImageDraw.Draw(img)
        
        # Try to get font
        try:
            font = ImageFont.truetype("Arial.ttf", 72)
            small_font = ImageFont.truetype("Arial.ttf", 48)
        except:
            font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Draw placeholder content
        title = f"Slide {slide_num}"
        title_bbox = draw.textbbox((0, 0), title, font=font)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (width - title_width) // 2
        
        draw.text((title_x, height // 2 - 100), title, fill='#1e293b', font=font)
        
        subtitle = f"({slide_num} of {total_slides})"
        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=small_font)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        subtitle_x = (width - subtitle_width) // 2
        
        draw.text((subtitle_x, height // 2 + 50), subtitle, fill='#6b7280', font=small_font)
        
        img.save(output_path, 'PNG')
        
    except Exception as e:
        print(f"Failed to create placeholder slide: {e}")
        # Create an empty file so the process doesn't fail
        Path(output_path).touch()

def create_generic_slide_placeholders() -> List[str]:
    """Create generic placeholder slides when no slides are available"""
    
    slides_dir = Path("out") / dt.date.today().isoformat() / "slide_images"
    slides_dir.mkdir(parents=True, exist_ok=True)
    
    slide_images = []
    for i in range(5):  # Create 5 placeholder slides
        img_path = slides_dir / f"slide_{i+1:02d}.png"
        create_placeholder_slide_image(str(img_path), i+1, 5)
        slide_images.append(str(img_path))
    
    return slide_images

def get_audio_duration(audio_path: str) -> float:
    """Get audio file duration in seconds"""
    try:
        result = subprocess.run([
            'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
            '-of', 'csv=p=0', audio_path
        ], capture_output=True, text=True, check=True)
        
        return float(result.stdout.strip())
        
    except (subprocess.CalledProcessError, ValueError, FileNotFoundError):
        print(f"Could not get duration for {audio_path}")
        return 60.0  # Default to 60 seconds

def create_video_from_images_and_audio(image_paths: List[str], audio_path: str, output_path: str, slide_duration: float) -> Optional[str]:
    """Create video using ffmpeg-python"""
    try:
        import ffmpeg
        
        # Create input for images
        input_images = ffmpeg.input(f"{Path(image_paths[0]).parent}/slide_%02d.png", 
                                   framerate=1/slide_duration)
        
        # Create input for audio
        input_audio = ffmpeg.input(audio_path)
        
        # Combine video and audio
        output = ffmpeg.output(
            input_images, input_audio,
            output_path,
            vcodec='libx264',
            acodec='aac',
            pix_fmt='yuv420p',
            shortest=None  # End when shortest input ends
        )
        
        # Run ffmpeg
        ffmpeg.run(output, overwrite_output=True, quiet=True)
        
        if os.path.exists(output_path):
            return output_path
        else:
            return None
            
    except Exception as e:
        print(f"FFmpeg video creation failed: {e}")
        return create_video_subprocess(image_paths, audio_path, output_path, slide_duration)

def create_video_subprocess(image_paths: List[str], audio_path: str, output_path: str, slide_duration: float) -> Optional[str]:
    """Create video using subprocess calls to ffmpeg"""
    try:
        # Create video from images
        images_pattern = f"{Path(image_paths[0]).parent}/slide_%02d.png"
        
        cmd = [
            'ffmpeg', '-y',  # Overwrite output
            '-framerate', str(1/slide_duration),  # Frame rate (duration per slide)
            '-i', images_pattern,  # Input images pattern
            '-i', audio_path,  # Input audio
            '-c:v', 'libx264',  # Video codec
            '-c:a', 'aac',  # Audio codec
            '-pix_fmt', 'yuv420p',  # Pixel format for compatibility
            '-shortest',  # End when shortest input ends
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0 and os.path.exists(output_path):
            return output_path
        else:
            print(f"FFmpeg command failed: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"Subprocess video creation failed: {e}")
        return None