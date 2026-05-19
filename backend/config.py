"""
A2A E-Commerce Platform — Configuration
All environment variables and system constants, validated by Pydantic.
"""

import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ─── Ollama / LLM ──────────────────────────────────────────
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "llama3"
    EMBED_MODEL: str = "nomic-embed-text"
    LLM_TIMEOUT: int = 120

    DB_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5435/ecommerce"

    # ─── Auth & Security ──────────────────────────────────────
    SECRET_KEY: str = "supersecretkey-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ─── Redis & Celery ───────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379"

    # ─── LLM Routing ──────────────────────────────────────────
    MOONSHOT_API_KEY: str = "sk-placeholder"

    # ─── Email / SendGrid ──────────────────────────────────────
    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = "noreply@a2a.local"

    # ─── RAG / ChromaDB ───────────────────────────────────────
    CHROMA_PATH: str = "./chroma_store"
    RAG_TOP_K: int = 3
    CHROMA_COLLECTION: str = "a2a_ecommerce"

    # ─── WebSocket ─────────────────────────────────────────────
    WS_HEARTBEAT: int = 30

    # ─── Paths ─────────────────────────────────────────────────
    POLICY_DOCS_DIR: str = os.path.join(os.path.dirname(__file__), "data", "docs")
    DATA_DIR: str = os.path.join(os.path.dirname(__file__), "data")

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


# Instantiate the global settings object
settings = Settings()

# Aliases for backward compatibility with the existing codebase
OLLAMA_BASE_URL = settings.OLLAMA_BASE_URL
LLM_MODEL = settings.LLM_MODEL
EMBED_MODEL = settings.EMBED_MODEL
LLM_TIMEOUT = settings.LLM_TIMEOUT
DB_URL = settings.DB_URL
CHROMA_PATH = settings.CHROMA_PATH
RAG_TOP_K = settings.RAG_TOP_K
CHROMA_COLLECTION = settings.CHROMA_COLLECTION
WS_HEARTBEAT = settings.WS_HEARTBEAT
POLICY_DOCS_DIR = settings.POLICY_DOCS_DIR
DATA_DIR = settings.DATA_DIR
