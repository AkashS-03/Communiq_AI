import logging
from datetime import datetime, timezone
from fastapi import HTTPException
from .models import Feedback, PracticeSession, RevokedToken, User, new_id, now
from .repositories import Duplicate
from .security import DUMMY_HASH, create_token, hasher

log = logging.getLogger(__name__)

def register(repo, data):
    user = User(id=new_id(), email=data.email.lower(), name=data.name,
                password_hash=hasher.hash(data.password), created_at=now())
    try:
        return repo.add(user)
    except Duplicate:
        raise HTTPException(409, "Email already registered")

def login(repo, data):
    user = repo.find_user(data.email.lower())
    valid = hasher.verify(data.password, user.password_hash if user else DUMMY_HASH)
    if not (user and valid):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": create_token(user.id)}

def logout(repo, claims):
    expires = datetime.fromtimestamp(claims["exp"], timezone.utc)
    try:
        repo.add(RevokedToken(jti=claims["jti"], expires_at=expires))
    except Duplicate:
        pass

def create_session(repo, user, title):
    return repo.add(PracticeSession(id=new_id(), user_id=user.id, title=title,
                                    status="created", created_at=now()))

def owned_session(repo, user, session_id):
    s = repo.get(PracticeSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found")
    return s

def feedback_out(f):
    return {**f.data, "session_id": f.session_id, "created_at": f.created_at}

def process_audio(repo, ai, user, session_id, audio, content_type):
    owned_session(repo, user, session_id)
    if not repo.claim(session_id):
        raise HTTPException(409, "Session is processing or already completed")
    try:
        try:
            result = ai.analyze(audio, content_type)
        except Exception:
            log.exception("AI analysis failed")
            raise HTTPException(502, "Analysis service failed")
        feedback = Feedback(session_id=session_id, data=result.model_dump(), created_at=now())
        repo.save_result(feedback)
    except Exception:
        repo.set_status(session_id, "failed")
        raise
    return feedback_out(feedback)

def get_feedback(repo, user, session_id):
    owned_session(repo, user, session_id)
    f = repo.get(Feedback, session_id)
    if not f:
        raise HTTPException(404, "Feedback not available")
    return feedback_out(f)

def progress(repo, user):
    sessions = repo.list_sessions(user.id)
    trend = []
    for s in reversed(sessions):
        if f := repo.get(Feedback, s.id):
            trend.append({"session_id": s.id, "date": s.created_at, "overall_score": f.data["overall_score"]})
    avg = round(sum(p["overall_score"] for p in trend) / len(trend), 1) if trend else None
    return {"total_sessions": len(sessions), "completed_sessions": len(trend),
            "average_score": avg, "trend": trend}
