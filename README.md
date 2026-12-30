# CommuniqAI

AI-powered English communication coach and placement interview practice platform built for college students.

## Project Modules & Stack

- **Frontend:** React 18, TypeScript, Tailwind CSS v4, Vite 6 (served via Nginx in Docker)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Alembic
- **AI/ML Engine:** In-process Python `ai_engine/` (speech-to-text, grammar, vocabulary, fluency, conversation, personalized feedback)
- **Database:** PostgreSQL 16 (with `MemoryRepo` fallback for local dev when `DATABASE_URL` is unset)
- **Containerization:** Docker & Docker Compose

## Architecture (Docker)

- Browser opens the **frontend** container at `http://localhost:5173`.
- Frontend builds with `VITE_API_BASE_URL=/api`; **Nginx** proxies `/api/*` to `http://backend:8000/api/*` over the internal Docker network (`client_max_body_size 25m`, `proxy_read_timeout 120s`).
- **FastAPI** integrates `ai_engine/` in-process using `Dockerfile` (controlled by `AI_MODE`) and connects to **PostgreSQL 16** (`db:5432`) with safe credential encoding via SQLAlchemy `URL.create()`.
- Persistent volumes: `postgres_data` (database files) and `whisper_cache` (optional Whisper weights).

*(Note: `Dockerfile.backend` from the earlier DevOps branch is preserved for reference; `docker-compose.yml` uses the integrated root `Dockerfile` which includes `ai_engine/`, `migrations/`, `tests/`, and `ffmpeg`.)*

---

## Docker Development (Windows PowerShell)

### 1. Create `.env` (never commit `.env`)

```powershell
Copy-Item .env.example .env
# Generate a strong JWT_SECRET (minimum 32 characters):
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `.env` and set **required** values:
- `POSTGRES_PASSWORD` (special characters are safely encoded by `backend_entrypoint.py`)
- `JWT_SECRET` (paste the generated secret)

### 2. Validate, build, and start all services

```powershell
docker compose config
docker compose up --build -d
docker compose ps
```

- Frontend UI: http://localhost:5173
- Backend Health: http://localhost:8000/health
- Backend API Docs: http://localhost:8000/docs
- OpenAPI Schema: http://localhost:8000/openapi.json
- PostgreSQL from host: `localhost:5432` (Compose services use `db:5432`)

### 3. Logs & shutdown (preserves database volume)

```powershell
docker compose logs -f
docker compose logs -f backend
docker compose down
```

> **Never** run `docker compose down -v` unless you intentionally want to wipe your local database volume and lose stored data.

---

## Local Development Without Docker (Windows PowerShell)

### Backend

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Set JWT_SECRET; leave DATABASE_URL unset for in-memory MemoryRepo,
# or point DATABASE_URL at your PostgreSQL instance.
uvicorn app.main:app --reload
```

### Frontend

```powershell
cd frontend
Copy-Item .env.example .env
# For live backend: VITE_API_BASE_URL=http://localhost:8000/api, VITE_USE_MOCK_API=false
# For independent UI fixtures: keep VITE_USE_MOCK_API=true
npm.cmd ci
npm.cmd run dev
```

*(Use `npm.cmd` on Windows if PowerShell execution policy blocks `npm.ps1`.)*

---

## AI Modes: Real vs Mock

| `AI_MODE` | Behavior |
| :--- | :--- |
| **`local`** *(Compose default)* | Runs `ai_engine.CommunicationAnalysisPipeline` in-process inside `backend`. **Never silently falls back to mock results.** |
| **`http`** | Calls external AI service at `AI_SERVICE_URL`. |
| **`mock`** | Explicit development/testing adapter (`is_mock: true`). Forbidden when `ENVIRONMENT=production`. |
| **`auto`** | Uses `http` if `AI_SERVICE_URL` is set, otherwise `local`. |

### `INSTALL_WHISPER=false` (Default)

