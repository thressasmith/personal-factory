"""
FREE Image Generation using Stable Diffusion
Uses diffusers library with local models - completely free
"""
import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
import time
from datetime import datetime

try:
    from diffusers import StableDiffusionPipeline
    import torch
    DIFFUSERS_AVAILABLE = True
except ImportError:
    DIFFUSERS_AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

logger = logging.getLogger(__name__)

class FreeImageGenerator:
    """FREE Image Generation using Stable Diffusion"""
    
    def __init__(self):
        self.pipeline = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model_loaded = False
        
    def _load_pipeline(self):
        """Load Stable Diffusion pipeline (free)"""
        if self.model_loaded:
            return True
            
        if not DIFFUSERS_AVAILABLE:
            logger.warning("Diffusers not available. Install: pip install diffusers torch")
            return False
            
        try:
            # Free Stable Diffusion model
            model_id = "runwayml/stable-diffusion-v1-5"
            
            self.pipeline = StableDiffusionPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                safety_checker=None,
                requires_safety_checker=False
            )
            
            self.pipeline = self.pipeline.to(self.device)
            
            # Enable optimizations if available
            try:
                if self.device == "cuda":
                    self.pipeline.enable_memory_efficient_attention()
                    self.pipeline.enable_xformers_memory_efficient_attention()
            except:
                pass  # xformers might not be available
                
            self.model_loaded = True
            logger.info(f"✅ FREE Stable Diffusion loaded on {self.device}")
            return True
            
        except Exception as e:
            logger.error(f"Stable Diffusion load failed: {e}")
            return False
    
    def generate_image(self, prompt: str, output_dir: str = None, **kwargs) -> Path:
        """Generate FREE AI image"""
        if output_dir is None:
            output_dir = Path("out/generated")
        else:
            output_dir = Path(output_dir)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        if self._load_pipeline():
            try:
                start_time = time.time()
                
                result = self.pipeline(
                    prompt=prompt,
                    width=kwargs.get('width', 512),
                    height=kwargs.get('height', 512),
                    num_inference_steps=kwargs.get('num_inference_steps', 20),
                    guidance_scale=kwargs.get('guidance_scale', 7.5),
                    negative_prompt=kwargs.get('negative_prompt', "blurry, low quality, distorted")
                )
                
                image = result.images[0]
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filepath = output_dir / f"ai_image_{timestamp}.png"
                image.save(filepath, "PNG")
                
                generation_time = time.time() - start_time
                logger.info(f"✅ FREE AI image generated in {generation_time:.1f}s: {filepath}")
                return filepath
                
            except Exception as e:
                logger.error(f"Image generation failed: {e}")
                return self._create_placeholder_image(prompt, output_dir)
        else:
            return self._create_placeholder_image(prompt, output_dir)
    
    def _create_placeholder_image(self, prompt: str, output_dir: Path) -> Path:
        """Create beautiful placeholder image"""
        if not PIL_AVAILABLE:
            logger.error("PIL not available for placeholder image")
            return None
            
        try:
            image = Image.new('RGB', (512, 512), color='#1a1a1a')
            draw = ImageDraw.Draw(image)
            
            # Add gradient background
            for y in range(512):
                color_val = int(26 + (y / 512) * 40)
                draw.line([(0, y), (512, y)], fill=(color_val, color_val, color_val + 10))
            
            # Add prompt text
            try:
                font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 24)
                small_font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 16)
            except:
                font = ImageFont.load_default()
                small_font = font
            
            # Wrap text
            lines = self._wrap_text(prompt, 30)
            total_height = len(lines) * 30
            start_y = (512 - total_height) // 2
            
            for i, line in enumerate(lines):
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                x = (512 - text_width) // 2
                y = start_y + i * 30
                
                # Add shadow and main text
                draw.text((x+2, y+2), line, fill='#333333', font=font)
                draw.text((x, y), line, fill='#ffffff', font=font)
            
            # Add watermark
            watermark = "🎨 AI Generated (FREE)"
            bbox = draw.textbbox((0, 0), watermark, font=small_font)
            watermark_width = bbox[2] - bbox[0]
            draw.text((512 - watermark_width - 10, 512 - 40), watermark, fill='#666666', font=small_font)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = output_dir / f"ai_placeholder_{timestamp}.png"
            image.save(filepath, "PNG")
            
            logger.info(f"📝 FREE placeholder created: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Placeholder creation failed: {e}")
            return None
    
    def _wrap_text(self, text: str, max_chars: int) -> List[str]:
        """Wrap text to fit in image"""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 <= max_chars:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines[:4]  # Max 4 lines

# Main generation function
def generate_image(
    prompt: str,
    style: str = "photorealistic",
    size: str = "square",
    output_dir: str = None
) -> Path:
    """Generate a FREE AI image from text prompt"""
    
    generator = FreeImageGenerator()
    
    # Style modifications
    style_prompts = {
        "photorealistic": "photorealistic, high quality, detailed, 4k",
        "artistic": "artistic, painting style, creative, beautiful",
        "cartoon": "cartoon style, animated, colorful, cute",
        "abstract": "abstract art, modern, creative, artistic",
        "cyberpunk": "cyberpunk, neon, futuristic, digital art",
        "fantasy": "fantasy art, magical, mystical, enchanted",
        "professional": "professional, corporate, clean, modern",
        "vintage": "vintage, retro, nostalgic, classic",
        "minimalist": "minimalist, simple, clean, elegant"
    }
    
    enhanced_prompt = f"{prompt}, {style_prompts.get(style, '')}"
    
    # Size configurations
    sizes = {
        "square": {"width": 512, "height": 512},
        "portrait": {"width": 512, "height": 768},
        "landscape": {"width": 768, "height": 512},
        "wide": {"width": 1024, "height": 512},
        "tall": {"width": 512, "height": 1024}
    }
    
    size_config = sizes.get(size, {"width": 512, "height": 512})
    
    return generator.generate_image(
        prompt=enhanced_prompt,
        output_dir=output_dir,
        **size_config
    )

# Testing function
def create_sample_image(output_dir: str = None) -> Path:
    """Create a sample AI image for testing"""
    return generate_image(
        prompt="A beautiful sunset over mountains with a serene lake",
        style="photorealistic",
        size="landscape",
        output_dir=output_dir
    )

# Batch generation
def generate_image_variations(
    prompt: str,
    count: int = 4,
    style: str = "photorealistic",
    output_dir: str = None
) -> List[Path]:
    """Generate multiple variations of the same prompt"""
    images = []
    for i in range(count):
        variation_prompt = f"{prompt}, variation {i+1}"
        image_path = generate_image(variation_prompt, style, output_dir=output_dir)
        if image_path:
            images.append(image_path)
    return images
