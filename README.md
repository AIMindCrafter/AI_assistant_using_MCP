# AI_assistant_using_MCP


<img width="1830" height="961" alt="project1 " src="https://github.com/user-attachments/assets/3e5672b5-f7e0-4235-8077-d06ffc0acfa9" />


# MCP Chatbot (FastAPI + MCP Tools)

A production-ready chatbot starter that combines:
- FastAPI backend
- Browser-based MCP tools (Playwright)
- Airbnb MCP integration
- Optional LLM providers (OpenAI or Groq)
- Web UI + CLI mode

## Features

- Chat API endpoint for frontend clients
- Modern responsive frontend UI
- CLI chat mode for local testing
- Dockerized deployment path
- GitHub Actions CI for compile checks
- Retry/fallback handling for common MCP/LLM failures

## Project Structure

- `server.py`: FastAPI app and HTTP routes
- `chat_service.py`: chatbot orchestration and tool/LLM logic
- `app.py`: CLI chat runner
- `frontend/`: web UI assets
- `mcp.json`: MCP server configuration
- `Dockerfile` + `docker-compose.yml`: container deployment

## Prerequisites

- Python 3.11+
- `uv` package manager
- Node.js + npm (required by MCP servers started through `npx`)

## Quickstart

1. Install dependencies:

```bash
uv sync
```

2. Create environment file:

```bash
cp .env.example .env
```

3. Set at least one model API key in `.env`:

```bash
OPENAI_API_KEY=...
# or
GROQ_API_KEY=...
```

4. Run web app:

```bash
uv run uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

Open `http://localhost:8000`.

## CLI Mode

```bash
uv run python app.py
```

## API Endpoints

- `GET /api/health`: service health
- `POST /api/chat`: chatbot response
- `POST /api/clear`: clear conversation memory

Example request:

```json
{
	"message": "Find 3 entire homes in San Diego for 2 adults from 2026-06-20 to 2026-06-24"
}
```

## Deployment

### Docker

```bash
docker compose up --build
```

### Cloud (GitHub-based)

Use a container deployment target (Render, Railway, Fly.io, Azure Container Apps, etc.).

- Build from repository Dockerfile
- Expose port `8000`
- Set environment variables from `.env.example`
- Health check: `GET /api/health`

See full guide in `DEPLOYMENT.md`.

## CI

GitHub Actions workflow is available at `.github/workflows/ci.yml`.

It performs:
- Dependency sync
- Python compile checks

## Security Notes

- `.env` is gitignored; never commit secrets.
- If keys were exposed during development logs, rotate them immediately.

## Contributing

Please read `CONTRIBUTING.md` before opening a pull request.

