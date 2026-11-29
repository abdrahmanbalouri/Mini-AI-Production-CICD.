# c — Mini AI Agent API

![CI](https://github.com/abdrahmanbalouri/Mini-AI-Production-CICD./actions/workflows/ci.yml/badge.svg?branch=main)

A small AI agent REST API built with FastAPI. It answers questions with a local
Ollama model when Ollama is available, and falls back to simple local answers
when Ollama is not configured or unreachable.

The project is intentionally small: two Python files, one Dockerfile, one
Docker Compose file, and one GitHub Actions workflow.

## Features

- `GET /health` health check
- `POST /ask` question/answer endpoint
- Pydantic request validation
- Async Ollama calls with `httpx`
- Local fallback answers when Ollama is unavailable
- Logging and environment variables
- Unit and integration tests with pytest
- Code coverage with pytest-cov
- Linting and formatting with Ruff
- Docker image and Docker Compose setup
- GitHub Actions CI on every push and pull request

## Project structure

```text
.
├── main.py
├── test_main.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── .env.example
└── .github/
    └── workflows/
        └── ci.yml
```

- `main.py` — FastAPI app, Pydantic models, Ollama client, local fallback.
- `test_main.py` — 10 unit/integration tests.
- `requirements.txt` — pinned runtime and test dependencies.
- `Dockerfile` — Python 3.12 slim image, non-root user, Uvicorn.
- `docker-compose.yml` — API service, port, environment, healthcheck.
- `.github/workflows/ci.yml` — lint, format check, tests, coverage, Docker build
  and container smoke test.

## Requirements

- Python 3.12+
- Docker and Docker Compose (optional, for containers)
- Ollama (optional, for real model answers)

## Quick start

```bash
python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
uvicorn main:app --reload --env-file .env
```

Open:

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

If port `8000` is already in use:

```bash
uvicorn main:app --reload --port 8010 --env-file .env
```

Then use `http://127.0.0.1:8010` in the examples below.

## Environment variables

| Variable | Default | Used by | Description |
|---|---|---|---|
| `LOG_LEVEL` | `INFO` | API | Python logging level |
| `OLLAMA_URL` | empty | API | Ollama base URL. Empty means use local answers. |
| `OLLAMA_MODEL` | `llama3.2` | API | Ollama model name |
| `PORT` | `8000` | Compose | Host port mapped to container port `8000` |

`.env` is local and ignored by Git. `.env.example` is the committed template:

```bash
cp .env.example .env
```

Examples:

```env
# Use local fallback answers only
OLLAMA_URL=

# Use Ollama running on the same machine (direct Uvicorn)
OLLAMA_URL=http://127.0.0.1:11434

# Use host Ollama from Docker (Ollama must listen on 0.0.0.0)
OLLAMA_URL=http://host.docker.internal:11434
```

## API

### `GET /health`

```bash
curl http://127.0.0.1:8000/health
```

```json
{"status":"ok"}
```

### `POST /ask`

Request:

```json
{"question":"What is Python?"}
```

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"What is Python?"}'
```

Response:

```json
{"answer":"Python lougha sahla, w FastAPI framework sri3 l'API."}
```

The `question` field must be between 2 and 500 characters. Invalid input returns
`422 Unprocessable Entity`.

Example validation error:

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "question"],
      "msg": "String should have at least 2 characters",
      "input": "x",
      "ctx": {"min_length": 2}
    }
  ]
}
```

## How it works

1. Uvicorn receives the HTTP request.
2. FastAPI validates the JSON body with the Pydantic `AskRequest` model.
3. `ask()` logs the question.
4. If `OLLAMA_URL` is set, `ask_ollama()` sends an async `POST` request to:
   `POST {OLLAMA_URL}/api/generate`
   with `{"model": "...", "prompt": "...", "stream": false}`.
5. If Ollama returns an error, times out, or returns invalid data, the error is
   logged and `local_answer()` produces a fallback response.
6. FastAPI serializes the `AskResponse` model and returns JSON.

The Ollama call uses `httpx.AsyncClient` and `await`, so the server can handle
other requests while waiting for the model.

## Using your local Ollama

Check that Ollama is running and see the installed models:

```bash
ollama list
curl http://127.0.0.1:11434/api/tags
```

Set `.env`:

```env
OLLAMA_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2
```

Start the API:

```bash
source venv/bin/activate
uvicorn main:app --reload --env-file .env
```

