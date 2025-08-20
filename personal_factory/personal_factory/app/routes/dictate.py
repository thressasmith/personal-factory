# app/routes/dictate.py - FREE-ONLY Audio Processing
from __future__ import annotations
import os, tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
from agents.whisper_service import free_whisper_service
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# FREE-ONLY: No paid APIs allowed
ALLOWED_EXT = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".webm", ".flac"}

def _ext_of(filename: str) -> str:
    import pathlib
    return pathlib.Path(filename or "").suffix.lower()

@router.post("/dictate")
async def dictate(file: UploadFile = File(...)):
    """
    FREE-ONLY Audio Transcription Endpoint
    Uses only local Whisper models - no paid APIs
    """
    logger.info(f"Processing audio file: {file.filename} (FREE transcription)")
    
    # Read file data
    raw = await file.read()
    size_mb = len(raw) / (1024 * 1024)
    
    # Get file extension
    ext = _ext_of(file.filename)
    if ext and ext not in ALLOWED_EXT:
        logger.warning(f"Unsupported extension {ext}, but will try anyway")

    # Save to temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext or ".webm") as tmp:
        tmp.write(raw)
        tmp_path = tmp.name

    try:
        # Use FREE-ONLY Whisper service
        result = free_whisper_service.transcribe_with_fallbacks(
            tmp_path,
            enhance_quality=True  # Use quality enhancements
        )
        
        if result["success"]:
            logger.info(f"FREE transcription successful: {result.get('word_count', 0)} words")
            return {
                "text": result["transcript"],
                "language": result.get("language"),
                "confidence": result.get("language_probability"),
                "duration": result.get("duration"),
                "model": result.get("model_used"),
                "processing_time": result.get("processing_time"),
                "cost": "FREE",
                "service": result.get("service")
            }
        else:
            # Return error with suggestions
            error_msg = result.get("error", "Transcription failed")
            suggestion = result.get("fallback_suggestion", "Try a smaller audio file")
            
            logger.error(f"FREE transcription failed: {error_msg}")
            return JSONResponse(
                status_code=500, 
                content={
                    "error": f"FREE Speech-to-Text failed: {error_msg}",
                    "suggestion": suggestion,
                    "cost": "FREE"
                }
            )

    except Exception as e:
        logger.error(f"Unexpected error in FREE transcription: {e}")
        return JSONResponse(
            status_code=500, 
            content={
                "error": f"FREE Speech-to-Text service unavailable: {e}",
                "suggestion": "Check that faster-whisper is installed",
                "cost": "FREE"
            }
        )
    finally:
        # Cleanup temporary file
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

@router.get("/dictate/info")
async def dictate_info():
    """Get information about the FREE audio transcription service"""
    return {
        "service": "FREE-ONLY Audio Transcription",
        "cost": "FREE",
        "info": free_whisper_service.get_model_info(),
        "note": "Uses only local Whisper models - no paid APIs"
    }

@router.post("/dictate/batch")
async def dictate_batch(files: list[UploadFile] = File(...)):
    """
    Batch transcribe multiple audio files (FREE-ONLY)
    Limited to prevent abuse
    """
    if len(files) > 5:  # Reasonable limit for free service
        raise HTTPException(status_code=413, detail="Maximum 5 files per batch (FREE tier)")
    
    temp_files = []
    
    try:
        # Save all files to temp
        for file in files:
            raw = await file.read()
            ext = _ext_of(file.filename)
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=ext or ".webm") as tmp:
                tmp.write(raw)
                temp_files.append(tmp.name)
        
        # Batch process
        result = free_whisper_service.batch_transcribe(temp_files)
        
        return {
            "results": result["results"],
            "summary": result["summary"],
            "cost": "FREE",
            "service": "FREE batch transcription"
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "error": f"FREE batch transcription failed: {e}",
                "cost": "FREE"
            }
        )
    finally:
        # Cleanup all temp files
        for temp_file in temp_files:
            try:
                os.unlink(temp_file)
            except Exception:
                pass
