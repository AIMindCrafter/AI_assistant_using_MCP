# Deployment Guide

## Option 1: Docker (recommended)

### Build and run
```bash
docker compose up --build
```

App URL: `http://localhost:8000`

### Required environment
Set values in `.env`:
- `OPENAI_API_KEY` or `GROQ_API_KEY`
- Optional: `MCP_MAX_STEPS`, `MCP_MEMORY_ENABLED`, `MCP_CONFIG_FILE`

## Option 2: GitHub + Cloud Platform

Use your GitHub repository with a container-based deployment target (for example Render, Railway, Fly.io, or Azure Container Apps).

### Runtime command
```bash
uv run uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000}
```

### Port
Expose port `8000`.

### Health check
Use: `GET /api/health`

## Security
- Do not commit `.env`.
- Rotate API keys if they were ever exposed.
- Prefer repository secrets in CI/CD settings.
