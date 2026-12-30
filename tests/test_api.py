import io
import math
import os
import struct
import wave

os.environ.update(
    JWT_SECRET="t" * 40,
    DATABASE_URL="",
    AI_MODE="mock",
    AI_SERVICE_URL="",
    ENVIRONMENT="test",
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from ai_engine.config import AIEngineConfig, GrammarConfig
from ai_engine.exceptions import ConfigurationError, ProviderUnavailableError
from ai_engine.schemas import WordTimestamp
from ai_engine.services.speech_to_text import MockSTTProvider
from app.ai import Analysis, HttpAI, LocalPipelineAI, MockAI, get_ai
from app.config import Settings, get_settings
from app.main import app
from app.models import Base
from app.repositories import MemoryRepo, SqlRepo, get_repo


def _make_wav_bytes(duration_seconds: float = 2.0, sample_rate: int = 16000, amplitude: int = 8000) -> bytes:
    buf = io.BytesIO()
    frame_count = int(duration_seconds * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(frame_count):
            sample = int(amplitude * math.sin(2 * math.pi * 440 * i / sample_rate))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


@pytest.fixture(params=["memory", "sql"])
def client(request):
    if request.param == "memory":
        repo = MemoryRepo()
    else:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(engine)
        repo = SqlRepo(Session(engine, expire_on_commit=False))
    app.dependency_overrides[get_repo] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()


def auth(client, email="a@example.com"):
    body = {"email": email, "name": "A", "password": "password123"}
    assert client.post("/api/auth/register", json=body).status_code == 201
    assert client.post("/api/auth/register", json=body).status_code == 409
    token = client.post("/api/auth/login", json=body).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def upload(client, sid, headers, content=b"data", filename="a.wav", content_type="audio/wav"):
    return client.post(
        f"/api/sessions/{sid}/audio",
        headers=headers,
        files={"file": (filename, content, content_type)},
    )


def test_flow_isolation_and_logout(client):
    a, b = auth(client), auth(client, "b@example.com")
    sid = client.post("/api/sessions", json={"title": "Pitch"}, headers=a).json()["id"]
    assert client.get(f"/api/sessions/{sid}", headers=b).status_code == 404
    assert upload(client, sid, a).status_code == 200
    assert upload(client, sid, a).status_code == 409
    assert client.get(f"/api/sessions/{sid}/feedback", headers=a).json()["is_mock"] is True
    assert client.get("/api/analytics/progress", headers=a).json()["average_score"] == 75
    assert client.post("/api/auth/logout", headers=a).status_code == 204
    assert client.get("/api/users/me", headers=a).status_code == 401


def test_bad_ai_response_allows_retry(client):
    class BadAI:
        def analyze(self, *args, **kwargs):
            return Analysis.model_validate({})

    a = auth(client)
    sid = client.post("/api/sessions", json={"title": "x"}, headers=a).json()["id"]
    app.dependency_overrides[get_ai] = lambda: BadAI()
    assert upload(client, sid, a).status_code == 502
    assert client.get(f"/api/sessions/{sid}", headers=a).json()["status"] == "failed"
    del app.dependency_overrides[get_ai]
    assert upload(client, sid, a).status_code == 200


def test_local_pipeline_ai_maps_all_fields_and_marks_mock_stt(client):
    transcript = "Um I didn't went to the meeting because I did a lot of stuff."
    words = [
        WordTimestamp(word=w, start=i * 0.4, end=i * 0.4 + 0.3)
        for i, w in enumerate(transcript.split())
    ]
    local_ai = LocalPipelineAI(
        config=AIEngineConfig(grammar=GrammarConfig(backend="rule_based")),
        stt_provider=MockSTTProvider(transcript=transcript, words=words),
    )
    a = auth(client)
    sid = client.post("/api/sessions", json={"title": "HR Practice"}, headers=a).json()["id"]
    app.dependency_overrides[get_ai] = lambda: local_ai
    resp = upload(client, sid, a, content=_make_wav_bytes(5.5), filename="answer.wav")
    assert resp.status_code == 200
    body = resp.json()
    assert body["transcript"] == transcript
    # MockSTTProvider was used, so is_mock must accurately remain True
    assert body["is_mock"] is True
    assert body["provider"] == "mock"
    assert body["grammar_score"] is not None
    assert body["vocabulary_score"] is not None
    assert body["fluency_score"] is not None
    assert body["pace_wpm"] is not None
    assert body["filler_word_count"] >= 1
    assert body["feedback"]
    assert len(body["corrections"]) >= 1
    assert len(body["recommended_exercises"]) >= 1
    assert body["data_completeness"] == "full"
    assert body["details"]["transcription_details"]["provider"] == "mock"


def test_local_pipeline_nullable_metrics_on_silent_and_text_only():
    local_ai = LocalPipelineAI(
        config=AIEngineConfig(grammar=GrammarConfig(backend="rule_based")),
        stt_provider=MockSTTProvider(transcript=""),
    )
    silent_res = local_ai.analyze(_make_wav_bytes(1.0, amplitude=0), "audio/wav", filename="silent.wav")
    assert silent_res.is_empty is True
    assert silent_res.fluency_score is None
    assert silent_res.pace_wpm is None
    assert silent_res.is_mock is True

    text_res = local_ai.analyze_text("I am genuinely interested in this engineering role.")
    assert text_res.is_mock is False
    assert text_res.provider == "text_pipeline"
    assert text_res.pace_wpm is None
    assert text_res.data_completeness == "text_only"
    assert text_res.grammar_score == 100.0


def test_corrupt_audio_returns_400_and_marks_session_failed(client):
    local_ai = LocalPipelineAI(
        config=AIEngineConfig(grammar=GrammarConfig(backend="rule_based")),
        stt_provider=MockSTTProvider(transcript="I am ready."),
    )
    a = auth(client)
    sid = client.post("/api/sessions", json={"title": "Retry"}, headers=a).json()["id"]
    app.dependency_overrides[get_ai] = lambda: local_ai

    bad_resp = upload(client, sid, a, content=b"not-a-valid-wav", filename="bad.wav")
    assert bad_resp.status_code == 400
    assert client.get(f"/api/sessions/{sid}", headers=a).json()["status"] == "failed"

    retry_resp = upload(client, sid, a, content=_make_wav_bytes(1.0), filename="good.wav")
    assert retry_resp.status_code == 200
    assert client.get(f"/api/sessions/{sid}", headers=a).json()["status"] == "completed"


def test_provider_unavailable_returns_503_and_allows_retry(client):
    class UnavailableAI:
        def analyze(self, *args, **kwargs):
            raise ProviderUnavailableError("faster-whisper is not installed.")

    a = auth(client)
    sid = client.post("/api/sessions", json={"title": "Unavailable"}, headers=a).json()["id"]
    app.dependency_overrides[get_ai] = lambda: UnavailableAI()
    resp = upload(client, sid, a)
    assert resp.status_code == 503
    assert client.get(f"/api/sessions/{sid}", headers=a).json()["status"] == "failed"

    del app.dependency_overrides[get_ai]
    assert upload(client, sid, a).status_code == 200


def test_configuration_error_returns_500_without_leaking_details(client):
    class MisconfiguredAI:
        def analyze(self, *args, **kwargs):
            raise ConfigurationError("OPENAI_API_KEY missing: sk-internal")

    a = auth(client)
    sid = client.post("/api/sessions", json={"title": "Config"}, headers=a).json()["id"]
    app.dependency_overrides[get_ai] = lambda: MisconfiguredAI()
    resp = upload(client, sid, a)
    assert resp.status_code == 500
    assert resp.json()["detail"] == "AI service is misconfigured"
    assert client.get(f"/api/sessions/{sid}", headers=a).json()["status"] == "failed"


def test_get_ai_mode_selection_and_production_validation(monkeypatch):
    # Production accepts local in-process AI with DATABASE_URL set
    prod_local = Settings(
        environment="production",
        jwt_secret="s" * 40,
        database_url="postgresql+psycopg://u:p@localhost:5432/communiqai",
        ai_mode="local",
    )
    assert prod_local.ai_mode == "local"

    # Production forbids mock mode
    with pytest.raises(ValueError, match="AI_MODE=mock"):
        Settings(
            environment="production",
            jwt_secret="s" * 40,
            database_url="postgresql+psycopg://u:p@localhost:5432/communiqai",
            ai_mode="mock",
        )

    # HTTP mode requires AI_SERVICE_URL
    with pytest.raises(ValueError, match="AI_SERVICE_URL"):
        Settings(environment="development", jwt_secret="s" * 40, ai_mode="http", ai_service_url=None)

    # Factory mode selection
    monkeypatch.setenv("JWT_SECRET", "s" * 40)
    monkeypatch.setenv("ENVIRONMENT", "development")

    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.delenv("AI_SERVICE_URL", raising=False)
    get_settings.cache_clear()
    assert isinstance(get_ai(), MockAI)

    monkeypatch.setenv("AI_MODE", "local")
    get_settings.cache_clear()
    assert isinstance(get_ai(), LocalPipelineAI)

    monkeypatch.setenv("AI_MODE", "auto")
    monkeypatch.setenv("AI_SERVICE_URL", "http://ai:8001")
    get_settings.cache_clear()
    assert isinstance(get_ai(), HttpAI)

    monkeypatch.delenv("AI_SERVICE_URL", raising=False)
    get_settings.cache_clear()
    assert isinstance(get_ai(), LocalPipelineAI)
    get_settings.cache_clear()


# ---------------------------------------------------------------------------
# Phase 4 – Profile, Password, Conversation, Interview, Feedback & Analytics
# ---------------------------------------------------------------------------


def test_cors_allows_patch_preflight(client):
    resp = client.options(
        "/api/users/me",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )
    assert resp.status_code == 200
    assert "PATCH" in resp.headers.get("access-control-allow-methods", "")


def test_profile_update_and_password_change_revokes_token(client):
    a = auth(client, "profile@example.com")
    # Update display name
    upd = client.patch("/api/users/me", json={"name": "Updated Name"}, headers=a)
    assert upd.status_code == 200
    assert upd.json()["name"] == "Updated Name"
    assert "password_hash" not in upd.json()

    # Wrong current password rejected
    bad = client.post(
        "/api/users/me/password",
        json={"currentPassword": "wrongpassword", "newPassword": "newpassword123"},
        headers=a,
    )
    assert bad.status_code == 401

    # Same password rejected
    same = client.post(
        "/api/users/me/password",
        json={"currentPassword": "password123", "newPassword": "password123"},
        headers=a,
    )
    assert same.status_code == 400

    # Valid password change succeeds and revokes current token
    ok = client.post(
        "/api/users/me/password",
        json={"currentPassword": "password123", "newPassword": "newpassword123"},
        headers=a,
    )
    assert ok.status_code == 200
    assert ok.json()["success"] is True
    assert ok.json()["reauthRequired"] is True
    assert client.get("/api/users/me", headers=a).status_code == 401

    # Old password fails, new password logs in
    assert client.post("/api/auth/login", json={"email": "profile@example.com", "password": "password123"}).status_code == 401
    new_login = client.post("/api/auth/login", json={"email": "profile@example.com", "password": "newpassword123"})
    assert new_login.status_code == 200


def test_conversation_lifecycle_ownership_and_validation(client):
    a, b = auth(client, "conv_a@example.com"), auth(client, "conv_b@example.com")
    topics_resp = client.get("/api/conversations/topics", headers=a)
    assert topics_resp.status_code == 200
    topics = topics_resp.json()
    assert len(topics) >= 1

    # Unknown topic -> 404
    assert client.post("/api/conversations", json={"topicId": "nonexistent", "difficulty": "beginner"}, headers=a).status_code == 404

    start = client.post(
        "/api/conversations",
        json={"topicId": topics[0]["id"], "difficulty": "intermediate"},
        headers=a,
    )
    assert start.status_code == 201
    sid = start.json()["id"]

    # Another user cannot access or mutate this conversation
    assert client.post(f"/api/conversations/{sid}/turns/text", json={"text": "Hi"}, headers=b).status_code == 404
    assert client.post(f"/api/conversations/{sid}/complete", headers=b).status_code == 404

    # Cannot complete before submitting any user turn
    assert client.post(f"/api/conversations/{sid}/complete", headers=a).status_code == 400

    # Valid text turn
    turn = client.post(
        f"/api/conversations/{sid}/turns/text",
        json={"text": "I completed the authentication API and wrote unit tests."},
        headers=a,
    )
    assert turn.status_code == 200
    assert turn.json()["userTurn"]["role"] == "user"
    assert turn.json()["assistantTurn"]["role"] == "assistant"

    # Valid audio turn using multipart field "audio" and honest mock STT
    transcript = "I collaborated with my team to optimize our PostgreSQL queries."
    words = [WordTimestamp(word=w, start=i * 0.4, end=i * 0.4 + 0.3) for i, w in enumerate(transcript.split())]
    local_ai = LocalPipelineAI(
        config=AIEngineConfig(grammar=GrammarConfig(backend="rule_based")),
        stt_provider=MockSTTProvider(transcript=transcript, words=words),
    )
    app.dependency_overrides[get_ai] = lambda: local_ai
    audio_turn = client.post(
        f"/api/conversations/{sid}/turns/audio",
        headers=a,
        data={"durationSeconds": "5"},
        files={"audio": ("turn.wav", _make_wav_bytes(2.0), "audio/wav")},
    )
    assert audio_turn.status_code == 200
    assert audio_turn.json()["userTurn"]["transcript"] == transcript

    # Complete generates persisted FeedbackReport
    complete = client.post(f"/api/conversations/{sid}/complete", headers=a)
    assert complete.status_code == 200
    report = complete.json()
    assert report["sessionId"] == sid
    assert report["category"] == "conversation"
    assert report["scores"]["overall"] is not None
    # Cannot complete twice
    assert client.post(f"/api/conversations/{sid}/complete", headers=a).status_code == 409
    assert client.post(f"/api/conversations/{sid}/turns/text", json={"text": "Extra"}, headers=a).status_code == 409

    # Feedback list & report endpoints work and enforce ownership
    assert any(s["id"] == sid for s in client.get("/api/feedback/sessions", headers=a).json())
    assert client.get(f"/api/feedback/reports/{sid}", headers=a).status_code == 200
    assert client.get(f"/api/feedback/reports/{sid}", headers=b).status_code == 404


def test_interview_duplicate_answer_guard_and_completion(client):
    a, b = auth(client, "int_a@example.com"), auth(client, "int_b@example.com")
    start = client.post(
        "/api/interviews",
        json={"roleTitle": "Backend Engineer", "interviewType": "technical", "difficulty": "intermediate", "questionCount": 2},
        headers=a,
    )
    assert start.status_code == 201
    sess = start.json()
    sid = sess["id"]
    qid = sess["questions"][0]["id"]

    # Cannot complete empty interview
    assert client.post(f"/api/interviews/{sid}/complete", headers=a).status_code == 400
    # Unknown question -> 404
    assert client.post(
        f"/api/interviews/{sid}/questions/q-999/audio",
        headers=a,
        files={"audio": ("ans.wav", _make_wav_bytes(1.0), "audio/wav")},
    ).status_code == 404
    # Cross-user access blocked
    assert client.post(
        f"/api/interviews/{sid}/questions/{qid}/audio",
        headers=b,
        files={"audio": ("ans.wav", _make_wav_bytes(1.0), "audio/wav")},
    ).status_code == 404

    transcript = "I designed a modular REST API using FastAPI and PostgreSQL."
    local_ai = LocalPipelineAI(
        config=AIEngineConfig(grammar=GrammarConfig(backend="rule_based")),
        stt_provider=MockSTTProvider(transcript=transcript),
    )
    app.dependency_overrides[get_ai] = lambda: local_ai
    first = client.post(
        f"/api/interviews/{sid}/questions/{qid}/audio",
        headers=a,
        data={"durationSeconds": "10"},
        files={"audio": ("ans.wav", _make_wav_bytes(2.0), "audio/wav")},
    )
    assert first.status_code == 200
    assert first.json()["questionId"] == qid

    # Duplicate submission rejected with 409
    dup = client.post(
        f"/api/interviews/{sid}/questions/{qid}/audio",
        headers=a,
        files={"audio": ("ans.wav", _make_wav_bytes(2.0), "audio/wav")},
    )
    assert dup.status_code == 409

    # Complete interview succeeds
    complete = client.post(f"/api/interviews/{sid}/complete", headers=a)
    assert complete.status_code == 200
    assert complete.json()["category"] == "interview"
    assert complete.json()["isMock"] is True


def test_dashboard_and_analytics_return_null_instead_of_fake_zeros(client):
    a = auth(client, "empty@example.com")
    dash = client.get("/api/dashboard/summary", headers=a)
    assert dash.status_code == 200
    dash_body = dash.json()
    assert dash_body["totalSessions"] == 0
    assert dash_body["averageScore"] is None
    assert dash_body["grammarScore"] is None
    assert dash_body["scoreDeltaPercent"] is None

    analytics = client.get("/api/analytics/summary?range=30d", headers=a)
    assert analytics.status_code == 200
    an_body = analytics.json()
    assert an_body["totalSessions"] == 0
    assert an_body["averageWpm"] is None
    assert an_body["fillerWordRate"] is None
    assert an_body["averageScore"] is None

