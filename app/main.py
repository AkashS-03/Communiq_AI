import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from .api.routes import router
from .config import get_settings

app = FastAPI(title="CommuniqAI API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins,
                   allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
app.include_router(router)

@app.exception_handler(SQLAlchemyError)
def database_error(request, exc):
    logging.error("Database error", exc_info=exc)
    return JSONResponse({"detail": "Database unavailable"}, status_code=503)
