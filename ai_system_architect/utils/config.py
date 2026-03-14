"""
Configuration management for AI System Architect - OpenCode GO API.
"""

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, List
import os
from pathlib import Path

# Find the project root directory (where .env file should be)
UTILS_DIR = Path(__file__).parent.absolute()
PROJECT_ROOT = UTILS_DIR.parent.absolute()
ENV_FILE_PATH = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Application settings with OpenCode GO API support."""
    
    # Application
    APP_NAME: str = Field(default="AI System Architect")
    APP_VERSION: str = Field(default="0.1.0")
    DEBUG: bool = Field(default=False)
    
    # OpenCode GO API Configuration
    OPENCODE_API_KEY: str = Field(
        default="",
        description="OpenCode GO API Key from opencode.ai"
    )
    OPENCODE_BASE_URL: str = Field(
        default="https://opencode.ai/zen/go/v1",
        description="Base URL for OpenCode GO API"
    )
    
    # Legacy compatibility (deprecated - use OPENCODE)
    MOONSHOT_API_KEY: str = Field(
        default="",
        description="Legacy - use OPENCODE_API_KEY"
    )
    MOONSHOT_BASE_URL: str = Field(
        default="https://opencode.ai/zen/go/v1",
        description="Legacy - use OPENCODE_BASE_URL"
    )
    
    # Model Configuration
    PRIMARY_MODEL: str = Field(
        default="kimi-k2.5",
        description="Primary model (kimi-k2.5, kimi-k2-thinking, kimi-k2-turbo-preview)"
    )
    REASONING_MODEL: str = Field(
        default="kimi-k2-thinking",
        description="Model with thinking mode"
    )
    FALLBACK_MODELS: List[str] = Field(
        default=["kimi-k2-turbo-preview"]
    )
    
    # Thinking Mode Configuration (Kimi specific)
    ENABLE_THINKING: bool = Field(default=True)
    THINKING_BUDGET: int = Field(default=32000, ge=8000, le=96000)
    
    # Model Parameters
    TEMPERATURE: float = Field(default=0.6, ge=0.0, le=2.0)
    MAX_TOKENS: int = Field(default=4096, ge=1, le=16384)
    TOP_P: float = Field(default=0.95, ge=0.0, le=1.0)
    
    # Performance Settings
    REQUEST_TIMEOUT: int = Field(
        default=180,
        description="Request timeout in seconds (default 3 minutes)"
    )
    FAST_MODE: bool = Field(
        default=False,
        description="Use faster model with shorter max_tokens for quick generation"
    )
    
    # JSON Parsing Settings
    ENABLE_JSON_REPAIR: bool = Field(
        default=True,
        description="Enable automatic JSON repair on parsing failure"
    )
    MAX_JSON_REPAIR_RETRIES: int = Field(
        default=2,
        ge=0,
        le=5,
        description="Maximum retry attempts for JSON repair"
    )
    
    # Logging Settings
    LOG_TO_FILE: bool = Field(
        default=False,
        description="Enable logging to file"
    )
    LOG_FILE_PATH: str = Field(
        default="./logs/app.log",
        description="Path to log file"
    )
    
    # Storage & Memory
    STORAGE_TYPE: str = Field(default="sqlite")
    SQLITE_DB_PATH: str = Field(default="./data/architect_memory.db")
    SESSION_TIMEOUT: int = Field(default=3600)
    MAX_HISTORY_MESSAGES: int = Field(default=10)
    
    # Observability
    LOG_LEVEL: str = Field(default="INFO")
    ENABLE_METRICS: bool = Field(default=True)
    METRICS_PORT: int = Field(default=9090)
    
    # Feature Flags
    ENABLE_REASONING: bool = Field(default=True)
    ENABLE_TOOL_CALLING: bool = Field(default=True)
    ENABLE_MCP_GITHUB: bool = Field(default=True)
    
    # Cost Control
    MAX_REQUESTS_PER_MINUTE: int = Field(default=10)
    ENABLE_CACHING: bool = Field(default=True)
    
    # Security & API Auth
    API_BEARER_TOKEN: str = Field(
        default="",
        description="Bearer token for API authentication (optional)"
    )
    ALLOWED_ORIGINS: str = Field(
        default="http://localhost:3000,http://localhost:8501",
        description="Comma-separated list of allowed CORS origins"
    )
    
    @validator("OPENCODE_API_KEY")
    def validate_api_key(cls, v):
        if not v:
            # Check environment variables
            v = os.getenv("OPENCODE_API_KEY", "")
        if not v:
            # Check legacy env var
            v = os.getenv("MOONSHOT_API_KEY", "")
        return v
    
    @validator("OPENCODE_BASE_URL")
    def validate_base_url(cls, v):
        # Support both OpenCode GO and legacy Moonshot endpoints
        allowed = [
            "https://opencode.ai/zen/go/v1",
            "https://api.moonshot.ai/v1", 
            "https://api.moonshot.cn/v1"
        ]
        if v not in allowed:
            raise ValueError(f"Base URL must be one of {allowed}")
        return v
    
    @validator("PRIMARY_MODEL")
    def validate_model(cls, v):
        allowed = ["kimi-k2.5", "kimi-k2-thinking", "kimi-k2-turbo-preview"]
        if v not in allowed:
            raise ValueError(f"Model must be one of {allowed}")
        return v
    
    @validator("LOG_LEVEL")
    def validate_log_level(cls, v):
        allowed = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {allowed}")
        return v.upper()
    
    @validator("ALLOWED_ORIGINS")
    def validate_allowed_origins(cls, v):
        # Split by comma and strip whitespace
        origins = [origin.strip() for origin in v.split(",")]
        return ",".join(origins)
    
    # Pydantic V2 style config
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"  # Ignore extra fields from .env that are not in this class
    )


settings = Settings()


def get_settings() -> Settings:
    """Get settings instance."""
    return settings


def get_allowed_origins() -> List[str]:
    """Get allowed CORS origins as list."""
    settings = get_settings()
    return [origin.strip() for origin in settings.ALLOWED_ORIGINS.split(",")]


def validate_critical_settings() -> List[str]:
    """Validate critical settings before startup."""
    errors = []
    
    if not settings.OPENCODE_API_KEY:
        errors.append("OPENCODE_API_KEY is required. Get from https://opencode.ai/")
    
    if not os.path.exists(os.path.dirname(settings.SQLITE_DB_PATH)):
        os.makedirs(os.path.dirname(settings.SQLITE_DB_PATH), exist_ok=True)
    
    return errors
