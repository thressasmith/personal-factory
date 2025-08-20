"""
FREE Music Generation using Meta's MusicGen
Completely free music creation from text prompts
"""
import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
import time
from datetime import datetime
import numpy as np

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from audiocraft.models import MusicGen
    from audiocraft.data.audio import audio_write
    import torchaudio
    AUDIOCRAFT_AVAILABLE = True
except ImportError:
    AUDIOCRAFT_AVAILABLE = False

try:
    import scipy.io.wavfile as wav
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

logger = logging.getLogger(__name__)

class FreeMusicGenerator:
    """FREE Music Generation using Meta's MusicGen"""
    
    def __init__(self):
        self.model = None
        self.device = "cuda" if TORCH_AVAILABLE and torch.cuda.is_available() else "cpu"
        self.model_loaded = False
        
    def _load_model(self, model_size: str = "small"):
        """Load MusicGen model (completely free)"""
        if self.model_loaded:
            return True
            
        if not AUDIOCRAFT_AVAILABLE:
            logger.warning("AudioCraft not available. Install with: pip install audiocraft")
            return False
            
        try:
            # Load free MusicGen model - different sizes available
            model_names = {
                "small": "facebook/musicgen-small",      # Fastest, good quality
                "medium": "facebook/musicgen-medium",    # Better quality, slower
                "large": "facebook/musicgen-large"       # Best quality, slowest
            }
            
            model_name = model_names.get(model_size, "facebook/musicgen-small")
            
            self.model = MusicGen.get_pretrained(model_name)
            self.model.set_generation_params(duration=15)  # Default 15 seconds
            self.model_loaded = True
            
            logger.info(f"✅ FREE MusicGen-{model_size} loaded on {self.device}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load MusicGen: {e}")
            return False
    
    def generate_music(
        self,
        prompt: str,
        duration: float = 15.0,
        output_dir: str = None,
        model_size: str = "small"
    ) -> Path:
        """Generate music using FREE MusicGen"""
        
        if output_dir is None:
            output_dir = Path("out/generated")
        else:
            output_dir = Path(output_dir)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Try MusicGen first
        if self._load_model(model_size):
            try:
                start_time = time.time()
                
                # Set generation parameters
                self.model.set_generation_params(duration=duration)
                
                # Generate music
                descriptions = [prompt]
                wav_audio = self.model.generate(descriptions)
                
                # Save audio
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"ai_music_{timestamp}"
                filepath = output_dir / filename
                
                # Use audiocraft's audio_write for best quality
                audio_write(
                    filepath, 
                    wav_audio[0].cpu(), 
                    self.model.sample_rate, 
                    strategy="loudness",
                    loudness_compressor=True
                )
                
                generation_time = time.time() - start_time
                final_path = filepath.with_suffix('.wav')
                
                logger.info(f"✅ FREE AI music generated in {generation_time:.1f}s: {final_path}")
                return final_path
                
            except Exception as e:
                logger.error(f"MusicGen failed: {e}")
                # Fall back to placeholder
                return self._create_placeholder_audio(prompt, duration, output_dir)
        
        else:
            # Fallback to placeholder
            return self._create_placeholder_audio(prompt, duration, output_dir)
    
    def _create_placeholder_audio(self, prompt: str, duration: float, output_dir: Path) -> Path:
        """Create a pleasant placeholder audio with tones"""
        try:
            # Create pleasant placeholder audio
            sample_rate = 44100
            samples = int(duration * sample_rate)
            
            # Generate a pleasant chord progression based on prompt sentiment
            if any(word in prompt.lower() for word in ["sad", "melancholy", "dark", "minor"]):
                # Minor chord progression (Am, F, C, G)
                frequencies = [220.00, 174.61, 261.63, 196.00]  # A, F, C, G
            elif any(word in prompt.lower() for word in ["happy", "upbeat", "bright", "major"]):
                # Major chord progression (C, G, Am, F)
                frequencies = [261.63, 196.00, 220.00, 174.61]  # C, G, A, F
            elif any(word in prompt.lower() for word in ["jazz", "smooth", "blues"]):
                # Jazz chord progression (Dm7, G7, Cmaj7)
                frequencies = [146.83, 196.00, 261.63, 329.63]  # D, G, C, E
            else:
                # Default pleasant chord (C major)
                frequencies = [261.63, 329.63, 392.00, 523.25]  # C, E, G, C
            
            audio = np.zeros(samples)
            
            # Create chord progression
            chord_duration = duration / len(frequencies)
            
            for i, base_freq in enumerate(frequencies):
                start_sample = int(i * chord_duration * sample_rate)
                end_sample = int((i + 1) * chord_duration * sample_rate)
                chord_samples = end_sample - start_sample
                
                t = np.linspace(0, chord_duration, chord_samples)
                
                # Create chord with harmonics
                chord_freqs = [base_freq, base_freq * 1.25, base_freq * 1.5]  # Root, third, fifth
                
                for j, freq in enumerate(chord_freqs):
                    # Create envelope (attack, sustain, decay)
                    envelope = np.ones(chord_samples)
                    attack_samples = int(0.1 * chord_samples)
                    decay_samples = int(0.2 * chord_samples)
                    
                    # Attack
                    envelope[:attack_samples] = np.linspace(0, 1, attack_samples)
                    # Decay
                    envelope[-decay_samples:] = np.linspace(1, 0, decay_samples)
                    
                    # Generate tone
                    amplitude = 0.15 / (j + 1)  # Reduce amplitude for harmonics
                    tone = amplitude * envelope * np.sin(2 * np.pi * freq * t)
                    
                    # Add to audio
                    audio[start_sample:end_sample] += tone
            
            # Add some subtle reverb effect
            reverb_delay = int(0.05 * sample_rate)  # 50ms delay
            if len(audio) > reverb_delay:
                reverb = np.zeros_like(audio)
                reverb[reverb_delay:] = audio[:-reverb_delay] * 0.3
                audio += reverb
            
            # Normalize
            if np.max(np.abs(audio)) > 0:
                audio = audio / np.max(np.abs(audio)) * 0.8  # Leave some headroom
            
            audio = (audio * 32767).astype(np.int16)
            
            # Save as WAV
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"ai_music_placeholder_{timestamp}.wav"
            filepath = output_dir / filename
            
            if SCIPY_AVAILABLE:
                wav.write(filepath, sample_rate, audio)
            else:
                # Use basic wave module
                import wave
                with wave.open(str(filepath), 'w') as wav_file:
                    wav_file.setnchannels(1)
                    wav_file.setsampwidth(2)
                    wav_file.setframerate(sample_rate)
                    wav_file.writeframes(audio.tobytes())
            
            logger.info(f"🎵 FREE placeholder music created: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to create placeholder audio: {e}")
            return None

