# Sanad (سند): proof of concept

Sanad helps a fictional Saudi online store. This repository holds the code. Watch the [demo video](https://github.com/sv-medany/ai-architecture-portfolio/raw/main/capstone/demo-video.mp4) (4:57). The architecture document, slides and diagrams live in **[ai-architecture-portfolio](https://github.com/sv-medany/ai-architecture-portfolio)**.

| Service | For | What it does |
|---|---|---|
| Customer assistant | Customers | Answers policy questions and shows order status, in Arabic and English |
| Campaign agent | Category managers | Builds a campaign over several turns; people approve it |
| Personalization | The shop | Groups customers every night and chooses products for each one |
| Demo shop | Everyone | Shows the result of the other three |

## See it run
You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) and [Ollama](https://ollama.com/download).

```
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
ollama pull gemma3:4b
cd poc
powershell -ExecutionPolicy Bypass -File demo.ps1 up
powershell -ExecutionPolicy Bypass -File demo.ps1 play
```

No graphics card? Add `-Offline` to the `up` command. Simple stand-ins then replace the models.

- [poc/README.md](poc/README.md): how the code is organized, and every command
- [poc/demo/README.md](poc/demo/README.md): what the demo shows and which tests prove it
