"""Configuration settings loaded from environment variables."""

import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    db_host: str = "localhost"
    db_port: str = "5432"
    db_name: str = ""
    db_user: str = ""
    db_password: str = ""
    db_sslmode: str = "require"
    db_schema: str = "helpdesk"
    
    # OpenAI API for embeddings
    openai_api_key: str = ""
    
    # Claude API
    anthropic_api_key: str = ""
    
    # API Security
    api_secret_key: str = ""
    
    # JWT
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    
    # CORS
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