# Main generation function
def generate_music(
    prompt: str,
    genre: str = "ambient",
    duration: float = 15.0,
    quality: str = "small",
    output_dir: str = None
) -> Path:
    """Generate FREE AI music from text prompt"""
    
    generator = FreeMusicGenerator()
    
    # Genre-specific prompt enhancements
    genre_prompts = {
        "ambient": "ambient, peaceful, atmospheric, calm, relaxing",
        "electronic": "electronic, synthesizer, upbeat, digital, modern",
        "classical": "classical, orchestra, elegant, sophisticated, instrumental",
        "jazz": "jazz, smooth, improvisation, saxophone, piano",
        "rock": "rock, guitar, energetic, powerful, drums",
        "pop": "pop, catchy, melodic, contemporary, vocals",
        "cinematic": "cinematic, epic, orchestral, dramatic, film score",
        "folk": "folk, acoustic, traditional, organic, storytelling",
        "blues": "blues, soulful, emotional, guitar, harmonica",
        "country": "country, acoustic guitar, storytelling, americana",
        "reggae": "reggae, relaxed, caribbean, rhythm, bass",
        "hip-hop": "hip-hop, beats, rhythm, urban, bass",
        "techno": "techno, electronic, dance, repetitive, synthesizer"
    }
    
    enhanced_prompt = f"{prompt}, {genre_prompts.get(genre, '')}"
    
    return generator.generate_music(
        prompt=enhanced_prompt,
        duration=duration,
        output_dir=output_dir,
        model_size=quality
    )

# Testing function
def create_sample_music(output_dir: str = None) -> Path:
    """Create sample AI music for testing"""
    return generate_music(
        prompt="A peaceful melody for relaxation and meditation",
        genre="ambient",
        duration=20.0,
        output_dir=output_dir
    )

# Batch generation
def generate_music_variations(
    prompt: str,
    count: int = 3,
    genre: str = "ambient",
    duration: float = 15.0,
    output_dir: str = None
) -> List[Path]:
    """Generate multiple music variations"""
    tracks = []
    for i in range(count):
        variation_prompt = f"{prompt}, variation {i+1}"
        track_path = generate_music(
            variation_prompt, 
            genre=genre, 
            duration=duration, 
            output_dir=output_dir
        )
        if track_path:
            tracks.append(track_path)
    return tracks

# Advanced generation with conditioning
def generate_music_with_style(
    prompt: str,
    reference_style: str = None,
    tempo: str = "medium",
    mood: str = "neutral",
    instruments: List[str] = None,
    duration: float = 15.0,
    output_dir: str = None
) -> Path:
    """Generate music with detailed style conditioning"""
    
    # Build detailed prompt
    style_parts = [prompt]
    
    if reference_style:
        style_parts.append(f"in the style of {reference_style}")
    
    # Tempo specifications
    tempo_map = {
        "slow": "slow tempo, relaxed, 60-80 BPM",
        "medium": "medium tempo, comfortable, 90-120 BPM", 
        "fast": "fast tempo, energetic, 130-160 BPM",
        "very_fast": "very fast tempo, intense, 160+ BPM"
    }
    if tempo in tempo_map:
        style_parts.append(tempo_map[tempo])
    
    # Mood specifications
    mood_map = {
        "happy": "joyful, uplifting, positive, bright",
        "sad": "melancholic, emotional, minor key, somber",
        "aggressive": "intense, powerful, driving, forceful",
        "peaceful": "calm, serene, gentle, soothing",
        "mysterious": "enigmatic, dark, atmospheric, suspenseful",
        "romantic": "loving, tender, passionate, emotional"
    }
    if mood in mood_map:
        style_parts.append(mood_map[mood])
    
    # Instrument specifications
    if instruments:
        instruments_str = ", ".join(instruments)
        style_parts.append(f"featuring {instruments_str}")
    
    enhanced_prompt = ", ".join(style_parts)
    
    return generate_music(
        prompt=enhanced_prompt,
        duration=duration,
        output_dir=output_dir
    )
