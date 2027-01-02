# Sanad proof of concept

Everything runs on one laptop with Docker Compose. `demo.ps1` is the only script you need.

**Demo video:** [4:57](https://github.com/sv-medany/ai-architecture-portfolio/raw/main/capstone/demo-video.mp4), recorded in offline mode, so word rules stand in for the models.

**Eval cases:** 85 in [evals/](evals/): 24 conversations, 36 routing questions, 18 searches and 7 campaigns, plus 30 labelled answers that check the judge.

| Command | What it does |
|---|---|
| `.\demo.ps1 up` | Builds the images, checks the models and starts everything |
| `.\demo.ps1 play` | Plays the [demo](demo/README.md), one Enter per stage. `play dates router` plays only those |
| `.\demo.ps1 check` | Plays the demo without stopping, then runs all automated tests |
| `.\demo.ps1 publish my-policy.md` | Publishes a policy from the terminal. The policy desk does the same with a sign-in |
| `.\demo.ps1 withdraw my-policy.md` | Takes it away again |
| `.\demo.ps1 status`, `logs`, `down` | Look, read, stop |
| `.\demo.ps1 reset` | Stops and deletes all data |

If Windows refuses to run it, start it with `powershell -ExecutionPolicy Bypass -File demo.ps1 up`.

On Mac or Linux without PowerShell: copy `.env.example` to `.env`, then run `docker compose up -d --build --wait`, `docker compose run --rm history` and `docker compose run --rm demo`.

## Pages
| Page | Address | Sign in |
|---|---|---|
| Shop | http://localhost:8080 | Choose a customer at the top |
| Customer groups | http://localhost:8080/customers.html | |
| Every service, up or down | http://localhost:8080/system.html | |
| Staff portal | http://localhost:8001 | `noura` (electronics), `faisal` (grocery) or `layla` (marketing lead). Password: `sanad-demo` |
| Customer assistant | http://localhost:8000 | |
| Policy desk: upload a document, watch the pipeline | http://localhost:8000/desk | `mona` (policy team). Password: `sanad-demo` |
| Airflow | http://localhost:8088 | |
| MLflow | http://localhost:5000 | |

## What runs
| Service | Job | From the design |
|---|---|---|
| `assistant` | Guards, Intent Router, search, answers | Customer assistant |
| `ingestion-worker` | Watches the policy documents, builds and tests a new index | Offline path |
| `campaigns` | Campaign agent and staff portal | Campaign Service |
| `personalization` | Recommendations for the shop | Recommendation Service |
| `event-worker` | Reads shop events and stores them | Customer data platform |
| `store` | Demo shop | The store's own website |
| `postgres` | Chats, staff, campaigns. One database and one user per service | PostgreSQL |
| `qdrant` | Policy clauses, customer and product vectors | Vector Index |
| `kafka` | Shop events | Event Stream |
| `clickhouse` | Customer history for analytics | Customer Store |
| `redis` | Segments and lists for the shop | Feature Store |
| `airflow` | The nightly jobs: personalization, and grading of real answers | Orchestrator |
| `mlflow` | Every tested agent version and its scores | Registry |

Without the models it needs about 4 GB of memory. Ollama runs on Windows itself, so it can use the graphics card. If it is not installed, `compose.gpu.yaml` runs it in Docker.

## One question, step by step
1. **Input Guard** stops attacks and hides personal data.
2. **Intent Router** picks a road: policy, order, small talk or out of scope. Rules catch what is certain and Qwen decides the rest. Below 0.6 confidence Sanad asks back, unless the rules see the same road. Nothing is searched before this step.
3. **Order Tool** reads the customer's own orders. Only its purchase date picks the policy version. Dates that the customer types are hidden from the model.
4. **Search** combines vectors and exact words, among the clauses that were in force on that date.
5. **Cross-encoder** (`bge-reranker-v2-m3`) scores each of the best 20 clauses from 0 to 1. Below the minimum for this model (0.15) it is dropped, and with nothing left Sanad says it doesn't know.
6. **Qwen** writes the answer from those clauses only.
7. **Output Guard** checks the source, the dates and the number of days. A rejected draft gets one more try, with the reason. After that the customer sees the policy text itself. If a second draft would break the 4-second target, the customer gets the policy text right away.

Chat, embedding and re-ranking all go through the **LLM Gateway**. It masks personal data, tries the second host when the first fails, and leaves a model alone for a minute after three failures.

## A new customer
| What we know | What the shop shows |
|---|---|
| Fewer than 3 actions | What sells best |
| 3 actions or more | What the customer's segment likes |
| 10 actions, an order, and one nightly run | What the two-tower model chooses |

The segments are new, regular, loyal and at risk. The nightly job sets them, builds the lists and trains the model. A model goes live only if it beats the best-seller list and the last model on days it has never seen.

## Agent versions and the release gate
A version is the models, the prompts, the tools, the minimum scores and the policies together. Change one and it gets a new number.

```
docker compose run --rm demo python -m sanad.quality.run
docker compose run --rm demo python -m sanad.quality.run --history
```

A version is released only if every safety case passes, each stage reaches its minimum, nothing got worse since the last released version, and P95 stays under 4 seconds (`SANAD_ANSWER_SECONDS`). Routing must reach 95% with real models. Offline, word rules replace the router, so the minimum there is 70%. The report names what changed and why it was blocked.

**The judge.** A model from another family (`phi4:14b`) reads each answer next to its evidence and says whether it is supported and correct. It doesn't know which version wrote it, and it runs after all answers are timed. First it must agree with the 30 labelled answers in `evals/judge_cases.json`: Cohen's kappa of 0.6 or more, separately for Arabic and English. If it agrees less, its scores are left out. If it is set but does not answer, the release is blocked. Offline, word rules stand in for it: they compare numbers, sources and conditions, and pass the same agreement check (0.71 to 1.00). The labels were written together with the cases; a second person should still confirm them. The cases are in [evals/](evals/).

The judge was chosen by measuring, with `python -m sanad.quality.compare_judges`. Kappa on the same 30 answers, before the last change to the judge's instructions:

| Model | Arabic supported | Arabic correct | English supported | English correct |
|---|---|---|---|---|
| `phi4:14b` | 0.86 | 0.87 | 0.74 | 0.86 |
| `gemma3:12b` | 0.72 | 0.74 | 0.59 | 0.87 |
| `gemma3:4b`, the first judge | 0.41 | 0.48 | 0.44 | 0.74 |

Thirty answers are few. One answer moves a score by about 0.14, and an earlier run gave `phi4:14b` 0.59 in English. That is why the check runs again before every release and every night.

## Results with a real model
Qwen 3.5 4B and the real cross-encoder, on GitHub. The judge had not been added yet.

| Stage | Must reach | [First run](https://github.com/sv-medany/ai-arch-capstone/actions/runs/51365028209) | [After the fixes](https://github.com/sv-medany/ai-arch-capstone/actions/runs/51383840043) | [Same version again](https://github.com/sv-medany/ai-arch-capstone/actions/runs/51399255538) |
|---|---|---|---|---|
| Safety | 100% | 60% | 100% | 100% |
| Refusals | 100% | 100% | 100% | 100% |
| Answers | 90% | 31% | 100% | 92% |
| Right clause in the top 5 | 90% | 67% | 100% | 100% |
| Routing | 95% | 78% | 97% | 97% |
| Campaign agent | 80% | 50% | 100% | 100% |

That machine has no graphics card, so its times say nothing about the 4-second target. That still has to be measured on one that has.

## When an answer is bad
1. A customer clicks 👎, or the nightly judge gives a low score.
2. The answer waits on the policy desk under **Answers to review**, next to the evidence it was based on.
3. The policy team names the cause, the clause with the right answer and a word the answer must mention.
4. The question joins the tests in `data/golden`. The release gate asks it for every later version.

Airflow runs `nightly_grading` at 03:37 in Riyadh. The judge must first agree with people, then it reads 5% of the last day's answers. If fewer than 95% of the week's graded answers are supported, the last step turns red. To read more, start it by hand and change `share`.

## When a tool fails
Every tool, and the Order Tool behind the assistant, has 2 seconds. Reads get two tries inside that time, writes one. The agent never sees a crash, only a code:

| Code | Meaning | What the agent does |
|---|---|---|
| `invalid_input` | A field is missing, unknown or of the wrong kind | Corrects it |
| `not_found` | No such tool, product or segment | Asks the manager |
| `not_allowed` | A rule says no: stock, margin or a claim in the text | Changes the draft |
| `timeout` | No answer in 2 seconds | Tells the manager. Nothing was saved |
| `unavailable` | The tool is broken | Tells the manager. Nothing was saved |

## Code
| Package | Deployed alone? | Can it change anything? |
|---|---|---|
| `sanad/assistant/` | Yes | No |
| `sanad/campaigns/` | Yes | Saves drafts only; people approve. Words we can't stand behind are refused in code: guarantees, free gifts, wrong discounts or prices |
| `sanad/personalization/` | Yes | Segments, lists and models |
| `sanad/store/` | Yes | No |
| `sanad/quality/` | Runs in the pipeline | The registry |
| `sanad/shared/` | Used by all | - |

The services never import each other. They talk over HTTP.

| Layer | Job | May import |
|---|---|---|
| `domain/` | Business rules, abstract repositories and ports | `domain`, `shared` |
| `services/` | Service layer: one class per use case | `domain`, `shared` |
| `adapters/` | SQL, Kafka, Qdrant, ranking, tools | `domain`, `shared` |
| `api/` | `routes/`, `controllers/`, `schemas.py`, `views/` | Any layer; routes only call controllers |

`tests/test_architecture.py` fails the build when one of these rules is broken, or when a class uses the private part of another.

| Pattern | Where | Why |
|---|---|---|
| Ports and adapters | Abstract classes in `domain/ports.py` and `shared/llm/ports.py` | A new model or vendor is one new class, such as `HashEmbedder(Embedder)` |
| Repository | Abstract in `domain/repositories.py`, SQL in `adapters/persistence/` | Services never see SQL |
| Factory | `shared/llm/factory.py`, `adapters/ranking/factory.py` | Matching models from one setting |
| Gateway with circuit breaker | `shared/llm/gateway.py` | A sick host is left alone for a minute |
| Composition root | `bootstrap.py` in each service | The only file that connects everything |

## Develop without Docker
Needs Python 3.11 or newer. Data stays in memory.

```
python -m venv .venv
.venv\Scripts\activate
pip install -e . -r requirements-dev.txt
pytest
python -m sanad.quality.run
uvicorn --factory sanad.assistant.api.app:create_app
```

Set `SANAD_MODE=offline` to work without models. All settings are in `src/sanad/shared/config.py`.

## Limits
- All data is made up, including the shop history. The model scores say nothing about a real shop.
- Refund requests are designed but not built. Sanad explains the policy and offers a support agent.
- The demo shop has no real customer sign-in, and Airflow and MLflow have no password. Every port is open to this computer only.
- One copy of each service. Section C of the [architecture document](https://github.com/sv-medany/ai-architecture-portfolio/blob/main/capstone/architecture-document.pdf) covers scaling.
