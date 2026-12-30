import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from .api.routes import router
from .config import get_settings
from .repositories import session_factory

app = FastAPI(title="CommuniqAI API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(router)


@app.get("/health", tags=["health"])
def health():
    """Lightweight liveness/readiness endpoint verifying database connectivity when configured."""
    if not get_settings().database_url:
        return {"status": "ok", "database": "in_memory"}
    try:
        with session_factory()() as db:
            db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception:
        logging.error("Healthcheck database connectivity failed", exc_info=True)
        return JSONResponse(
            {"status": "unavailable", "database": "disconnected"},
            status_code=503,
        )


@app.exception_handler(SQLAlchemyError)
def database_error(request, exc):
    logging.error("Database error", exc_info=exc)
    return JSONResponse({"detail": "Database unavailable"}, status_code=503)
