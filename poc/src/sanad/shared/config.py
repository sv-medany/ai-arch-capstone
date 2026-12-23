"""Settings, read from environment variables. Defaults suit an 8 GB graphics card."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def env(name: str, default: str):
    return field(default_factory=lambda: os.getenv(name, default))


@dataclass(frozen=True)
class Settings:
    mode: str = env("SANAD_MODE", "ollama")                       # ollama or offline
    ollama_url: str = env("SANAD_OLLAMA_URL", "http://127.0.0.1:11434")
    chat_model: str = env("SANAD_CHAT_MODEL", "qwen3.5:4b")
    embedding_model: str = env("SANAD_EMBEDDING_MODEL", "qwen3-embedding:0.6b")
    fallback_url: str = env("SANAD_FALLBACK_URL", "")             # a second host running the same model
    assistant_database: str = env("SANAD_ASSISTANT_DATABASE", ":memory:")
    campaigns_database: str = env("SANAD_CAMPAIGNS_DATABASE", ":memory:")
    secret: str = env("SANAD_SECRET", "demo-only-secret")
    policies: Path = Path(__file__).resolve().parents[3] / "data" / "policies"
