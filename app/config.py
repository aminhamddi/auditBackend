"""Configuration de l'application."""

import sys
from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration de l'application."""

    # Database - Required
    DATABASE_URL: str = Field(alias="DATABASE_URL")
    DB_HOST: str = Field(default="localhost", alias="DB_HOST")
    DB_PORT: int = Field(default=5432, alias="DB_PORT")
    DB_NAME: str = Field(alias="DB_NAME")
    DB_USER: str = Field(alias="DB_USER")
    DB_PASSWORD: str = Field(alias="DB_PASSWORD")

    # JWT
    SECRET_KEY: str = Field(alias="SECRET_KEY")
    ALGORITHM: str = Field(default="HS256", alias="ALGORITHM")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=480, alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    # App
    APP_NAME: str = Field(default="OEE Audit API", alias="APP_NAME")
    DEBUG: bool = Field(default=False, alias="DEBUG")
    ENVIRONMENT: str = Field(default="development", alias="ENVIRONMENT")

    # NLP Ensemble
    NLP_SK_THRESHOLD: float = Field(default=0.55, alias="NLP_SK_THRESHOLD")
    NLP_RULE_WEIGHT: float = Field(default=0.2, alias="NLP_RULE_WEIGHT")
    NLP_ML_WEIGHT: float = Field(default=0.8, alias="NLP_ML_WEIGHT")
    NLP_AGREEMENT_BONUS: float = Field(default=0.1, alias="NLP_AGREEMENT_BONUS")
    NLP_MAX_CATEGORIES: int = Field(default=2, alias="NLP_MAX_CATEGORIES")

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


# Create singleton
try:
    settings = Settings()
except ValidationError as e:
    print("=" * 60)
    print("CONFIGURATION ERROR - Missing or invalid required environment variables")
    print("=" * 60)
    for error in e.errors():
        print(f"  - {error['loc'][0]}: {error['msg']}")
    sys.exit(1)
