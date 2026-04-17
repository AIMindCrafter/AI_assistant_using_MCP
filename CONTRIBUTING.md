# Contributing

Thanks for your interest in improving this project.

## Local setup
1. Install `uv`.
2. Run `uv sync`.
3. Copy `.env.example` to `.env` and fill required keys.

## Run locally
- CLI: `uv run python app.py`
- Web app: `uv run uvicorn server:app --host 0.0.0.0 --port 8000 --reload`

## Coding guidelines
- Keep changes focused and minimal.
- Avoid committing secrets or local environment files.
- Keep docs updated when behavior changes.

## Before opening PR
- Run: `uv run python -m py_compile app.py chat_service.py server.py`
- Ensure app starts and `/api/health` returns `{"status":"ok"}`.
