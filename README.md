# CommuniqAI Backend

## Setup (Python 3.11+)
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env        # then set JWT_SECRET
    uvicorn app.main:app --reload
    pytest

API docs: http://localhost:8000/docs (schema: /openapi.json)

## PostgreSQL
Set DATABASE_URL, agree the schema (app/models.py) with the database developer, then once:

    alembic revision --autogenerate -m "initial"
    alembic upgrade head

Commit the generated file. Without DATABASE_URL, data lives in memory (single worker, lost on restart).

## Frontend contract
Send `Authorization: Bearer <access_token>` on all routes except register and login.

| Route | Request | Success |
|---|---|---|
| POST /api/auth/register | {email, name, password (8-128)} | 201 user |
| POST /api/auth/login | {email, password} | {access_token, token_type} |
| POST /api/auth/logout | - | 204 |
| GET /api/users/me | - | {id, email, name, created_at} |
| POST /api/sessions | {title} | 201 {id, title, status, created_at} |
| GET /api/sessions?limit&offset | - | session list, newest first |
| GET /api/sessions/{id} | - | session |
| POST /api/sessions/{id}/audio | multipart field `file` | feedback |
| GET /api/sessions/{id}/feedback | - | feedback |
| GET /api/analytics/progress | - | {total_sessions, completed_sessions, average_score, trend[]} |

Status: created, processing, completed, failed (failed can be retried).

## AI/ML contract
The AI service exposes `POST /analyze` (multipart field `audio`) and returns:

    {"transcript": "...", "overall_score": 0-100, "fluency_score": 0-100,
     "pace_wpm": 130, "filler_word_count": 3, "suggestions": ["..."]}

## Before production
Add login rate limiting, a request size limit at the proxy, cleanup of expired revoked tokens,
recovery for sessions stuck in "processing", and a job queue if analysis is slow.
Audio is analyzed but not stored.
