# syntax=docker/dockerfile:1
FROM python:3.12-slim

ARG INSTALL_WHISPER=false

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# System audio libraries needed to decode browser audio (.webm/.m4a/.ogg/.mp3)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/app

COPY requirements.txt ./
RUN pip install --upgrade pip \
    && pip install -r requirements.txt \
    && if [ "${INSTALL_WHISPER}" = "true" ]; then pip install "faster-whisper>=1.1.0"; fi

COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
COPY ai_engine ./ai_engine
COPY tests ./tests
COPY docker/backend_entrypoint.py ./docker/backend_entrypoint.py

# Create non-root runtime user and writable cache dir (for optional Whisper weights)
RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /home/appuser/.cache \
    && chown -R appuser:appuser /srv/app /home/appuser

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=10 \
    CMD python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"

CMD ["python", "/srv/app/docker/backend_entrypoint.py"]

