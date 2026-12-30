from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from .. import schemas as S, services
from ..ai import get_ai
from ..config import get_settings
from ..repositories import get_repo
from ..security import current_user, token_claims

router = APIRouter(prefix="/api")
AUDIO_TYPES = {"audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg"}

@router.post("/auth/register", response_model=S.UserOut, status_code=201, tags=["auth"])
def register(data: S.Register, repo=Depends(get_repo)):
    return services.register(repo, data)

@router.post("/auth/login", response_model=S.Token, tags=["auth"])
def login(data: S.Login, repo=Depends(get_repo)):
    return services.login(repo, data)

@router.post("/auth/logout", status_code=204, tags=["auth"])
def logout(claims=Depends(token_claims), repo=Depends(get_repo)):
    services.logout(repo, claims)

@router.get("/users/me", response_model=S.UserOut, tags=["users"])
def me(user=Depends(current_user)):
    return user

@router.post("/sessions", response_model=S.SessionOut, status_code=201, tags=["sessions"])
def create(data: S.SessionIn, user=Depends(current_user), repo=Depends(get_repo)):
    return services.create_session(repo, user, data.title)

@router.get("/sessions", response_model=list[S.SessionOut], tags=["sessions"])
def list_all(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
             user=Depends(current_user), repo=Depends(get_repo)):
    return repo.list_sessions(user.id, limit, offset)

@router.get("/sessions/{session_id}", response_model=S.SessionOut, tags=["sessions"])
def one(session_id: str, user=Depends(current_user), repo=Depends(get_repo)):
    return services.owned_session(repo, user, session_id)

@router.post("/sessions/{session_id}/audio", response_model=S.FeedbackOut, tags=["audio"])
def audio(session_id: str, file: UploadFile, user=Depends(current_user),
          repo=Depends(get_repo), ai=Depends(get_ai)):
    content_type = (file.content_type or "").split(";")[0]
    if content_type not in AUDIO_TYPES:
        raise HTTPException(415, "Unsupported audio type")
    limit = get_settings().max_audio_bytes
    data = file.file.read(limit + 1)
    if not data or len(data) > limit:
        raise HTTPException(413 if data else 400, "Audio too large" if data else "Empty file")
    return services.process_audio(repo, ai, user, session_id, data, content_type)

@router.get("/sessions/{session_id}/feedback", response_model=S.FeedbackOut, tags=["feedback"])
def feedback(session_id: str, user=Depends(current_user), repo=Depends(get_repo)):
    return services.get_feedback(repo, user, session_id)

@router.get("/analytics/progress", response_model=S.Progress, tags=["analytics"])
def progress(user=Depends(current_user), repo=Depends(get_repo)):
    return services.progress(repo, user)
