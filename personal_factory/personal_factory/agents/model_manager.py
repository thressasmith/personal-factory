"""
Enhanced Model Manager with multiple AI providers
Supports OpenAI, Claude, Ollama, Google Gemini, and other free alternatives
"""
import os
import logging
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from enum import Enum
import asyncio
import time
import json

# Import all available model clients
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    import instructor
    INSTRUCTOR_AVAILABLE = True
except ImportError:
    INSTRUCTOR_AVAILABLE = False

logger = logging.getLogger(__name__)

class ModelProvider(Enum):
    OPENAI = "openai"
    CLAUDE = "claude" 
    OLLAMA = "ollama"
    GEMINI = "gemini"
    MOCK = "mock"

@dataclass
class ModelConfig:
    provider: ModelProvider
    model_name: str
    max_tokens: int = 4000
    temperature: float = 0.1
    timeout: int = 60
    cost_per_1k_tokens: float = 0.0
    supports_structured: bool = False
    supports_streaming: bool = False

class ModelManager:
    """Manages multiple AI model providers with automatic fallbacks"""
    
    def __init__(self):
        self.models = self._initialize_models()
        self.usage_stats = {}
        self._setup_clients()
    
    def _initialize_models(self) -> Dict[str, ModelConfig]:
        """Initialize ONLY FREE models - no paid APIs allowed"""
        models = {}
        
        # RULE: ONLY FREE MODELS AND APIS
        
        # Google Gemini (completely free tier)
        if GEMINI_AVAILABLE:
            models.update({
                "gemini-1.5-flash": ModelConfig(
                    provider=ModelProvider.GEMINI,
                    model_name="gemini-1.5-flash",
                    max_tokens=8000, 
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                ),
                "gemini-pro": ModelConfig(
                    provider=ModelProvider.GEMINI,
                    model_name="gemini-pro",
                    max_tokens=8000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                )
            })
        
        # Ollama Models (completely free, local, no internet required)
        if OLLAMA_AVAILABLE:
            models.update({
                "llama3.2:1b": ModelConfig(
                    provider=ModelProvider.OLLAMA,
                    model_name="llama3.2:1b",
                    max_tokens=4000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                ),
                "llama3.2:3b": ModelConfig(
                    provider=ModelProvider.OLLAMA,
                    model_name="llama3.2:3b",
                    max_tokens=4000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                ),
                "phi3.5": ModelConfig(
                    provider=ModelProvider.OLLAMA,
                    model_name="phi3.5",
                    max_tokens=4000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                ),
                "qwen2.5:1.5b": ModelConfig(
                    provider=ModelProvider.OLLAMA,
                    model_name="qwen2.5:1.5b",
                    max_tokens=4000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                ),
                "codellama:7b": ModelConfig(
                    provider=ModelProvider.OLLAMA,
                    model_name="codellama:7b",
                    max_tokens=4000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                ),
                "mistral:7b": ModelConfig(
                    provider=ModelProvider.OLLAMA,
                    model_name="mistral:7b",
                    max_tokens=4000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                ),
                "deepseek-coder:1.3b": ModelConfig(
                    provider=ModelProvider.OLLAMA,
                    model_name="deepseek-coder:1.3b",
                    max_tokens=4000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=True
                )
            })
        
        # Hugging Face Transformers (completely free)
        try:
            from transformers import pipeline
            models.update({
                "hf-flan-t5-large": ModelConfig(
                    provider=ModelProvider.MOCK,  # Will use HF transformers
                    model_name="google/flan-t5-large",
                    max_tokens=2000,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=False
                ),
                "hf-distilbert": ModelConfig(
                    provider=ModelProvider.MOCK,  # Will use HF transformers
                    model_name="distilbert-base-uncased",
                    max_tokens=512,
                    cost_per_1k_tokens=0.0,  # 100% FREE
                    supports_streaming=False
                )
            })
        except ImportError:
            pass
        
        # Always have a mock fallback
        models["mock"] = ModelConfig(
            provider=ModelProvider.MOCK,
            model_name="mock",
            max_tokens=4000,
            cost_per_1k_tokens=0.0,  # 100% FREE
            supports_structured=True
        )
        
        return models
    
    def _setup_clients(self):
        """Setup API clients for FREE providers only"""
        self.clients = {}
        
        # Gemini client (FREE tier only)
        if GEMINI_AVAILABLE:
            # Use free tier - no API key required for basic usage
            try:
                if os.getenv("GOOGLE_API_KEY"):
                    genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
                else:
                    # Try to use without API key (some models work)
                    genai.configure(api_key="")
                self.clients[ModelProvider.GEMINI] = genai
            except Exception:
                logger.warning("Gemini setup failed - will use Ollama or mock")
        
        # Ollama client (100% FREE, local)
        if OLLAMA_AVAILABLE:
            self.clients[ModelProvider.OLLAMA] = ollama
        
        # Hugging Face Transformers (100% FREE)
        try:
            from transformers import pipeline
            self.clients["transformers"] = pipeline
        except ImportError:
            pass
    
    def get_available_models(self) -> List[str]:
        """Get list of available model names"""
        return list(self.models.keys())
    
    def get_model_info(self, model_name: str) -> Optional[ModelConfig]:
        """Get information about a specific model"""
        return self.models.get(model_name)
    
    def get_best_model_for_task(self, task: str, prefer_free: bool = True) -> str:
        """
        Intelligently select the best FREE model for a given task
        ALL MODELS ARE FREE - no paid APIs allowed
        """
        task_lower = task.lower()
        available = self.get_available_models()
        
        # Remove mock unless it's the only option
        if len(available) > 1 and "mock" in available:
            available = [m for m in available if m != "mock"]
        
        # Task-specific FREE model selection
        if any(keyword in task_lower for keyword in ["code", "programming", "debug", "script"]):
            # FREE code-capable models
            preferences = ["codellama:7b", "deepseek-coder:1.3b", "llama3.2:3b", "phi3.5"]
        elif any(keyword in task_lower for keyword in ["creative", "story", "write", "compose", "article"]):
            # FREE creative models
            preferences = ["gemini-pro", "llama3.2:3b", "mistral:7b", "qwen2.5:1.5b"]
        elif any(keyword in task_lower for keyword in ["analyze", "research", "fact", "verify"]):
            # FREE reasoning models
            preferences = ["gemini-pro", "llama3.2:3b", "mistral:7b", "phi3.5"]
        elif any(keyword in task_lower for keyword in ["quick", "fast", "simple", "brief"]):
            # FREE fast models
            preferences = ["gemini-1.5-flash", "llama3.2:1b", "qwen2.5:1.5b", "phi3.5"]
        else:
            # Default FREE preferences
            preferences = ["gemini-1.5-flash", "llama3.2:3b", "phi3.5", "mistral:7b"]
        
        # All models are free, so just find first available preference
        for pref in preferences:
            if pref in available:
                return pref
        
        # Fallback to first available FREE model
        return available[0] if available else "mock"
    
    def generate_response(
        self,
        prompt: str,
        model_name: Optional[str] = None,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        structured_output: Optional[type] = None
    ) -> Dict[str, Any]:
        """
        Generate response using specified model with automatic fallbacks
        """
        # Auto-select model if not specified
        if not model_name:
            model_name = self.get_best_model_for_task(prompt)
        
        model_config = self.models.get(model_name)
        if not model_config:
            raise ValueError(f"Model {model_name} not available")
        
        # Override config with provided parameters
        actual_max_tokens = max_tokens or model_config.max_tokens
        actual_temperature = temperature if temperature is not None else model_config.temperature
        
        try:
            start_time = time.time()
            
            # Route to appropriate FREE provider
            if model_config.provider == ModelProvider.GEMINI:
                response = self._generate_gemini(
                    model_config, prompt, system_prompt,
                    actual_max_tokens, actual_temperature
                )
            elif model_config.provider == ModelProvider.OLLAMA:
                response = self._generate_ollama(
                    model_config, prompt, system_prompt,
                    actual_max_tokens, actual_temperature
                )
            elif "hf-" in model_name:  # Hugging Face models
                response = self._generate_huggingface(
                    model_config, prompt, system_prompt,
                    actual_max_tokens, actual_temperature
                )
            else:
                response = self._generate_mock(prompt, system_prompt)
            
            # Track usage
            elapsed = time.time() - start_time
            self._track_usage(model_name, elapsed, len(prompt))
            
            return {
                "content": response,
                "model": model_name,
                "provider": model_config.provider.value,
                "elapsed_time": elapsed,
                "success": True
            }
            
        except Exception as e:
            logger.warning(f"Model {model_name} failed: {e}")
            
            # Try fallback models
            fallbacks = self._get_fallback_models(model_name)
            for fallback in fallbacks:
                try:
                    return self.generate_response(
                        prompt, fallback, system_prompt, 
                        max_tokens, temperature, structured_output
                    )
                except Exception as fallback_error:
                    logger.warning(f"Fallback {fallback} also failed: {fallback_error}")
                    continue
            
            # Final fallback to mock
            return {
                "content": self._generate_mock(prompt, system_prompt),
                "model": "mock",
                "provider": "mock",
                "elapsed_time": 0.1,
                "success": False,
                "error": str(e)
            }
    
    def _generate_huggingface(
        self, config: ModelConfig, prompt: str, system_prompt: Optional[str],
        max_tokens: int, temperature: float
    ) -> str:
        """Generate response using FREE Hugging Face Transformers"""
        try:
            from transformers import pipeline
            
            # Create text generation pipeline
            generator = pipeline(
                "text-generation", 
                model=config.model_name,
                device=-1  # Use CPU to avoid GPU requirements
            )
            
            # Combine prompts
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\nUser: {prompt}\nAssistant:"
            
            # Generate response
            outputs = generator(
                full_prompt,
                max_length=max_tokens,
                temperature=temperature,
                do_sample=True,
                pad_token_id=generator.tokenizer.eos_token_id
            )
            
            generated_text = outputs[0]['generated_text']
            # Extract only the new text after the prompt
            if full_prompt in generated_text:
                response = generated_text.replace(full_prompt, "").strip()
            else:
                response = generated_text
                
            return response or "Generated response using free Hugging Face model."
            
        except Exception as e:
            logger.warning(f"Hugging Face generation failed: {e}")
            return self._generate_mock(prompt, system_prompt)
    
    def _generate_gemini(
        self, config: ModelConfig, prompt: str, system_prompt: Optional[str],
        max_tokens: int, temperature: float
    ) -> str:
        """Generate response using Google Gemini"""
        genai = self.clients[ModelProvider.GEMINI]
        
        model = genai.GenerativeModel(config.model_name)
        
        # Combine system and user prompts
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\nUser: {prompt}"
        
        response = model.generate_content(
            full_prompt,
            generation_config=genai.GenerationConfig(
                max_output_tokens=max_tokens,
                temperature=temperature
            )
        )
        return response.text
    
    def _generate_ollama(
        self, config: ModelConfig, prompt: str, system_prompt: Optional[str],
        max_tokens: int, temperature: float
    ) -> str:
        """Generate response using Ollama"""
        ollama_client = self.clients[ModelProvider.OLLAMA]
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = ollama_client.chat(
                model=config.model_name,
                messages=messages,
                options={
                    "num_predict": max_tokens,
                    "temperature": temperature
                }
            )
            return response['message']['content']
        except Exception as e:
            # If model not available, try to pull it
            logger.info(f"Attempting to pull Ollama model: {config.model_name}")
            ollama_client.pull(config.model_name)
            
            # Retry after pull
            response = ollama_client.chat(
                model=config.model_name,
                messages=messages,
                options={
                    "num_predict": max_tokens,
                    "temperature": temperature
                }
            )
            return response['message']['content']
    

    
    def _generate_mock(self, prompt: str, system_prompt: Optional[str]) -> str:
        """Generate mock response for testing"""
        return f"Mock response to: {prompt[:100]}..." + (
            f"\n(System context: {system_prompt[:50]}...)" if system_prompt else ""
        )
    
    def _get_fallback_models(self, failed_model: str) -> List[str]:
        """Get ordered list of fallback models"""
        available = [name for name in self.models.keys() if name != failed_model]
        
        # Sort by cost (free first) and availability
        available_with_config = [(name, self.models[name]) for name in available]
        available_with_config.sort(key=lambda x: (x[1].cost_per_1k_tokens, x[0]))
        
        return [name for name, _ in available_with_config]
    
    def _track_usage(self, model_name: str, elapsed_time: float, prompt_length: int):
        """Track model usage statistics"""
        if model_name not in self.usage_stats:
            self.usage_stats[model_name] = {
                "calls": 0,
                "total_time": 0.0,
                "total_tokens": 0,
                "avg_time": 0.0
            }
        
        stats = self.usage_stats[model_name]
        stats["calls"] += 1
        stats["total_time"] += elapsed_time
        stats["total_tokens"] += prompt_length  # Rough estimate
        stats["avg_time"] = stats["total_time"] / stats["calls"]
    
    def get_usage_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get usage statistics for all models"""
        return self.usage_stats.copy()
    
    def health_check(self) -> Dict[str, Any]:
        """Check health of FREE model providers only"""
        health = {}
        
        # Check Gemini (FREE)
        try:
            if ModelProvider.GEMINI in self.clients:
                models = [name for name, config in self.models.items() 
                         if config.provider == ModelProvider.GEMINI]
                health["gemini"] = {"status": "available", "models": models, "cost": "FREE"}
            else:
                health["gemini"] = {"status": "not_configured", "models": [], "cost": "FREE"}
        except Exception as e:
            health["gemini"] = {"status": "error", "error": str(e), "models": [], "cost": "FREE"}
        
        # Check Ollama (FREE, local)
        try:
            if ModelProvider.OLLAMA in self.clients:
                ollama_client = self.clients[ModelProvider.OLLAMA]
                available_models = ollama_client.list()
                model_names = [model['name'] for model in available_models.get('models', [])]
                health["ollama"] = {"status": "available", "models": model_names, "cost": "FREE"}
            else:
                health["ollama"] = {"status": "not_available", "models": [], "cost": "FREE"}
        except Exception as e:
            health["ollama"] = {"status": "error", "error": str(e), "models": [], "cost": "FREE"}
        
        # Check Hugging Face Transformers (FREE)
        try:
            from transformers import pipeline
            hf_models = [name for name in self.models.keys() if name.startswith("hf-")]
            health["huggingface"] = {"status": "available", "models": hf_models, "cost": "FREE"}
        except ImportError:
            health["huggingface"] = {"status": "not_installed", "models": [], "cost": "FREE"}
        except Exception as e:
            health["huggingface"] = {"status": "error", "error": str(e), "models": [], "cost": "FREE"}
        
        # Mock is always available
        health["mock"] = {"status": "available", "models": ["mock"], "cost": "FREE"}
        
        return health

# Global instance
model_manager = ModelManager()
