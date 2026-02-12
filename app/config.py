"""Configuration de l'application."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Configuration de l'application."""
    
    # Database
    DATABASE_URL: str
    
    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    
    # App
    APP_NAME: str = "OEE Audit API"
    DEBUG: bool = True
    
    class Config:
        env_file = ".env"


settings = Settings()