Test:

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"Answer in one short sentence: what is FastAPI?"}'
```

If Ollama is unreachable, the API still returns `200` with a local answer and
logs a warning. Check the Uvicorn log to confirm whether Ollama was used:

```text
httpx: HTTP Request: POST http://127.0.0.1:11434/api/generate "HTTP/1.1 200 OK"
```

## Tests and coverage

Run all tests:

```bash
source venv/bin/activate
pytest -v
```

Run coverage:

```bash
pytest --cov=main --cov-report=term-missing --cov-fail-under=85
```

Current result:

```text
10 passed
main.py: 41 statements, 0 missed, 100% coverage
```

The tests cover:

- health endpoint
- local answer endpoint
- Pydantic validation
- all local answer branches
- the real `ask_ollama()` HTTP parsing path with `httpx.MockTransport`
- successful Ollama usage through `/ask`
- Ollama failure fallback

You may see a Starlette warning about `httpx2` in newer dependency versions.
It is a deprecation warning, not a test failure.

## Ruff

```bash
ruff check .
ruff format --check .
```

Fix formatting automatically:

```bash
ruff format .
```

## Docker

Build the image:

```bash
docker build -t c .
```

Run the container:

```bash
docker run -d --name c-api -p 8000:8000 c
```

Check it:

```bash
curl http://127.0.0.1:8000/health
docker logs c-api
```

Stop and remove it:

```bash
docker rm -f c-api
```

If port `8000` is busy:

```bash
docker run -d --name c-api -p 8010:8000 c
curl http://127.0.0.1:8010/health
```

The image runs as a non-root `appuser` and starts Uvicorn on `0.0.0.0:8000`.

## Docker Compose

Start the API:

```bash
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:8000/health
```

Follow logs:

```bash
docker compose logs -f api
```

Stop everything:

```bash
docker compose down
```

Change the host port:

```bash
PORT=8010 docker compose up -d --build
curl http://127.0.0.1:8010/health
```

### Ollama from Docker

Ollama usually listens only on `127.0.0.1:11434`. A container cannot reach the
host's `127.0.0.1`, so Compose will fall back to local answers unless Ollama is
made reachable.

Option 1 — recommended: run the API directly with Uvicorn (see above). This is
the simplest setup and does not expose Ollama to the network.

Option 2 — use Ollama from the container:

1. Make Ollama listen on all interfaces:

   ```bash
   sudo systemctl edit ollama
   ```

   Add:

   ```ini
   [Service]
   Environment="OLLAMA_HOST=0.0.0.0:11434"
   ```

   Then:

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl restart ollama
   ```

2. Set `.env`:

   ```env
   OLLAMA_URL=http://host.docker.internal:11434
   OLLAMA_MODEL=llama3.2
   ```

3. Start Compose:

   ```bash
   docker compose up -d --build
   docker compose logs -f api
   ```

The Compose file already contains:

```yaml
extra_hosts:
  - "host.docker.internal:host-gateway"
```

Security note: binding Ollama to `0.0.0.0` exposes it to your local network. Use
a firewall or keep the direct Uvicorn setup if you do not need container access.

## GitHub Actions CI

Workflow: `.github/workflows/ci.yml`

Triggers:

- every `push`
- every `pull_request`

The `test` job runs on `ubuntu-latest` and performs:

1. Checkout
2. Set up Python 3.12
3. Install dependencies
4. `ruff check .`
5. `ruff format --check .`
6. `pytest --cov=main --cov-report=term-missing --cov-fail-under=85`
7. `docker build -t c:ci .`
8. Run the container, call `/health`, then remove it

View runs here:

https://github.com/abdrahmanbalouri/Mini-AI-Production-CICD./actions

What happens on push:

1. GitHub receives the commit.
2. It matches the `on: push` trigger.
3. A runner starts the `test` job.
4. Every step runs in order.
5. A failed step fails the job; all steps passing marks the run successful.

The workflow is CI plus Docker build/smoke test. It does not deploy to a server.
A deployment job needs a target such as a VPS, cloud service, or Kubernetes
cluster.

## Production notes

Already included:

- Pinned dependencies
- Non-root Docker user
- Healthcheck in Docker Compose
- `restart: unless-stopped`
- Coverage threshold in CI
- Docker image smoke test in CI

Not included (out of scope for this small demo):

- Authentication / API keys
- HTTPS / reverse proxy
- Rate limiting
- Database
- Monitoring / metrics
- Real deployment

The Docker image installs the full `requirements.txt` for simplicity. For a
leaner production image, split runtime and development dependencies.

## Troubleshooting

| Problem | Fix |
|---|---|
| `address already in use` | Use `--port 8010` or `PORT=8010`. |
| `422` from `/ask` | The question must be 2–500 characters. |
| Ollama connection refused | Run `ollama list`, check `OLLAMA_URL`, and confirm `127.0.0.1:11434` is listening. |
| Compose returns local answers | A container cannot reach host `127.0.0.1`; see “Ollama from Docker”. |
| Ruff formatting fails | Run `ruff format .` then `ruff check .`. |
| `docker compose` command not found | Install Docker Compose v2 or use `docker-compose`. |