The initial Docker build keeps `INSTALL_WHISPER=false` for fast builds:
- Text-based analysis (grammar, vocabulary, text fluency, conversation text turns, feedback) works immediately in `AI_MODE=local`.
- **Real audio transcription requires either:**
  1. Rebuilding with `INSTALL_WHISPER=true`:
     ```powershell
     docker compose build --build-arg INSTALL_WHISPER=true backend
     docker compose up -d backend
     ```
  2. **Or** setting `STT_PROVIDER=openai` (`OPENAI_API_KEY`) or `STT_PROVIDER=deepgram` (`DEEPGRAM_API_KEY`) in `.env`.
- Without either option, audio uploads honestly return **`503 Service Unavailable`**.

### AI/ML Direct Python Interface

```python
from ai_engine import CommunicationAnalysisPipeline

pipeline = CommunicationAnalysisPipeline()
result = pipeline.analyze_text("I am interested in this position.")
print(result.to_dict())
```

See [ai_engine/README.md](ai_engine/README.md) and [ai_engine/docs/INTEGRATION_CONTRACT.md](ai_engine/docs/INTEGRATION_CONTRACT.md) for full details.

---

## API Endpoints

Protected routes require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| GET | `/health` | Backend liveness & DB connectivity check |
| POST | `/api/auth/register` | Register user |
| POST | `/api/auth/login` | User login |
| POST | `/api/auth/logout` | Revoke current token |
| GET / PATCH | `/api/users/me` | Get or update current user name |
| POST | `/api/users/me/password` | Change password & revoke current token |
| POST / GET | `/api/sessions` | Create or list practice sessions |
| GET | `/api/sessions/{session_id}` | Get session details |
| POST | `/api/sessions/{session_id}/audio` | Upload audio (`file` multipart field) |
| GET | `/api/sessions/{session_id}/feedback` | Get session feedback |
| GET | `/api/analytics/progress` | Legacy progress summary |
| GET | `/api/dashboard/summary` | Dashboard KPIs & trend series |
| GET | `/api/analytics/summary?range=` | Range-filtered analytics (`7d\|30d\|90d\|all`) |
| GET | `/api/conversations/topics` | List conversation scenarios |
| POST | `/api/conversations` | Start AI conversation session |
| POST | `/api/conversations/{session_id}/turns/text` | Submit conversation text turn |
| POST | `/api/conversations/{session_id}/turns/audio` | Submit conversation audio turn (`audio` field) |
| POST | `/api/conversations/{session_id}/complete` | Finalize conversation & generate report |
| POST | `/api/interviews` | Start mock interview session |
| POST | `/api/interviews/{session_id}/questions/{question_id}/audio` | Submit interview audio answer (`audio` field) |
| POST | `/api/interviews/{session_id}/complete` | Finalize interview & generate report |
| GET | `/api/feedback/sessions` | List completed session summaries |
| GET | `/api/feedback/reports/{session_id}` | Get full feedback report |

See [docs/database.md](docs/database.md) for schema/migration documentation and [docs/integration_gaps.md](docs/integration_gaps.md) for deferred features.

---

## Testing

```powershell
# Inside backend container
docker compose exec backend pytest tests/test_api.py tests/test_database.py tests/test_contract_parity.py
docker compose exec backend python -m unittest discover -s ai_engine/tests -v

# Local without Docker
.venv\Scripts\python.exe -m pytest tests/test_api.py tests/test_database.py tests/test_contract_parity.py -v
.venv\Scripts\python.exe -m unittest discover -s ai_engine/tests -v
```

---

## Before Production

- Add login rate limiting.
- Add durable object storage for recorded audio playback across reloads.
- Clean up expired rows from `revoked_tokens`.
- Add multi-device token invalidation on password change (`token_version` / `password_changed_at`).
- Recover sessions stuck in `processing` and offload slow STT/LLM jobs to a background queue.
- Configure production PostgreSQL credentials, TLS termination, and real STT/LLM provider keys.

## Team Development

- `main` – integrated project code
- `frontend` – frontend development
- `feature/backend` – backend development
- `feature/ai-engine` – AI/ML development
- `feature/database-devops` – database and DevOps development

GitHub: https://github.com/AkashS-03/Communiq_AI
