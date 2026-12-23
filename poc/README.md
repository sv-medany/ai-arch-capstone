# Sanad proof of concept

Two services that deploy separately, on a small shared core.

| Package | Who uses it | What it does | Can it change anything? |
|---|---|---|---|
| `sanad/assistant/` | Customers | Answers policy questions with RAG, shows order status | No |
| `sanad/campaigns/` | Category managers, marketing leads | Multi-turn agent that drafts campaigns | Saves drafts only; people approve |
| `sanad/shared/` | Both services | Model access, masking, signed tokens, settings | - |

The services never import each other. They have separate databases, roles and tools.

## Layers inside each service
| Layer | Job | May import |
|---|---|---|
| `domain/` | Business rules and ports | `domain`, `shared` |
| `services/` | Service layer: one class per use case | `domain`, `shared` |
| `adapters/` | Databases, vector index, tools, ranking | `domain`, `shared` |
| `api/` | `routes/` (URLs), `controllers/`, `schemas.py`, `views/` | Any layer; routes only reach use cases through a controller |

`tests/test_architecture.py` fails the build when one of these rules is broken.

## Patterns
| Pattern | Where | Why |
|---|---|---|
| Ports and adapters | `domain/ports.py`, `shared/llm/ports.py` | Swap a vendor without touching business rules |
| Abstract factory | `shared/llm/factory.py` | Chat and embedding models are created as a matching set |
| Gateway with circuit breaker | `shared/llm/gateway.py` | One way to reach a model; a sick host is left alone for a minute |
| Repository | Abstract classes in `domain/repositories.py`, SQL in `adapters/persistence/` | Services never see SQL |
| Toolbox | `campaigns/services/tools.py` | A new agent tool is one new class; inputs are checked before it runs |
| Data classes | `domain/models.py`, `shared/llm/models.py`, `campaigns/services/tool_models.py` | Every layer passes named fields, not loose dictionaries |
| Composition root | `bootstrap.py` in each service | The only file that connects everything |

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
uvicorn --factory sanad.assistant.api.app:create_app
```

Open http://127.0.0.1:8000 for the customer chat. In a second terminal, start the campaign agent and open http://127.0.0.1:8001/docs:

```
uvicorn --factory sanad.campaigns.api.app:create_app --port 8001
```

On a 12 GB card you can set `SANAD_CHAT_MODEL=qwen3.5:9b`.

## Run without models
Set `SANAD_MODE=offline`. In PowerShell: `$env:SANAD_MODE="offline"`. Simple stand-ins replace the models: answers quote the policy text, and the campaign agent understands a few fixed phrases.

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
- Sending campaigns, personalization and refund requests are designed but not built.
- All data is made up. SQLite stands in for PostgreSQL, and Qdrant runs inside the process.
