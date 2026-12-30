from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile
from .. import schemas as S, services
from ..ai import get_ai, get_conversation_service
from ..config import get_settings
from ..repositories import get_repo
from ..security import current_user, token_claims

router = APIRouter(prefix="/api")
AUDIO_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp4",
    "audio/x-m4a",
    "audio/flac",
    "audio/webm",
    "audio/ogg",
}


def _read_validated_audio(upload: UploadFile) -> tuple[bytes, str]:
    content_type = (upload.content_type or "").split(";")[0].strip().lower()
    if content_type not in AUDIO_TYPES:
        raise HTTPException(415, "Unsupported audio type")
    limit = get_settings().max_audio_bytes
    data = upload.file.read(limit + 1)
    if not data or len(data) > limit:
        raise HTTPException(413 if data else 400, "Audio too large" if data else "Empty file")
    return data, content_type


# --- Existing Auth, User, Session, Single-Audio & Progress endpoints ---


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


@router.patch("/users/me", response_model=S.UserOut, tags=["users"])
def update_me(data: S.ProfileUpdate, user=Depends(current_user), repo=Depends(get_repo)):
    return services.update_profile(repo, user, data.name)


@router.post("/users/me/password", response_model=S.PasswordChangeOut, tags=["users"])
def change_password(
    data: S.PasswordChange,
    claims=Depends(token_claims),
    user=Depends(current_user),
    repo=Depends(get_repo),
):
    return services.change_password(
        repo, user, claims, data.currentPassword, data.newPassword
    )


@router.post("/sessions", response_model=S.SessionOut, status_code=201, tags=["sessions"])
def create(data: S.SessionIn, user=Depends(current_user), repo=Depends(get_repo)):
    return services.create_session(repo, user, data.title)


@router.get("/sessions", response_model=list[S.SessionOut], tags=["sessions"])
def list_all(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user=Depends(current_user),
    repo=Depends(get_repo),
):
    return repo.list_sessions(user.id, limit, offset)


@router.get("/sessions/{session_id}", response_model=S.SessionOut, tags=["sessions"])
def one(session_id: str, user=Depends(current_user), repo=Depends(get_repo)):
    return services.owned_session(repo, user, session_id)


@router.post("/sessions/{session_id}/audio", response_model=S.FeedbackOut, tags=["audio"])
def audio(
    session_id: str,
    file: UploadFile,
    user=Depends(current_user),
    repo=Depends(get_repo),
    ai=Depends(get_ai),
):
    data, content_type = _read_validated_audio(file)
    return services.process_audio(
        repo, ai, user, session_id, data, content_type, filename=file.filename
    )


@router.get("/sessions/{session_id}/feedback", response_model=S.FeedbackOut, tags=["feedback"])
def feedback(session_id: str, user=Depends(current_user), repo=Depends(get_repo)):
    return services.get_feedback(repo, user, session_id)


@router.get("/analytics/progress", response_model=S.Progress, tags=["analytics"])
def progress(user=Depends(current_user), repo=Depends(get_repo)):
    return services.progress(repo, user)


# --- Frontend-aligned Dashboard & Analytics ---


@router.get("/dashboard/summary", response_model=S.DashboardSummaryOut, tags=["analytics"])
def dashboard_summary(user=Depends(current_user), repo=Depends(get_repo)):
    return services.dashboard_summary(repo, user)


@router.get("/analytics/summary", response_model=S.AnalyticsSummaryOut, tags=["analytics"])
def analytics_summary(
    range: S.AnalyticsRange = Query("90d"),
    user=Depends(current_user),
    repo=Depends(get_repo),
):
    return services.analytics_summary(repo, user, range)


# --- Frontend-aligned AI Conversation Practice ---


@router.get(
    "/conversations/topics",
    response_model=list[S.ConversationTopicOut],
    tags=["conversations"],
)
def conversation_topics(user=Depends(current_user)):
    _ = user
    return services.list_conversation_topics()


