"""
FREE-ONLY AGENT RULES
Enforces the use of only free tools, APIs, and services across all agents
Based on steipete/agent-rules but modified for free-only usage
"""

# CORE RULE: ABSOLUTELY NO PAID APIS OR SERVICES
FREE_ONLY_POLICY = {
    "core_principle": "ONLY USE COMPLETELY FREE TOOLS, APIS, AND SERVICES",
    
    "allowed_providers": {
        "ai_models": [
            "Ollama (local, completely free)",
            "Google Gemini Free Tier",
            "Hugging Face Transformers (local)",
            "Mock/Fallback models"
        ],
        "apis": [
            "Wikipedia API (free)",
            "DuckDuckGo API (free)", 
            "GitHub API (free tier)",
            "arXiv API (free)",
            "wttr.in weather (free)",
            "RSS feeds (free)",
            "CoinGecko API (free)",
            "qr-server.com (free)"
        ],
        "tools": [
            "Python standard library",
            "Open source packages (pip installable)",
            "Local file operations",
            "System TTS (pyttsx3)",
            "Image processing (Pillow)",
            "PDF processing (pypdf)",
            "Math calculations (built-in)"
        ]
    },
    
    "forbidden_providers": [
        "OpenAI API (costs money)",
        "Anthropic Claude API (costs money)",
        "Any paid AI service",
        "Premium APIs requiring payment",
        "Services with usage limits that cost money"
    ],
    
    "agent_behavior": {
        "always_prefer_free": True,
        "never_suggest_paid_alternatives": True,
        "be_transparent_about_limitations": True,
        "mention_free_status": True,
        "fallback_to_mock_if_needed": True
    },
    
    "quality_standards": {
        "accuracy": "Best effort with free tools",
        "completeness": "Comprehensive within free constraints",
        "reliability": "Consistent with available free resources",
        "transparency": "Always mention which free tool was used"
    }
}

class FreeOnlyEnforcer:
    """Enforces free-only usage across all agent operations"""
    
    def __init__(self):
        self.policy = FREE_ONLY_POLICY
    
    def validate_provider(self, provider_name: str, service_type: str) -> bool:
        """Validate that a provider is on the free list"""
        allowed = self.policy["allowed_providers"].get(service_type, [])
        forbidden = self.policy["forbidden_providers"]
        
        # Check if explicitly forbidden
        for forbidden_item in forbidden:
            if provider_name.lower() in forbidden_item.lower():
                return False
        
        # Check if explicitly allowed
        for allowed_item in allowed:
            if provider_name.lower() in allowed_item.lower():
                return True
        
        # Default to not allowed if not explicitly listed
        return False
    
    def get_free_alternatives(self, requested_service: str) -> list:
        """Get free alternatives for a requested service"""
        alternatives = {
            "openai": ["Ollama llama3.2", "Google Gemini Free", "Hugging Face Transformers"],
            "claude": ["Ollama mistral", "Google Gemini Free", "Hugging Face FLAN-T5"],
            "paid_search": ["DuckDuckGo API", "Wikipedia Search", "GitHub Search"],
            "paid_translation": ["Mock translation", "Local dictionary lookup"],
            "paid_tts": ["pyttsx3 (system TTS)", "espeak (Linux)", "say (macOS)"],
            "paid_image": ["Pillow image manipulation", "matplotlib plots", "ASCII art"],
            "paid_apis": ["Free public APIs", "RSS feeds", "Open data sources"]
        }
        
        return alternatives.get(requested_service, ["Mock implementation", "Manual alternative"])
    
    def enforce_free_only(self, agent_request: dict) -> dict:
        """Enforce free-only usage for any agent request"""
        provider = agent_request.get("provider", "").lower()
        service_type = agent_request.get("service_type", "unknown")
        
        if not self.validate_provider(provider, service_type):
            # Block the request and suggest alternatives
            alternatives = self.get_free_alternatives(provider)
            return {
                "blocked": True,
                "reason": f"Provider '{provider}' is not on the free-only whitelist",
                "alternatives": alternatives,
                "policy": "FREE TOOLS ONLY",
                "suggestion": f"Use one of these free alternatives: {', '.join(alternatives[:3])}"
            }
        
        # Allow the request but add free-only metadata
        agent_request["free_only"] = True
        agent_request["cost"] = "FREE"
        agent_request["policy_compliant"] = True
        
        return agent_request
    
    def get_agent_instructions(self) -> str:
        """Get instructions for agents to follow free-only policy"""
        return """
CRITICAL INSTRUCTIONS - FREE TOOLS ONLY:

1. 🚫 NEVER use paid APIs (OpenAI, Claude, etc.)
2. ✅ ONLY use completely free alternatives:
   - Ollama for local AI (100% free)
   - Google Gemini Free Tier
   - Hugging Face Transformers
   - Free public APIs (Wikipedia, DuckDuckGo, etc.)
   - Open source tools and libraries

3. 📝 ALWAYS mention which free tool you're using
4. 🔄 If a free tool fails, fallback to mock/manual alternatives
5. 💡 Be transparent about limitations of free tools
6. 🎯 Provide the best possible results within free constraints

REMEMBER: The goal is to provide excellent service using ONLY free resources.
"""

# Global enforcer instance
free_only_enforcer = FreeOnlyEnforcer()

def apply_free_only_rules(agent_function):
    """Decorator to apply free-only rules to agent functions"""
    def wrapper(*args, **kwargs):
        # Add free-only enforcement
        if 'provider' in kwargs:
            request = {
                'provider': kwargs['provider'],
                'service_type': kwargs.get('service_type', 'ai_model')
            }
            validated_request = free_only_enforcer.enforce_free_only(request)
            
            if validated_request.get('blocked'):
                return {
                    'error': validated_request['reason'],
                    'alternatives': validated_request['alternatives'],
                    'free_only': True
                }
            
            kwargs.update(validated_request)
        
        # Execute the original function
        result = agent_function(*args, **kwargs)
        
        # Ensure result indicates free usage
        if isinstance(result, dict):
            result['free_only'] = True
            result['cost'] = 'FREE'
        
        return result
    
    return wrapper

def get_free_model_recommendations() -> dict:
    """Get recommended free models for different tasks"""
    return {
        "general_chat": {
            "primary": "llama3.2:3b (Ollama)",
            "fallback": "gemini-1.5-flash",
            "local": "hf-flan-t5-large"
        },
        "code_generation": {
            "primary": "codellama:7b (Ollama)", 
            "fallback": "deepseek-coder:1.3b",
            "local": "hf-code-model"
        },
        "research": {
            "primary": "gemini-pro (free tier)",
            "fallback": "mistral:7b (Ollama)",
            "local": "mock with web search"
        },
        "creative_writing": {
            "primary": "llama3.2:3b (Ollama)",
            "fallback": "gemini-pro",
            "local": "template-based generation"
        },
        "analysis": {
            "primary": "phi3.5 (Ollama)",
            "fallback": "gemini-1.5-flash", 
            "local": "rule-based analysis"
        }
    }

