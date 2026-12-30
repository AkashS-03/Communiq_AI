# CommuniqAI

AI-powered English communication and interview practice platform.

CommuniqAI helps college students improve their English-speaking skills, practise placement interviews and build communication confidence using AI.

## Project Modules

- Frontend – React, TypeScript and Tailwind CSS
- Backend – Python and FastAPI
- AI/ML Engine – Speech recognition, NLP and LLM-based analysis
- Database – PostgreSQL
- Containerization – Docker and Docker Compose

## Backend

### Setup (Python 3.11+)

Create and activate a virtual environment:

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Configure environment variables:

```powershell
Copy-Item .env.example .env
```

Set the required values in `.env`, including `JWT_SECRET` and `DATABASE_URL` where applicable.

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Run tests:

```powershell
pytest
```

API documentation:

http://localhost:8000/docs

OpenAPI schema:

http://localhost:8000/openapi.json

## PostgreSQL

Configure `DATABASE_URL` in the backend environment.

Coordinate the database schema with the database developer before generating migrations.

Generate and apply migrations:

```powershell
alembic revision --autogenerate -m "initial"
alembic upgrade head
```

Commit generated migration files to the repository.

Without a configured PostgreSQL database, the backend may use its development in-memory storage. Data stored in memory is lost when the application restarts.

## Database Development

The database module provides a PostgreSQL schema, sample exercise data and a database-only Docker Compose service.

Start PostgreSQL from PowerShell:

```powershell
$env:POSTGRES_PASSWORD = Read-Host "Local PostgreSQL password"
docker compose up -d db
docker compose ps
```

PostgreSQL connection details:

- Local host: `localhost:5432`
- Docker Compose service: `db:5432`
- Persistent volume: `postgres_data`

Bootstrap SQL scripts are applied when the PostgreSQL volume is first initialized. They are not automatically reapplied to an existing volume.

See [Database Documentation](docs/database.md) for the ER diagram, schema decisions, constraints, indexes, seed data and integration status.

Do not commit database credentials or local `.env` files.

## AI/ML Engine

The AI/ML engine is implemented inside `ai_engine/`.

### Implemented capabilities

1. Speech-to-Text
2. Grammar Analysis
3. Vocabulary Analysis
4. Filler Word Detection
5. Speaking Fluency Analysis
6. AI Conversation Practice
7. Personalized Feedback

### Main integration interface

The AI engine provides the `CommunicationAnalysisPipeline` class.

Example:

```python
from ai_engine import CommunicationAnalysisPipeline

pipeline = CommunicationAnalysisPipeline()

result = pipeline.analyze_text(
    "I am interested in this position."
)

print(result.to_dict())
```

For audio analysis, the pipeline also provides:

- `analyze_audio_bytes()`
- `analyze_audio_file()`

Refer to `ai_engine/README.md` and `ai_engine/docs/INTEGRATION_CONTRACT.md` for implementation details and the expected response schema.

**Integration note:** The backend must connect its audio-analysis API to the AI pipeline. The final HTTP endpoint and response schema should be agreed upon by the backend and AI/ML developers before integration.

## Frontend Contract

The backend API contract should be followed by the frontend developer.

Protected routes require:

```http
Authorization: Bearer <access_token>
```

The following routes are documented by the backend:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register user |
| POST | `/api/auth/login` | User login |
| POST | `/api/auth/logout` | User logout |
| GET | `/api/users/me` | Get current user |
| POST | `/api/sessions` | Create practice session |
| GET | `/api/sessions` | List sessions |
| GET | `/api/sessions/{id}` | Get session details |
| POST | `/api/sessions/{id}/audio` | Upload audio |
| GET | `/api/sessions/{id}/feedback` | Get feedback |
| GET | `/api/analytics/progress` | Get progress analytics |

Refer to the backend implementation and API documentation for request and response details.

## Docker

Docker Compose currently provides the PostgreSQL database service.

Start the database:

```powershell
docker compose up -d db
```

Check running containers:

```powershell
docker compose ps
```

Stop the services:

```powershell
docker compose down
```

The full frontend and backend container configuration will be added as the application integration progresses.

## Before Production

The following improvements should be addressed before production deployment:

- Add login rate limiting.
- Configure request and audio upload size limits.
- Clean up expired revoked tokens.
- Recover sessions stuck in processing.
- Add a background job queue if AI analysis is slow.
- Configure production database credentials securely.
- Complete end-to-end frontend, backend and AI/ML integration.
- Configure Docker deployment for all application services.

## Team Development

The project uses separate Git branches for independent development.

- `main` – integrated project code
- `frontend` – frontend development
- `feature/backend` – backend development
- `feature/ai-engine` – AI/ML development
- `feature/database-devops` – database and DevOps development

Developers should work on their assigned branches, test their changes and coordinate before integration into `main`.

## Project Repository

GitHub: https://github.com/AkashS-03/Communiq_AI