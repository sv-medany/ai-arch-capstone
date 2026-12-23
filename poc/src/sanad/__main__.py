"""Run `python -m sanad` to check that the local models are ready."""
import sys

from .adapters.llm.ollama import OllamaClient
from .config import Settings
from .domain.ports import ModelUnavailable


def main() -> int:
    settings = Settings()
    try:
        installed = OllamaClient(settings.ollama_url).models()
    except ModelUnavailable:
        print(f"Ollama is not answering at {settings.ollama_url}. Start it, or set SANAD_MODE=offline.")
        return 1
    missing = [m for m in (settings.chat_model, settings.embedding_model) if m not in installed]
    for model in missing:
        print(f"Missing model. Run: ollama pull {model}")
    if not missing:
        print("Ready. Run: uvicorn --factory sanad.api.app:create_app")
    return bool(missing)


if __name__ == "__main__":
    sys.exit(main())
