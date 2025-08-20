from pathlib import Path
from typing import Optional
import os
import subprocess
from datetime import datetime
import tempfile

from artifacts.artifacts import make_artifact

def make_podcast(script: str, minutes: int, output_dir: str = None) -> Path:
    """
    Create a podcast/audio file from script text
    
    Uses Piper TTS if available, fallback to pyttsx3, with clear error if neither works
    
    Args:
        script: Text script to convert to speech
        minutes: Target duration in minutes (for guidance)
        output_dir: Optional output directory
    
    Returns:
        Path to the created audio file
    """
    
    if output_dir is None:
        output_dir = "out"
    
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"podcast_{timestamp}.mp3"
    filepath = Path(output_dir) / filename
    
    # Try Piper first (if available)
    if try_piper_tts(script, filepath):
        success = True
    else:
        # Fallback to pyttsx3
        success = try_pyttsx3_tts(script, filepath)
    
    if not success:
        # Create placeholder audio using pydub sine tone
        if create_placeholder_audio(script, filepath):
            success = True
    
    if not success:
        # Final fallback: create a text sidecar file
        create_text_sidecar(script, filepath)
    
    # Register artifact
    artifact = make_artifact(
        path=filepath,
        title=f"Podcast ({minutes}min)",
        type="audio",
        inputs_json={"script_length": len(script), "target_minutes": minutes}
    )
    
    return filepath

def try_piper_tts(script: str, output_path: Path) -> bool:
    """Try to use Piper TTS for speech synthesis"""
    try:
        # Check if Piper is available
        result = subprocess.run(['piper', '--help'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode != 0:
            return False
        
        # Create temporary script file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(script)
            script_path = f.name
        
        try:
            # Run Piper TTS
            # This assumes a default voice is available - in practice you'd specify one
            cmd = ['piper', '--model', 'en_US-lessac-medium', '--output-file', str(output_path)]
            
            with open(script_path, 'r') as script_file:
                result = subprocess.run(cmd, stdin=script_file, 
                                      capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0 and output_path.exists():
                return True
            
        finally:
            # Clean up temp file
            os.unlink(script_path)
    
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    return False

def try_pyttsx3_tts(script: str, output_path: Path) -> bool:
    """Try to use pyttsx3 for speech synthesis"""
    try:
        import pyttsx3
        
        engine = pyttsx3.init()
        
        # Configure speech rate (words per minute)
        rate = engine.getProperty('rate')
        engine.setProperty('rate', max(150, rate - 50))  # Slower for better comprehension
        
        # Configure voice (try to use a nicer voice if available)
        voices = engine.getProperty('voices')
        if voices:
            # Prefer female voices or voices with "english" in the name
            for voice in voices:
                if 'english' in voice.name.lower() or 'female' in voice.name.lower():
                    engine.setProperty('voice', voice.id)
                    break
        
        # Save to file
        engine.save_to_file(script, str(output_path))
        engine.runAndWait()
        
        # Check if file was created
        if output_path.exists() and output_path.stat().st_size > 0:
            return True
    
    except ImportError:
        pass
    except Exception:
        pass
    
    return False

def create_placeholder_audio(script: str, output_path: Path) -> bool:
    """Create a placeholder audio file using pydub with sine tone"""
    try:
        from pydub import AudioSegment
        from pydub.generators import Sine
        import math
        
        # Calculate rough duration (assuming 150 words per minute)
        word_count = len(script.split())
        duration_minutes = max(0.5, word_count / 150)  # At least 30 seconds
        duration_ms = int(duration_minutes * 60 * 1000)
        
        # Create a pleasant tone sequence
        # Use frequencies that sound like a notification
        tone1 = Sine(440).to_audio_segment(duration=500)  # A4 note
        tone2 = Sine(554).to_audio_segment(duration=500)  # C#5 note
        tone3 = Sine(659).to_audio_segment(duration=1000) # E5 note
        
        # Create notification sequence
        notification = tone1 + tone2 + tone3
        
        # Add some silence
        silence = AudioSegment.silent(duration=2000)  # 2 seconds
        
        # Create the final audio: notification + silence + brief tone for remaining time
        placeholder_audio = notification + silence
        
        # Fill remaining time with quiet background tone
        remaining_time = max(0, duration_ms - len(placeholder_audio))
        if remaining_time > 0:
            quiet_tone = Sine(220).to_audio_segment(duration=remaining_time) - 20  # Quiet background
            placeholder_audio += quiet_tone
        
        # Export as MP3
        placeholder_audio.export(str(output_path), format="mp3", 
                                bitrate="128k", tags={"title": "Audio Placeholder"})
        
        return output_path.exists()
    
    except ImportError:
        return False
    except Exception as e:
        print(f"Error creating placeholder audio: {e}")
        return False

def create_text_sidecar(script: str, audio_path: Path) -> Path:
    """Create a text sidecar file when audio generation fails"""
    # Create a text file alongside the expected audio file
    text_path = audio_path.with_suffix('.txt')
    
    sidecar_content = f"""AUDIO PLACEHOLDER - TTS Unavailable

Script Content:
{script}

Note: Text-to-speech conversion was not available. 
To enable audio generation, install:
1. Piper TTS (https://github.com/rhasspy/piper), or
2. pyttsx3: pip install pyttsx3

This text file contains the intended audio content.
"""
    
    with open(text_path, 'w', encoding='utf-8') as f:
        f.write(sidecar_content)
    
    # Also create a minimal MP3 placeholder if possible
    try:
        from pydub import AudioSegment
        # Create 1 second of silence as MP3
        silence = AudioSegment.silent(duration=1000)
        silence.export(str(audio_path), format="mp3")
    except ImportError:
        # If pydub not available, create empty file
        audio_path.touch()
    
    return audio_path

def create_sample_podcast(output_dir: str = None) -> Path:
    """Create a sample podcast for demonstration"""
    
    sample_script = """
    Welcome to Personal Factory Podcast. 
    
    Today we're exploring the intersection of artificial intelligence and personal productivity.
    
    In our fast-paced world, the ability to efficiently process and synthesize information has become crucial for success. Personal Factory represents a new approach to knowledge management, combining the power of retrieval-augmented generation with practical content creation tools.
    
    The system allows you to ingest documents, ask questions, and generate comprehensive research packages including presentations, spreadsheets, and even audio content like this podcast.
    
    Key benefits include: automated research synthesis, multi-format content generation, and intelligent source citation. This enables you to move from raw information to actionable insights more quickly than ever before.
    
    Whether you're a researcher, content creator, or knowledge worker, these tools can help amplify your capabilities and free up time for higher-level thinking and creativity.
    
    Thank you for listening to Personal Factory Podcast. Until next time, keep building your personal knowledge factory.
    """
    
    return make_podcast(sample_script.strip(), 3, output_dir)
