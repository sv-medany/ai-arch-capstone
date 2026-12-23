"""Local Qwen models through Ollama's HTTP API."""
import httpx

from .ports import ModelTurn, ModelUnavailable, ToolCall


class OllamaClient:
    def __init__(self, url: str, timeout: float = 60, transport: httpx.BaseTransport | None = None):
        self.url = url
        self.http = httpx.Client(base_url=url, timeout=httpx.Timeout(timeout, connect=2), transport=transport)

    def post(self, path: str, body: dict) -> dict:
        try:
            reply = self.http.post(path, json=body)
            reply.raise_for_status()
            return reply.json()
        except (httpx.HTTPError, ValueError) as error:
            raise ModelUnavailable(f"{self.url}{path}: {error}") from error

    def models(self) -> set[str]:
        try:
            return {m["name"] for m in self.http.get("/api/tags").raise_for_status().json()["models"]}
        except (httpx.HTTPError, ValueError, KeyError) as error:
            raise ModelUnavailable(f"{self.url}: {error}") from error


class OllamaChat:
    def __init__(self, client: OllamaClient, model: str, context_tokens: int = 8192):
        self.client, self.model, self.context_tokens = client, model, context_tokens
        self.name = f"{model} at {client.url}"

    def complete(self, system: str, user: str, schema: dict | None = None) -> str:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        text = self._ask(messages, {"format": schema} if schema else {}).get("content", "").strip()
        if not text:
            raise ModelUnavailable(f"{self.name} returned no text")
        return text

    def next_turn(self, messages: list[dict], tools: list[dict]) -> ModelTurn:
        message = self._ask(messages, {"tools": tools})
        try:
            calls = [ToolCall(c["function"]["name"], dict(c["function"].get("arguments") or {})) for c in message.get("tool_calls") or []]
        except (KeyError, TypeError, ValueError) as error:
            raise ModelUnavailable(f"{self.name} returned an unreadable tool call") from error
        text = (message.get("content") or "").strip()
        if not text and not calls:
            raise ModelUnavailable(f"{self.name} returned nothing")
        return ModelTurn(text, calls)

    def _ask(self, messages: list[dict], extra: dict) -> dict:
        return self.client.post("/api/chat", {
            "model": self.model, "messages": messages, "stream": False, "think": False, "keep_alive": "30m",
            "options": {"temperature": 0, "num_ctx": self.context_tokens, "num_predict": 600}, **extra}).get("message") or {}


class OllamaEmbedder:
    def __init__(self, client: OllamaClient, model: str):
        self.client, self.name = client, model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = self.client.post("/api/embed", {"model": self.name, "input": texts, "keep_alive": "30m"}).get("embeddings", [])
        if len(vectors) != len(texts):
            raise ModelUnavailable(f"{self.name} returned {len(vectors)} vectors for {len(texts)} texts")
        return vectors

    def embed_question(self, text: str) -> list[float]:
        # Qwen3 embedding models expect an instruction in front of questions, but not documents.
        return self.embed_documents([f"Instruct: Given a customer question, find the store policy that answers it\nQuery: {text}"])[0]
