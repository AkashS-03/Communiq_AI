import os
os.environ.update(JWT_SECRET="t" * 40, DATABASE_URL="", AI_SERVICE_URL="", ENVIRONMENT="test")
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.ai import Analysis, get_ai
from app.main import app
from app.models import Base
from app.repositories import MemoryRepo, SqlRepo, get_repo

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

def upload(client, sid, headers):
    return client.post(f"/api/sessions/{sid}/audio", headers=headers,
                       files={"file": ("a.wav", b"data", "audio/wav")})

def test_flow_isolation_and_logout(client):
    a, b = auth(client), auth(client, "b@example.com")
    sid = client.post("/api/sessions", json={"title": "Pitch"}, headers=a).json()["id"]
    assert client.get(f"/api/sessions/{sid}", headers=b).status_code == 404
    assert upload(client, sid, a).status_code == 200
    assert upload(client, sid, a).status_code == 409
    assert client.get(f"/api/sessions/{sid}/feedback", headers=a).json()["is_mock"]
    assert client.get("/api/analytics/progress", headers=a).json()["average_score"] == 75
    assert client.post("/api/auth/logout", headers=a).status_code == 204
    assert client.get("/api/users/me", headers=a).status_code == 401

def test_bad_ai_response_allows_retry(client):
    class BadAI:
        def analyze(self, *args):
            return Analysis.model_validate({})
    a = auth(client)
    sid = client.post("/api/sessions", json={"title": "x"}, headers=a).json()["id"]
    app.dependency_overrides[get_ai] = lambda: BadAI()
    assert upload(client, sid, a).status_code == 502
    del app.dependency_overrides[get_ai]
    assert upload(client, sid, a).status_code == 200
