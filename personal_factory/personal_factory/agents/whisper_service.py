"""
FREE-ONLY Whisper Service
Enhanced audio processing using only free tools
No paid APIs - only local processing
"""
import os
import tempfile
import json
import subprocess
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
import time

logger = logging.getLogger(__name__)

class FreeWhisperService:
    """Free-only Whisper service using local models and tools"""
    
    def __init__(self):
        self.model = None
        self.model_size = "small"  # Start with small for speed
        self.supported_formats = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".webm", ".flac"}
        self.max_file_size_mb = 25  # Free tier limit
        self.max_duration_minutes = 10  # Free tier limit
        
    def _ensure_model(self, model_size: str = None):
        """Load the local Whisper model (completely free)"""
        if self.model is None or (model_size and model_size != self.model_size):
            try:
                from faster_whisper import WhisperModel
                
                model_size = model_size or self.model_size
                logger.info(f"Loading FREE Whisper model: {model_size}")
                
                # Use CPU with int8 for maximum compatibility (no GPU required)
                self.model = WhisperModel(
                    model_size, 
                    device="cpu",  # Always use CPU for free compatibility
                    compute_type="int8"  # Most compatible
                )
                self.model_size = model_size
                
            except ImportError:
                logger.error("faster-whisper not installed. Install with: pip install faster-whisper")
                raise Exception("FREE Whisper model not available - install faster-whisper")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
                raise Exception(f"FREE Whisper model failed to load: {e}")
        
        return self.model
    
    def validate_audio_file(self, file_path: str, filename: str = None) -> Dict[str, Any]:
        """Validate audio file for free processing"""
        try:
            # Check file existence
            if not os.path.exists(file_path):
                return {"valid": False, "error": "File not found"}
            
            # Check file size
            file_size = os.path.getsize(file_path)
            size_mb = file_size / (1024 * 1024)
            
            if size_mb > self.max_file_size_mb:
                return {
                    "valid": False, 
                    "error": f"File too large: {size_mb:.1f}MB (max: {self.max_file_size_mb}MB)"
                }
            
            # Check file extension
            if filename:
                ext = Path(filename).suffix.lower()
                if ext and ext not in self.supported_formats:
                    logger.warning(f"Unsupported format {ext}, but will try anyway")
            
            # Check duration using ffprobe (free tool)
            duration_info = self._get_audio_duration(file_path)
            if duration_info["duration"] and duration_info["duration"] > self.max_duration_minutes * 60:
                return {
                    "valid": False,
                    "error": f"Audio too long: {duration_info['duration']/60:.1f} minutes (max: {self.max_duration_minutes} minutes)"
                }
            
            return {
                "valid": True,
                "size_mb": size_mb,
                "duration_seconds": duration_info["duration"],
                "format": duration_info.get("format", "unknown")
            }
            
        except Exception as e:
            return {"valid": False, "error": f"Validation failed: {e}"}
    
    def _get_audio_duration(self, file_path: str) -> Dict[str, Any]:
        """Get audio duration using free ffprobe tool"""
        try:
            # Use ffprobe (free tool from ffmpeg)
            result = subprocess.run([
                "ffprobe", "-v", "error", 
                "-show_entries", "format=duration,format_name",
                "-of", "json", file_path
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                format_info = data.get("format", {})
                return {
                    "duration": float(format_info.get("duration", 0)),
                    "format": format_info.get("format_name", "unknown")
                }
        except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError):
            pass
        except Exception as e:
            logger.warning(f"ffprobe failed: {e}")
        
        return {"duration": None, "format": "unknown"}
    
    def transcribe_audio(
        self, 
        file_path: str, 
        language: str = None,
        model_size: str = None,
        enhance_quality: bool = True
    ) -> Dict[str, Any]:
        """
        Transcribe audio using FREE local Whisper
        
        Args:
            file_path: Path to audio file
            language: Language code (optional, auto-detect if None)
            model_size: Whisper model size (tiny, base, small, medium, large)
            enhance_quality: Whether to use quality enhancement features
        """
        start_time = time.time()
        
        try:
            # Validate file first
            validation = self.validate_audio_file(file_path)
            if not validation["valid"]:
                return {
                    "success": False,
                    "error": validation["error"],
                    "cost": "FREE"
                }
            
            # Load model
            model = self._ensure_model(model_size)
            
            # Transcription options for quality
            transcribe_options = {
                "vad_filter": enhance_quality,  # Voice Activity Detection
                "beam_size": 5 if enhance_quality else 1,
                "language": language,
                "task": "transcribe"
            }
            
            # Remove None values
            transcribe_options = {k: v for k, v in transcribe_options.items() if v is not None}
            
            logger.info(f"Transcribing with FREE Whisper {self.model_size} model...")
            
            # Transcribe
            segments, info = model.transcribe(file_path, **transcribe_options)
            
            # Process segments
            transcript_parts = []
            timestamps = []
            
            for segment in segments:
                text = segment.text.strip()
                if text:
                    transcript_parts.append(text)
                    timestamps.append({
                        "start": segment.start,
                        "end": segment.end,
                        "text": text
                    })
                
                # Safety break for very long audio
                if len(" ".join(transcript_parts)) > 50000:
                    logger.warning("Transcript truncated due to length")
                    break
            
            # Combine transcript
            full_transcript = " ".join(transcript_parts)
            
            # Processing stats
            processing_time = time.time() - start_time
            
            result = {
                "success": True,
                "transcript": full_transcript,
                "language": getattr(info, "language", "unknown"),
                "language_probability": getattr(info, "language_probability", 0.0),
                "duration": getattr(info, "duration", validation.get("duration_seconds", 0)),
                "segments": timestamps,
                "model_used": f"whisper-{self.model_size}",
                "processing_time": processing_time,
                "word_count": len(full_transcript.split()),
                "cost": "FREE",
                "service": "faster-whisper (local)"
            }
            
            logger.info(f"FREE transcription completed in {processing_time:.1f}s - {len(full_transcript)} chars")
            return result
            
        except Exception as e:
            logger.error(f"FREE Whisper transcription failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "cost": "FREE",
                "fallback_suggestion": "Try with a smaller model size or shorter audio file"
            }
    
    def transcribe_with_fallbacks(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """Transcribe with automatic fallbacks to smaller models"""
        model_sizes = ["small", "base", "tiny"]  # Start with small, fallback to smaller
        
        for model_size in model_sizes:
            try:
                result = self.transcribe_audio(file_path, model_size=model_size, **kwargs)
                if result["success"]:
                    return result
                else:
                    logger.warning(f"Model {model_size} failed: {result.get('error')}")
            except Exception as e:
                logger.warning(f"Model {model_size} exception: {e}")
                continue
        
        # All models failed
        return {
            "success": False,
            "error": "All FREE Whisper models failed",
            "cost": "FREE",
            "suggestion": "Check audio file format and size"
        }
    
    def get_available_models(self) -> List[str]:
        """Get list of available FREE Whisper models"""
        return ["tiny", "base", "small", "medium", "large"]
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about current model"""
        return {
            "current_model": self.model_size if self.model else None,
            "available_models": self.get_available_models(),
            "max_file_size_mb": self.max_file_size_mb,
            "max_duration_minutes": self.max_duration_minutes,
            "supported_formats": list(self.supported_formats),
            "cost": "FREE",
            "service": "faster-whisper (local)"
        }
    
    def enhance_audio_quality(self, input_path: str, output_path: str = None) -> Dict[str, Any]:
        """Enhance audio quality using free tools before transcription"""
        try:
            if not output_path:
                output_path = input_path.replace(Path(input_path).suffix, "_enhanced.wav")
            
            # Use ffmpeg for audio enhancement (free tool)
            cmd = [
                "ffmpeg", "-i", input_path,
                "-af", "highpass=f=200,lowpass=f=3000,volume=2.0",  # Basic audio cleanup
                "-ar", "16000",  # Standard sample rate for Whisper
                "-ac", "1",      # Mono
                "-y",            # Overwrite output
                output_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                return {
                    "success": True,
                    "enhanced_path": output_path,
                    "tool": "ffmpeg (free)"
                }
            else:
                return {
                    "success": False,
                    "error": f"ffmpeg failed: {result.stderr}",
                    "original_path": input_path
                }
                
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Audio enhancement timed out"}
        except FileNotFoundError:
            return {"success": False, "error": "ffmpeg not found - install ffmpeg for audio enhancement"}
        except Exception as e:
            return {"success": False, "error": f"Enhancement failed: {e}"}
    
    def batch_transcribe(self, file_paths: List[str], **kwargs) -> Dict[str, Any]:
        """Batch transcribe multiple files"""
        results = {}
        total_start = time.time()
        
        for file_path in file_paths:
            filename = Path(file_path).name
            logger.info(f"Processing {filename}...")
            
            result = self.transcribe_with_fallbacks(file_path, **kwargs)
            results[filename] = result
        
        total_time = time.time() - total_start
        successful = sum(1 for r in results.values() if r.get("success"))
        
        return {
            "results": results,
            "summary": {
                "total_files": len(file_paths),
                "successful": successful,
                "failed": len(file_paths) - successful,
                "total_time": total_time,
                "cost": "FREE"
            }
        }

# Global instance
free_whisper_service = FreeWhisperService()

# Convenience functions for backward compatibility
def transcribe_audio_free(file_path: str, **kwargs) -> Dict[str, Any]:
    """Transcribe audio using only free tools"""
    return free_whisper_service.transcribe_with_fallbacks(file_path, **kwargs)

def validate_audio_free(file_path: str, filename: str = None) -> Dict[str, Any]:
    """Validate audio file for free processing"""
    return free_whisper_service.validate_audio_file(file_path, filename)
