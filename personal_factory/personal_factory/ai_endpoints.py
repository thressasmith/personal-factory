# AI Generation Endpoints to add to app/main.py

# Add this import at the top with other imports:
from exports.images import generate_image
from exports.music import generate_music

# Add this BaseModel class with other models:
class AIGenerationRequest(BaseModel):
    prompt: str
    style: Optional[str] = "default"
    size: Optional[str] = "square"
    duration: Optional[float] = 15.0
    quality: Optional[str] = "small"

# Add these endpoints at the end of the file:

@app.post("/api/generate_image")
def generate_ai_image(request: AIGenerationRequest):
    """
    Generate FREE AI image using Stable Diffusion
    """
    try:
        start_time = datetime.now()
        
        file_path = generate_image(
            prompt=request.prompt,
            style=request.style,
            size=request.size
        )
        
        if file_path and file_path.exists():
            # Make path relative to serve via static files
            relative_path = str(file_path).replace(str(Path.cwd()), "").lstrip("/")
            
            end_time = datetime.now()
            generation_time = (end_time - start_time).total_seconds()
            
            return {
                "success": True,
                "file_path": relative_path,
                "message": f"FREE AI image generated in {generation_time:.1f}s!",
                "cost": "$0.00",
                "model": "Stable Diffusion v1.5 (FREE)",
                "generation_time": generation_time
            }
        else:
            return {
                "success": False,
                "error": "Image generation failed"
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/generate_music")
def generate_ai_music(request: AIGenerationRequest):
    """
    Generate FREE AI music using MusicGen
    """
    try:
        start_time = datetime.now()
        
        file_path = generate_music(
            prompt=request.prompt,
            genre=request.style if request.style != "default" else "ambient",
            duration=request.duration,
            quality=request.quality
        )
        
        if file_path and file_path.exists():
            # Make path relative to serve via static files
            relative_path = str(file_path).replace(str(Path.cwd()), "").lstrip("/")
            
            end_time = datetime.now()
            generation_time = (end_time - start_time).total_seconds()
            
            return {
                "success": True,
                "file_path": relative_path,
                "message": f"FREE AI music generated in {generation_time:.1f}s!",
                "cost": "$0.00",
                "model": f"MusicGen-{request.quality} (FREE)",
                "generation_time": generation_time
            }
        else:
            return {
                "success": False,
                "error": "Music generation failed"
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/generate_voice")
def generate_ai_voice(request: AIGenerationRequest):
    """
    Generate FREE AI voice using enhanced TTS
    """
    try:
        start_time = datetime.now()
        
        # Use existing podcast generation but for single voice
        file_path = make_podcast(
            script=request.prompt,
            minutes=int(request.duration / 60) if request.duration > 60 else 1
        )
        
        if file_path and file_path.exists():
            relative_path = str(file_path).replace(str(Path.cwd()), "").lstrip("/")
            
            end_time = datetime.now()
            generation_time = (end_time - start_time).total_seconds()
            
            return {
                "success": True,
                "file_path": relative_path,
                "message": f"FREE AI voice generated in {generation_time:.1f}s!",
                "cost": "$0.00",
                "model": "Piper TTS (FREE)",
                "generation_time": generation_time
            }
        else:
            return {
                "success": False,
                "error": "Voice generation failed"
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@app.get("/api/ai_capabilities")
def get_ai_capabilities():
    """
    Get information about available AI generation capabilities
    """
    return {
        "capabilities": {
            "image_generation": {
                "available": True,
                "model": "Stable Diffusion v1.5",
                "styles": ["photorealistic", "artistic", "cartoon", "abstract", "cyberpunk", "fantasy"],
                "sizes": ["square", "portrait", "landscape", "wide", "tall"],
                "cost": "FREE"
            },
            "music_generation": {
                "available": True,
                "model": "MusicGen",
                "genres": ["ambient", "electronic", "classical", "jazz", "rock", "pop", "cinematic"],
                "qualities": ["small", "medium", "large"],
                "max_duration": 60,
                "cost": "FREE"
            },
            "voice_generation": {
                "available": True,
                "model": "Piper TTS",
                "styles": ["natural", "expressive", "formal", "casual"],
                "max_duration": 300,
                "cost": "FREE"
            }
        },
        "total_cost": "$0.00",
        "privacy": "100% Local",
        "api_limits": "None"
    }