@router.post(
    "/conversations",
    response_model=S.ConversationSessionOut,
    status_code=201,
    tags=["conversations"],
)
def start_conversation(
    data: S.ConversationStartIn,
    user=Depends(current_user),
    repo=Depends(get_repo),
    conversation_svc=Depends(get_conversation_service),
):
    return services.start_conversation(
        repo, conversation_svc, user, data.topicId, data.difficulty
    )


@router.post(
    "/conversations/{session_id}/turns/audio",
    response_model=S.ConversationTurnPairOut,
    tags=["conversations"],
)
def conversation_audio_turn(
    session_id: str,
    audio: UploadFile,
    durationSeconds: float | None = Form(default=None),
    user=Depends(current_user),
    repo=Depends(get_repo),
    ai=Depends(get_ai),
    conversation_svc=Depends(get_conversation_service),
):
    data, content_type = _read_validated_audio(audio)
    return services.submit_conversation_audio_turn(
        repo,
        ai,
        conversation_svc,
        user,
        session_id,
        data,
        content_type,
        filename=audio.filename,
        duration_seconds=durationSeconds,
    )


@router.post(
    "/conversations/{session_id}/turns/text",
    response_model=S.ConversationTurnPairOut,
    tags=["conversations"],
)
def conversation_text_turn(
    session_id: str,
    data: S.ConversationTextTurnIn,
    user=Depends(current_user),
    repo=Depends(get_repo),
    conversation_svc=Depends(get_conversation_service),
):
    return services.submit_conversation_text_turn(
        repo, conversation_svc, user, session_id, data.text
    )


@router.post(
    "/conversations/{session_id}/complete",
    response_model=S.FeedbackReportOut,
    tags=["conversations"],
)
def complete_conversation(
    session_id: str,
    user=Depends(current_user),
    repo=Depends(get_repo),
    ai=Depends(get_ai),
):
    return services.complete_conversation(repo, ai, user, session_id)


# --- Frontend-aligned Mock Interview Simulator ---


@router.post(
    "/interviews",
    response_model=S.InterviewSessionOut,
    status_code=201,
    tags=["interviews"],
)
def start_interview(
    data: S.InterviewConfigIn,
    user=Depends(current_user),
    repo=Depends(get_repo),
):
    return services.start_interview(repo, user, data.model_dump())


@router.post(
    "/interviews/{session_id}/questions/{question_id}/audio",
    response_model=S.InterviewAnswerRecordOut,
    tags=["interviews"],
)
def interview_audio_answer(
    session_id: str,
    question_id: str,
    audio: UploadFile,
    durationSeconds: float | None = Form(default=None),
    user=Depends(current_user),
    repo=Depends(get_repo),
    ai=Depends(get_ai),
):
    data, content_type = _read_validated_audio(audio)
    return services.submit_interview_audio_answer(
        repo,
        ai,
        user,
        session_id,
        question_id,
        data,
        content_type,
        filename=audio.filename,
        duration_seconds=durationSeconds,
    )


@router.post(
    "/interviews/{session_id}/complete",
    response_model=S.FeedbackReportOut,
    tags=["interviews"],
)
def complete_interview(
    session_id: str,
    user=Depends(current_user),
    repo=Depends(get_repo),
):
    return services.complete_interview(repo, user, session_id)


# --- Frontend-aligned Feedback ---


@router.get(
    "/feedback/sessions",
    response_model=list[S.PracticeSessionSummaryOut],
    tags=["feedback"],
)
def list_feedback_sessions(user=Depends(current_user), repo=Depends(get_repo)):
    return services.list_practice_sessions(repo, user)


@router.get(
    "/feedback/reports/{session_id}",
    response_model=S.FeedbackReportOut,
    tags=["feedback"],
)
def get_feedback_report(
    session_id: str,
    user=Depends(current_user),
    repo=Depends(get_repo),
):
    return services.get_feedback_report(repo, user, session_id)
