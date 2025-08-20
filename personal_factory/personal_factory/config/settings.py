import os
from pathlib import Path
from typing import Dict, Any

# Load environment variables from .env file if it exists
def load_env():
    """Load .env file if it exists"""
    env_path = Path(".env")
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

# Load environment on import
load_env()

# Feature flags
FEATURE_CANVA = os.getenv('FEATURE_CANVA', 'true').lower() == 'true'
FEATURE_TTS = os.getenv('FEATURE_TTS', 'true').lower() == 'true'
SAFE_MODE = os.getenv('SAFE_MODE', 'standard').lower()

# Domain filtering
ALLOWED_DOMAINS = os.getenv('ALLOWED_DOMAINS', '').split(',') if os.getenv('ALLOWED_DOMAINS') else []
BLOCKED_DOMAINS = os.getenv('BLOCKED_DOMAINS', '').split(',') if os.getenv('BLOCKED_DOMAINS') else []

# Other settings
DAILY_COST_CAP_USD = float(os.getenv('DAILY_COST_CAP_USD', '5'))
MAX_QPS = int(os.getenv('MAX_QPS', '3'))

# API settings
API_TIMEOUT = int(os.getenv('API_TIMEOUT', '120'))
MAX_FILE_SIZE_MB = int(os.getenv('MAX_FILE_SIZE_MB', '50'))

# Paths
DATA_DIR = Path(os.getenv('DATA_DIR', 'data'))
OUT_DIR = Path(os.getenv('OUT_DIR', 'out'))
CHROMA_DIR = Path(os.getenv('CHROMA_DIR', '.chroma'))

# budgets / toggles / router
BUDGET_MAX_TOKENS = int(os.getenv("BUDGET_MAX_TOKENS", "12000"))
MAX_TOOL_TIME_S   = int(os.getenv("MAX_TOOL_TIME_S", "120"))
MODEL_FAST  = os.getenv("MODEL_FAST", "gpt-4o-mini")
MODEL_REASON= os.getenv("MODEL_REASON", "claude-3-5-sonnet")
MODEL_LONG  = os.getenv("MODEL_LONG", "gpt-4o")
ALWAYS_DO_IT = (os.getenv("ALWAYS_DO_IT","true").lower() in ("1","true","yes","on"))

# Speech-to-Text (Dictation) Settings
USE_OPENAI_WHISPER_API = os.getenv("USE_OPENAI_WHISPER_API", "false").lower() in ("1","true","yes","on")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
STT_MODEL = os.getenv("STT_MODEL", "small")  # tiny, base, small, medium, large-v3
MAX_AUDIO_MB = int(os.getenv("MAX_AUDIO_MB", "20"))
MAX_AUDIO_MINUTES = int(os.getenv("MAX_AUDIO_MINUTES", "5"))

# Auto-push integrations
NOTION_TOKEN = os.getenv("NOTION_TOKEN", "")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "")
GOOGLE_CREDENTIALS_PATH = os.getenv("GOOGLE_CREDENTIALS_PATH", "")
GOOGLE_FOLDER_ID = os.getenv("GOOGLE_FOLDER_ID", "")
OBSIDIAN_VAULT_PATH = os.getenv("OBSIDIAN_VAULT_PATH", "")
AUTO_PUSH_ENABLED = os.getenv("AUTO_PUSH_ENABLED", "false").lower() in ("1", "true", "yes", "on")
AUTO_PUSH_TARGETS = os.getenv("AUTO_PUSH_TARGETS", "").split(",")  # notion,gdocs,obsidian

def get_settings() -> Dict[str, Any]:
    """Get all current settings as a dictionary"""
    return {
        'feature_canva': FEATURE_CANVA,
        'feature_tts': FEATURE_TTS,
        'safe_mode': SAFE_MODE,
        'allowed_domains': ALLOWED_DOMAINS,
        'blocked_domains': BLOCKED_DOMAINS,
        'daily_cost_cap_usd': DAILY_COST_CAP_USD,
        'max_qps': MAX_QPS,
        'api_timeout': API_TIMEOUT,
        'max_file_size_mb': MAX_FILE_SIZE_MB,
        'data_dir': str(DATA_DIR),
        'out_dir': str(OUT_DIR),
        'chroma_dir': str(CHROMA_DIR),
        'budget_max_tokens': BUDGET_MAX_TOKENS,
        'max_tool_time_s': MAX_TOOL_TIME_S,
        'model_fast': MODEL_FAST,
        'model_reason': MODEL_REASON,
        'model_long': MODEL_LONG,
        # STT settings
        'use_openai_whisper_api': USE_OPENAI_WHISPER_API,
        'stt_model': STT_MODEL,
        'max_audio_mb': MAX_AUDIO_MB,
        'max_audio_minutes': MAX_AUDIO_MINUTES,
        'auto_push_enabled': AUTO_PUSH_ENABLED,
        'auto_push_targets': AUTO_PUSH_TARGETS,
        'notion_configured': bool(NOTION_TOKEN and NOTION_DATABASE_ID),
        'google_configured': bool(GOOGLE_CREDENTIALS_PATH),
        'obsidian_configured': bool(OBSIDIAN_VAULT_PATH),
        'has_openai_key': bool(OPENAI_API_KEY)
    }

def is_feature_enabled(feature: str) -> bool:
    """Check if a feature is enabled"""
    feature_map = {
        'canva': FEATURE_CANVA,
        'tts': FEATURE_TTS
    }
    return feature_map.get(feature.lower(), False)
