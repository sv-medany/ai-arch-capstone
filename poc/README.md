# Sanad proof of concept

## Layers
Dependencies point inward only. `tests/test_layers.py` fails the build if an inner layer imports an outer one.

| Layer | Job | May import |
|---|---|---|
| `domain/` | Business rules: chunking, BM25, RRF, guards, routing. Defines the ports | Nothing else |
| `application/` | Use cases: ingest, retrieve, remember, answer, choose a model host | `domain` |
| `adapters/` | `llm/`, `persistence/`, `vector/`, `tools/`: one folder per outside system | `domain`, settings |
| `api/` | `routes/`, `controllers/`, `schemas.py`, `views/` | Any layer; routes never call a use case |

## Patterns
| Pattern | Where | Why |
|---|---|---|
| Ports and adapters | `domain/ports.py` | Swap a vendor without touching business rules |
| Abstract factory | `adapters/llm/factory.py` | Chat, embedding and re-ranking models are created as a matching set |
| Repository | `adapters/persistence/` | SQL lives in one place, one class per table |
| Circuit breaker | `application/gateway.py` | A sick model host is left alone for a minute |
| Controller | `api/controllers/` | Routes hold URLs; controllers call use cases |
| Composition root | `bootstrap.py` | The only file that connects everything |

## Run with local Qwen models
Needs Python 3.11 or newer and [Ollama](https://ollama.com/download).

```
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
cd poc
python -m venv .venv
```

Activate it with `.venv\Scripts\activate` on Windows, or `source .venv/bin/activate` on Mac and Linux. Then:

```
pip install -r requirements.txt
pip install -e .
python -m sanad
uvicorn --factory sanad.api.app:create_app
```

Open http://127.0.0.1:8000. On a 12 GB card you can set `SANAD_CHAT_MODEL=qwen3.5:9b`.

## Run without models
Set `SANAD_MODE=offline`. In PowerShell: `$env:SANAD_MODE="offline"`. Simple stand-ins replace the models, and answers quote the policy text.

## Test
```
pip install -r requirements-dev.txt
pytest
python evals/run_evals.py
```

`run_evals.py` is the release gate. All safety cases and 90% of all cases must pass.

## Limits
- The Intent Router uses keyword rules, so unusual wording can take the wrong road.
- The chat model also re-ranks. Production would use a faster cross-encoder.
- Orders, customers and policies are made up. SQLite stands in for PostgreSQL.
