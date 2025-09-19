"""Configuration management for Bookworm Agents"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Google Gemini API - made optional for lazy loading
    google_api_key: Optional[str] = Field(default=None, env="GOOGLE_API_KEY")

    # AutoGen settings
    autogen_timeout: int = Field(default=300, env="AUTOGEN_TIMEOUT")

    # Book writing settings
    default_model: str = Field(default="gemini-1.5-flash", env="DEFAULT_MODEL")
    max_retries: int = Field(default=3, env="MAX_RETRIES")

    class Config:
        env_file = ".env"
        case_sensitive = False


# Lazy-loaded settings
_settings = None

def get_settings() -> Settings:
    """Get settings instance, loading environment variables on first access"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings

# For backward compatibility, provide a settings object that loads on first access
class LazySettings:
    def __getattr__(self, name):
        return getattr(get_settings(), name)

settings = LazySettings()
