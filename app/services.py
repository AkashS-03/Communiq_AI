import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from ai_engine.exceptions import (
    AudioValidationError,
    ConfigurationError,
    InvalidInputError,
    ProviderUnavailableError,
    TranscriptionError,
)
from ai_engine.schemas import ConversationContext, ConversationMessage
from .models import Feedback, PracticeSession, RevokedToken, User, new_id, now
from .repositories import Duplicate
from .security import DUMMY_HASH, create_token, hasher

log = logging.getLogger(__name__)

# Curated conversation scenarios aligned with ai_engine modes
CONVERSATION_TOPICS: list[dict] = [
    {
        "id": "topic-standup",
        "title": "Daily Team Standup Update",
        "category": "Workplace",
        "description": "Practice giving a concise, structured update on progress, blockers, and next steps.",
        "difficulty": "beginner",
        "suggestedPrompts": [
            "What did you accomplish recently, and what is your main focus next?",
            "Are any dependencies slowing down your milestone?",
        ],
        "estimatedMinutes": 8,
        "ai_mode": "general",
    },
    {
        "id": "topic-hr-intro",
        "title": "HR Screening & Strengths",
        "category": "HR Interview",
        "description": "Practice introducing yourself and presenting strengths with concrete examples.",
        "difficulty": "intermediate",
        "suggestedPrompts": [
            "Tell me about yourself and why this role interests you.",
            "Share a strength backed by a specific project outcome.",
        ],
        "estimatedMinutes": 10,
        "ai_mode": "hr_interview",
    },
    {
        "id": "topic-conflict",
        "title": "Resolving a Team Disagreement",
        "category": "Collaboration",
        "description": "Practice calmly navigating conflicting priorities using STAR structure.",
        "difficulty": "intermediate",
        "suggestedPrompts": [
            "How would you open the conversation so both sides feel heard?",
            "What compromise keeps the timeline realistic?",
        ],
        "estimatedMinutes": 10,
        "ai_mode": "hr_interview",
    },
    {
        "id": "topic-tech-project",
        "title": "Technical Project Deep Dive",
        "category": "Technical",
        "description": "Explain architecture decisions, trade-offs, debugging, and testing clearly.",
        "difficulty": "advanced",
        "suggestedPrompts": [
            "Walk me through a recent project and explain a key architectural trade-off.",
            "How would you diagnose a sudden latency spike in production?",
        ],
        "estimatedMinutes": 14,
        "ai_mode": "technical_interview",
    },
    {
        "id": "topic-networking",
        "title": "Campus & Career Networking",
        "category": "Everyday",
        "description": "Deliver a clear 30-second introduction and keep natural conversation flowing.",
        "difficulty": "beginner",
        "suggestedPrompts": [
            "What project or subject are you most excited about this semester?",
            "What brought you to this event today?",
        ],
        "estimatedMinutes": 6,
        "ai_mode": "general",
    },
    {
        "id": "topic-stakeholder",
        "title": "Project Pitch & Alignment",
        "category": "Leadership",
        "description": "Present a proposal clearly, justify priorities, and handle follow-up questions.",
        "difficulty": "advanced",
        "suggestedPrompts": [
            "Why should the team prioritize this initiative right now?",
            "How will you measure success in the first 60 days?",
        ],
        "estimatedMinutes": 12,
        "ai_mode": "technical_interview",
    },
]

_TOPIC_BY_ID = {t["id"]: t for t in CONVERSATION_TOPICS}


def _iso(dt: datetime | None = None) -> str:
    return (dt or now()).astimezone(timezone.utc).isoformat()


def _parse_iso(value: str | None, fallback: datetime) -> datetime:
    if not value:
        return fallback
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return fallback


def _avg(values: list[float | None]) -> float | None:
    present = [float(v) for v in values if v is not None]
    if not present:
        return None
    return round(sum(present) / len(present), 1)


def _run_ai_call(fn):
    """Execute an AI/STT callable and translate typed errors to accurate HTTP responses."""
    try:
        return fn()
    except HTTPException:
        raise
    except (AudioValidationError, InvalidInputError) as exc:
        raise HTTPException(400, str(exc))
    except ProviderUnavailableError as exc:
        log.warning("AI provider unavailable: %s", exc)
        raise HTTPException(503, str(exc))
    except ConfigurationError:
        log.exception("AI service configuration error")
        raise HTTPException(500, "AI service is misconfigured")
    except TranscriptionError as exc:
        log.exception("Speech-to-text transcription failed")
        raise HTTPException(502, str(exc))
    except Exception:
        log.exception("AI analysis failed")
        raise HTTPException(502, "Analysis service failed")


# ---------------------------------------------------------------------------
# Auth & User Profile
# ---------------------------------------------------------------------------


def register(repo, data):
    user = User(
        id=new_id(),
        email=data.email.lower().strip(),
        name=data.name.strip(),
        password_hash=hasher.hash(data.password),
        created_at=now(),
    )
    try:
        return repo.add(user)
    except Duplicate:
        raise HTTPException(409, "Email already registered")


def login(repo, data):
    user = repo.find_user(data.email.lower().strip())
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


def update_profile(repo, user, name: str):
    cleaned = name.strip()
    if not cleaned:
        raise HTTPException(400, "Name cannot be empty")
    updated = repo.update_user_name(user.id, cleaned)
    if not updated:
        raise HTTPException(404, "User not found")
    return updated


def change_password(repo, user, claims, current_password: str, new_password: str):
    if not hasher.verify(current_password, user.password_hash):
        raise HTTPException(401, "Current password is incorrect")
    if new_password == current_password:
        raise HTTPException(400, "New password must be different from current password")
    new_hash = hasher.hash(new_password)
    if not repo.update_user_password(user.id, new_hash):
        raise HTTPException(404, "User not found")
    # Invalidate the current session token immediately (multi-device revocation requires a DB migration).
    logout(repo, claims)
    return {"success": True, "reauthRequired": True}


# ---------------------------------------------------------------------------
# Existing Single-Audio Sessions (Preserved Backward Compatible)
# ---------------------------------------------------------------------------


def create_session(repo, user, title):
    return repo.add(
        PracticeSession(
            id=new_id(), user_id=user.id, title=title, status="created", created_at=now()
        )
    )


def owned_session(repo, user, session_id):
    s = repo.get(PracticeSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found")
    return s


def feedback_out(f):
    return {**f.data, "session_id": f.session_id, "created_at": f.created_at}


def process_audio(repo, ai, user, session_id, audio, content_type, filename=None):
    owned_session(repo, user, session_id)
    if not repo.claim(session_id):
        raise HTTPException(409, "Session is processing or already completed")
    try:
        result = _run_ai_call(lambda: ai.analyze(audio, content_type, filename=filename))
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
        f = repo.get(Feedback, s.id)
        if f and "overall_score" in f.data and f.data["overall_score"] is not None:
            trend.append(
                {
                    "session_id": s.id,
                    "date": s.created_at,
                    "overall_score": f.data["overall_score"],
                }
            )
    avg = round(sum(p["overall_score"] for p in trend) / len(trend), 1) if trend else None
    return {
        "total_sessions": len(sessions),
        "completed_sessions": len(trend),
        "average_score": avg,
        "trend": trend,
    }


# ---------------------------------------------------------------------------
# Conversation Practice (Backed by ai_engine.ConversationService + AI Pipeline)
# ---------------------------------------------------------------------------


def list_conversation_topics() -> list[dict]:
    return [
        {k: v for k, v in topic.items() if k != "ai_mode"} for topic in CONVERSATION_TOPICS
    ]


def _conversation_context(state: dict) -> ConversationContext:
    history = [
        ConversationMessage(role=t["role"], content=t["text"], timestamp=t.get("timestamp"))
        for t in state.get("turns", [])
        if t.get("role") in ("user", "assistant") and t.get("text")
    ]
    topic_meta = _TOPIC_BY_ID.get(state.get("topicId", ""), {})
    return ConversationContext(
        mode=topic_meta.get("ai_mode", "general"),
        topic=state.get("topicTitle"),
        difficulty=state.get("difficulty", "intermediate"),
        history=history,
    )


def start_conversation(repo, conversation_svc, user, topic_id: str, difficulty: str) -> dict:
    topic = _TOPIC_BY_ID.get(topic_id)
    if not topic:
        raise HTTPException(404, f"Unknown conversation topic '{topic_id}'")
    created_at = now()
    session_id = new_id()
    session = PracticeSession(
        id=session_id,
        user_id=user.id,
        title=topic["title"],
        status="created",
        created_at=created_at,
    )
    repo.add(session)

    ctx = ConversationContext(
        mode=topic["ai_mode"],
        topic=topic["title"],
        difficulty=difficulty,
    )
    opening = _run_ai_call(lambda: conversation_svc.generate_opening(ctx))
    opening_turn = {
        "id": f"turn-{new_id()}",
        "role": "assistant",
        "text": f"{opening.reply} {opening.follow_up_question}".strip(),
        "timestamp": _iso(created_at),
        "quickTip": opening.coach_hint,
    }
    state = {
        "kind": "conversation",
        "category": "conversation",
        "topicId": topic["id"],
        "topicTitle": topic["title"],
        "difficulty": difficulty,
        "startedAt": _iso(created_at),
        "status": "in_progress",
        "turns": [opening_turn],
        "turn_analyses": [],
    }
    repo.save_feedback(Feedback(session_id=session_id, data=state, created_at=created_at), status="created")
    return {
        "id": session_id,
        "topicId": state["topicId"],
        "topicTitle": state["topicTitle"],
        "difficulty": state["difficulty"],
        "startedAt": state["startedAt"],
        "status": state["status"],
        "turns": state["turns"],
    }


def _load_owned_state(repo, user, session_id: str, expected_kind: str) -> tuple[PracticeSession, dict]:
    session = owned_session(repo, user, session_id)
    fb = repo.get(Feedback, session_id)
    if not fb or fb.data.get("kind") != expected_kind:
        raise HTTPException(404, f"{expected_kind.title()} session not found")
    return session, dict(fb.data)


def submit_conversation_text_turn(repo, conversation_svc, user, session_id: str, text: str) -> dict:
    _, state = _load_owned_state(repo, user, session_id, "conversation")
    if state.get("status") == "completed":
        raise HTTPException(409, "Conversation session is already completed")
    cleaned = text.strip()
    if not cleaned:
        raise HTTPException(400, "Message text cannot be empty")
    if not repo.claim(session_id):
        raise HTTPException(409, "Session is currently processing another request")
    try:
        ctx = _conversation_context(state)
        reply = _run_ai_call(lambda: conversation_svc.respond(cleaned, ctx))
        ts = _iso()
        user_turn = {
            "id": f"turn-{new_id()}",
            "role": "user",
            "text": cleaned,
            "transcript": cleaned,
            "timestamp": ts,
        }
        assistant_turn = {
            "id": f"turn-{new_id()}",
            "role": "assistant",
            "text": f"{reply.reply} {reply.follow_up_question}".strip(),
            "timestamp": _iso(),
            "quickTip": reply.coach_hint,
        }
        state["turns"] = [*state.get("turns", []), user_turn, assistant_turn]
        repo.save_feedback(Feedback(session_id=session_id, data=state, created_at=now()), status="created")
        return {"userTurn": user_turn, "assistantTurn": assistant_turn}
    except Exception:
        repo.set_status(session_id, "failed")
        raise


def submit_conversation_audio_turn(
    repo, ai, conversation_svc, user, session_id: str, audio: bytes, content_type: str,
    filename: str | None = None, duration_seconds: float | None = None,
) -> dict:
    _, state = _load_owned_state(repo, user, session_id, "conversation")
    if state.get("status") == "completed":
        raise HTTPException(409, "Conversation session is already completed")
    if not repo.claim(session_id):
        raise HTTPException(409, "Session is currently processing another request")
    try:
        analysis = _run_ai_call(lambda: ai.analyze(audio, content_type, filename=filename))
        if analysis.is_empty or not analysis.transcript.strip():
            raise HTTPException(400, "No speech detected in the audio recording.")
        ctx = _conversation_context(state)
        reply = _run_ai_call(lambda: conversation_svc.respond(analysis.transcript, ctx))
        ts = _iso()
        user_turn = {
            "id": f"turn-{new_id()}",
            "role": "user",
            "text": analysis.transcript,
            "transcript": analysis.transcript,
            "durationSeconds": duration_seconds,
            "timestamp": ts,
        }
        assistant_turn = {
            "id": f"turn-{new_id()}",
            "role": "assistant",
            "text": f"{reply.reply} {reply.follow_up_question}".strip(),
            "timestamp": _iso(),
            "quickTip": reply.coach_hint,
        }
        state["turns"] = [*state.get("turns", []), user_turn, assistant_turn]
        state["turn_analyses"] = [*state.get("turn_analyses", []), analysis.model_dump()]
        repo.save_feedback(Feedback(session_id=session_id, data=state, created_at=now()), status="created")
        return {"userTurn": user_turn, "assistantTurn": assistant_turn}
    except Exception:
        repo.set_status(session_id, "failed")
        raise


def _aggregate_feedback_report(
    session_id: str,
    title: str,
    category: str,
    duration_seconds: int,
    analyses: list[dict],
    transcript_turns: list[dict],
    completed_at: str,
) -> dict:
    overall = _avg([a.get("overall_score") for a in analyses])
    grammar = _avg([a.get("grammar_score") for a in analyses])
    vocabulary = _avg([a.get("vocabulary_score") for a in analyses])
    fluency = _avg([a.get("fluency_score") for a in analyses])
    pace_wpm = _avg([a.get("pace_wpm") for a in analyses])
    filler_total = sum(int(a.get("filler_word_count") or 0) for a in analyses)
    total_words = sum(
        len((a.get("transcript") or "").split()) for a in analyses if a.get("transcript")
    )

    strengths = _dedupe_preserve(
        [s for a in analyses for s in (a.get("strengths") or [])]
    )[:5]
    areas = _dedupe_preserve(
        [s for a in analyses for s in (a.get("areas_for_improvement") or a.get("suggestions") or [])]
    )[:5]
    corrections: list[dict] = []
    for a_idx, a in enumerate(analyses, start=1):
        for c_idx, c in enumerate(a.get("corrections") or [], start=1):
            item = dict(c)
            item["id"] = f"{a_idx}-{item.get('id', c_idx)}"
            if item.get("category") not in ("grammar", "vocabulary", "fluency", "clarity", "structure"):
                item["category"] = "grammar"
            if item.get("severity") not in ("info", "warning"):
                item["severity"] = "info"
            corrections.append(item)
    corrections = corrections[:12]

    summaries = [a.get("feedback") for a in analyses if a.get("feedback")]
    summary = summaries[-1] if summaries else "Evaluation complete based on your submitted responses."
    is_mock = any(bool(a.get("is_mock")) for a in analyses)
    caveat = next((a.get("caveat") for a in analyses if a.get("caveat")), None)

    return {
        "sessionId": session_id,
        "sessionTitle": title,
        "category": category,
        "completedAt": completed_at,
        "durationSeconds": duration_seconds,
        "overall_score": overall,  # top-level alias for legacy /api/analytics/progress
        "pace_wpm": pace_wpm,
        "filler_word_count": filler_total,
        "total_words": total_words,
        "scores": {
            "overall": overall,
            "grammar": grammar,
            "vocabulary": vocabulary,
            "fluency": fluency,
        },
        "summary": summary,
        "strengths": strengths,
        "areasToImprove": areas,
        "corrections": corrections,
        "transcriptTurns": transcript_turns,
        "isMock": is_mock,
        "caveat": caveat,
    }


def _dedupe_preserve(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def complete_conversation(repo, ai, user, session_id: str) -> dict:
    session, state = _load_owned_state(repo, user, session_id, "conversation")
    if state.get("status") == "completed":
        raise HTTPException(409, "Conversation session is already completed")
    user_turns = [t for t in state.get("turns", []) if t.get("role") == "user"]
    if not user_turns:
        raise HTTPException(400, "Submit at least one response before completing the session.")
    if not repo.claim(session_id):
        raise HTTPException(409, "Session is currently processing another request")
    try:
        analyses = list(state.get("turn_analyses", []))
        # Analyze any text-only user turns that don't yet have an audio analysis
        if len(analyses) < len(user_turns):
            analyzed_texts = {a.get("transcript", "").strip() for a in analyses}
            for turn in user_turns:
                txt = (turn.get("transcript") or turn.get("text") or "").strip()
                if txt and txt not in analyzed_texts:
                    res = _run_ai_call(lambda t=txt: ai.analyze_text(t))
                    analyses.append(res.model_dump())
        if not analyses:
            raise HTTPException(400, "No analyzable responses found for this session.")

        completed_at = _iso()
        duration_seconds = int(
            sum(float(t.get("durationSeconds") or 0) for t in user_turns)
        )
        report = _aggregate_feedback_report(
            session_id=session_id,
            title=state.get("topicTitle") or session.title,
            category="conversation",
            duration_seconds=duration_seconds,
            analyses=analyses,
            transcript_turns=state.get("turns", []),
            completed_at=completed_at,
        )
        state.update(report)
        state["status"] = "completed"
        state["turn_analyses"] = analyses
        repo.save_feedback(
            Feedback(session_id=session_id, data=state, created_at=now()),
            status="completed",
        )
        return report
    except Exception:
        repo.set_status(session_id, "failed")
        raise


# ---------------------------------------------------------------------------
# Mock Interview Simulator
# ---------------------------------------------------------------------------


def _generate_interview_questions(config: dict) -> list[dict]:
    role = config["roleTitle"]
    itype = config["interviewType"]
    difficulty = config["difficulty"]
    count = int(config["questionCount"])
    bank = {
        "behavioral": [
            f"Tell me about a challenging project you delivered as a {role}. How did you handle ambiguity?",
            "Describe a time you received critical feedback. What did you change as a result?",
            "Walk me through a disagreement with a teammate and how you reached resolution.",
            "Share an example where you prioritized competing deadlines with limited resources.",
            "Tell me about a mistake you made and what process improvement came from it.",
        ],
        "technical": [
            f"Walk me through the architecture behind a recent {role} project you built.",
            "How do you balance speed of delivery with long-term maintainability?",
            "Describe a complex bug or performance issue you diagnosed from limited signals.",
            "Explain a technical trade-off you communicated to a non-technical stakeholder.",
            "How do you validate quality and edge cases before shipping a change?",
        ],
        "hr": [
            f"What motivates you to pursue this {role} opportunity right now?",
            "How would your teammates describe your communication and working style?",
            "What kind of team environment helps you do your best work?",
            "Where do you hope to grow professionally over the next two years?",
            "Tell me about a time you stepped up to support a colleague or team goal.",
        ],
        "leadership": [
            f"Describe how you align different stakeholders around a shared {role} goal.",
            "Tell me about a time you mentored someone through a difficult task.",
            "How do you balance autonomy with accountability on a team project?",
            "Share an example of pushing back respectfully on an unrealistic request.",
            "How do you communicate difficult changes clearly and transparently?",
        ],
    }
    prompts = bank[itype][:count]
    rec_seconds = 120 if difficulty == "advanced" else 90
    return [
        {
            "id": f"q-{idx + 1}",
            "index": idx,
            "prompt": prompt,
            "category": itype.upper(),
            "focusHint": (
                "Aim for 60–90 seconds covering situation, action, and measurable result."
                if idx == 0
                else "Pause briefly to organize 2–3 clear supporting points."
            ),
            "recommendedSeconds": rec_seconds,
        }
        for idx, prompt in enumerate(prompts)
    ]


def start_interview(repo, user, config: dict) -> dict:
    created_at = now()
    session_id = new_id()
    itype_label = config["interviewType"].capitalize()
    title = f"{config['roleTitle']} — {itype_label} Interview"
    repo.add(
        PracticeSession(
            id=session_id,
            user_id=user.id,
            title=title,
            status="created",
            created_at=created_at,
        )
    )
    questions = _generate_interview_questions(config)
    state = {
        "kind": "interview",
        "category": "interview",
        "topicTitle": title,
        "difficulty": config["difficulty"],
        "config": config,
        "startedAt": _iso(created_at),
        "status": "in_progress",
        "questions": questions,
        "answers": [],
        "answer_analyses": [],
    }
    repo.save_feedback(
        Feedback(session_id=session_id, data=state, created_at=created_at),
        status="created",
    )
    return {
        "id": session_id,
        "config": config,
        "startedAt": state["startedAt"],
        "status": state["status"],
        "questions": questions,
        "answers": [],
    }


def submit_interview_audio_answer(
    repo, ai, user, session_id: str, question_id: str, audio: bytes, content_type: str,
    filename: str | None = None, duration_seconds: float | None = None,
) -> dict:
    _, state = _load_owned_state(repo, user, session_id, "interview")
    if state.get("status") == "completed":
        raise HTTPException(409, "Interview session is already completed")
    valid_qids = {q["id"] for q in state.get("questions", [])}
    if question_id not in valid_qids:
        raise HTTPException(404, f"Question '{question_id}' not found in this interview")
    if any(a["questionId"] == question_id for a in state.get("answers", [])):
        raise HTTPException(409, f"Question '{question_id}' has already been answered")
    if not repo.claim(session_id):
        raise HTTPException(409, "Session is currently processing another request")
    try:
        analysis = _run_ai_call(lambda: ai.analyze(audio, content_type, filename=filename))
        if analysis.is_empty or not analysis.transcript.strip():
            raise HTTPException(400, "No speech detected in the audio answer.")
        record = {
            "questionId": question_id,
            "transcript": analysis.transcript,
            "durationSeconds": float(duration_seconds or 0),
            "submittedAt": _iso(),
            "scoreSnapshot": {
                "overall": analysis.overall_score,
                "grammar": analysis.grammar_score,
                "vocabulary": analysis.vocabulary_score,
                "fluency": analysis.fluency_score,
            },
            "briefNote": analysis.feedback,
        }
        state["answers"] = [*state.get("answers", []), record]
        state["answer_analyses"] = [*state.get("answer_analyses", []), analysis.model_dump()]
        repo.save_feedback(
            Feedback(session_id=session_id, data=state, created_at=now()),
            status="created",
        )
        return record
    except Exception:
        repo.set_status(session_id, "failed")
        raise


def complete_interview(repo, user, session_id: str) -> dict:
    session, state = _load_owned_state(repo, user, session_id, "interview")
    if state.get("status") == "completed":
        raise HTTPException(409, "Interview session is already completed")
    answers = state.get("answers", [])
    analyses = state.get("answer_analyses", [])
    if not answers or not analyses:
        raise HTTPException(400, "Answer at least one question before completing the interview.")
    if not repo.claim(session_id):
        raise HTTPException(409, "Session is currently processing another request")
    try:
        answers_by_q = {a["questionId"]: a for a in answers}
        transcript_turns: list[dict] = []
        for q in state.get("questions", []):
            transcript_turns.append(
                {
                    "id": f"iq-{q['id']}",
                    "role": "assistant",
                    "text": q["prompt"],
                    "timestamp": state.get("startedAt", _iso(session.created_at)),
                }
            )
            ans = answers_by_q.get(q["id"])
            if ans:
                transcript_turns.append(
                    {
                        "id": f"ia-{q['id']}",
                        "role": "user",
                        "text": ans["transcript"],
                        "transcript": ans["transcript"],
                        "durationSeconds": ans.get("durationSeconds"),
                        "timestamp": ans["submittedAt"],
                    }
                )
        duration_seconds = int(sum(float(a.get("durationSeconds") or 0) for a in answers))
        completed_at = _iso()
        report = _aggregate_feedback_report(
            session_id=session_id,
            title=state.get("topicTitle") or session.title,
            category="interview",
            duration_seconds=duration_seconds,
            analyses=analyses,
            transcript_turns=transcript_turns,
            completed_at=completed_at,
        )
        state.update(report)
        state["status"] = "completed"
        repo.save_feedback(
            Feedback(session_id=session_id, data=state, created_at=now()),
            status="completed",
        )
        return report
    except Exception:
        repo.set_status(session_id, "failed")
        raise


# ---------------------------------------------------------------------------
# Feedback Reports, Dashboard & Analytics (Strictly From Persisted Data)
# ---------------------------------------------------------------------------


def _build_report_from_feedback(session: PracticeSession, fb: Feedback) -> dict:
    data = fb.data or {}
    # Full conversation / interview report already persisted
    if data.get("scores") and data.get("transcriptTurns") is not None and data.get("status") == "completed":
        return {
            "sessionId": session.id,
            "sessionTitle": data.get("sessionTitle") or session.title,
            "category": data.get("category") or "conversation",
            "completedAt": data.get("completedAt") or _iso(fb.created_at),
            "durationSeconds": int(data.get("durationSeconds") or 0),
            "scores": data["scores"],
            "summary": data.get("summary") or "",
            "strengths": data.get("strengths") or [],
            "areasToImprove": data.get("areasToImprove") or [],
            "corrections": data.get("corrections") or [],
            "transcriptTurns": data.get("transcriptTurns") or [],
            "isMock": bool(data.get("isMock")),
            "caveat": data.get("caveat"),
        }

    # Legacy single-audio Analysis payload from POST /api/sessions/{id}/audio
    transcript = data.get("transcript") or ""
    turns = (
        [
            {
                "id": f"turn-{session.id}",
                "role": "user",
                "text": transcript,
                "transcript": transcript,
                "timestamp": _iso(fb.created_at),
            }
        ]
        if transcript
        else []
    )
    return {
        "sessionId": session.id,
        "sessionTitle": session.title,
        "category": "conversation",
        "completedAt": _iso(fb.created_at),
        "durationSeconds": 0,
        "scores": {
            "overall": data.get("overall_score"),
            "grammar": data.get("grammar_score"),
            "vocabulary": data.get("vocabulary_score"),
            "fluency": data.get("fluency_score"),
        },
        "summary": data.get("feedback") or (
            data["suggestions"][0] if data.get("suggestions") else "Analysis completed."
        ),
        "strengths": data.get("strengths") or [],
        "areasToImprove": data.get("areas_for_improvement") or data.get("suggestions") or [],
        "corrections": data.get("corrections") or [],
        "transcriptTurns": turns,
        "isMock": bool(data.get("is_mock")),
        "caveat": data.get("caveat"),
    }


def _session_summary(session: PracticeSession, fb: Feedback | None) -> dict:
    data = (fb.data if fb else {}) or {}
    category = data.get("category") if data.get("category") in ("conversation", "interview") else "conversation"
    difficulty = data.get("difficulty") if data.get("difficulty") in ("beginner", "intermediate", "advanced") else "intermediate"
    scores = data.get("scores") or {
        "overall": data.get("overall_score"),
        "grammar": data.get("grammar_score"),
        "vocabulary": data.get("vocabulary_score"),
        "fluency": data.get("fluency_score"),
    }
    turns = data.get("transcriptTurns") or data.get("turns") or []
    turn_count = len(turns) if turns else (1 if data.get("transcript") else 0)
    is_completed = session.status == "completed" and fb is not None
    return {
        "id": session.id,
        "title": data.get("sessionTitle") or data.get("topicTitle") or session.title,
        "category": category,
        "topic": data.get("config", {}).get("interviewType") or data.get("topicTitle") or "Practice",
        "difficulty": difficulty,
        "createdAt": _iso(session.created_at),
        "durationSeconds": int(data.get("durationSeconds") or 0),
        "turnCount": turn_count,
        "scores": {
            "overall": scores.get("overall"),
            "grammar": scores.get("grammar"),
            "vocabulary": scores.get("vocabulary"),
            "fluency": scores.get("fluency"),
        },
        "status": "completed" if is_completed else "in_progress",
    }


def list_practice_sessions(repo, user) -> list[dict]:
    sessions = repo.list_sessions(user.id)
    out: list[dict] = []
    for s in sessions:
        fb = repo.get(Feedback, s.id)
        if s.status == "completed" and fb:
            out.append(_session_summary(s, fb))
    return out


def get_feedback_report(repo, user, session_id: str) -> dict:
    session = owned_session(repo, user, session_id)
    fb = repo.get(Feedback, session_id)
    if not fb or session.status != "completed":
        raise HTTPException(404, "Completed feedback report not available")
    return _build_report_from_feedback(session, fb)


def _compute_streak_days(completed_dates: list[datetime]) -> int:
    if not completed_dates:
        return 0
    unique_days = sorted({d.astimezone(timezone.utc).date() for d in completed_dates}, reverse=True)
    today = now().date()
    if (today - unique_days[0]).days > 1:
        return 0
    streak = 1
    for prev_day, curr_day in zip(unique_days, unique_days[1:]):
        if (prev_day - curr_day).days == 1:
            streak += 1
        else:
            break
    return streak


def _build_progress_series(items: list[tuple[PracticeSession, dict]]) -> list[dict]:
    by_day: dict[str, list[dict]] = defaultdict(list)
    for session, data in items:
        day_key = session.created_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
        by_day[day_key].append(data)
    series: list[dict] = []
    for day_key in sorted(by_day.keys()):
        day_items = by_day[day_key]
        dt = datetime.strptime(day_key, "%Y-%m-%d")
        scores_list = [d.get("scores") or {} for d in day_items]
        overall = _avg([s.get("overall", d.get("overall_score")) for s, d in zip(scores_list, day_items)])
        grammar = _avg([s.get("grammar", d.get("grammar_score")) for s, d in zip(scores_list, day_items)])
        vocab = _avg([s.get("vocabulary", d.get("vocabulary_score")) for s, d in zip(scores_list, day_items)])
        fluency = _avg([s.get("fluency", d.get("fluency_score")) for s, d in zip(scores_list, day_items)])
        minutes = round(sum(float(d.get("durationSeconds") or 0) for d in day_items) / 60.0)
        series.append(
            {
                "date": day_key,
                "label": dt.strftime("%b %d").replace(" 0", " "),
                "overall": overall,
                "grammar": grammar,
                "vocabulary": vocab,
                "fluency": fluency,
                "sessions": len(day_items),
                "minutes": minutes,
            }
        )
    return series


def dashboard_summary(repo, user) -> dict:
    sessions = repo.list_sessions(user.id)
    completed: list[tuple[PracticeSession, Feedback, dict]] = []
    for s in sessions:
        fb = repo.get(Feedback, s.id)
        if s.status == "completed" and fb:
            completed.append((s, fb, fb.data or {}))

    week_ago = now() - timedelta(days=7)
    weekly_completed = sum(1 for s, _, _ in completed if s.created_at >= week_ago)
    overall_vals = [(d.get("scores") or {}).get("overall", d.get("overall_score")) for _, _, d in completed]
    grammar_vals = [(d.get("scores") or {}).get("grammar", d.get("grammar_score")) for _, _, d in completed]
    vocab_vals = [(d.get("scores") or {}).get("vocabulary", d.get("vocabulary_score")) for _, _, d in completed]
    fluency_vals = [(d.get("scores") or {}).get("fluency", d.get("fluency_score")) for _, _, d in completed]

    # Honest period delta only when both current 30d and prior 30d have scored sessions
    d30 = now() - timedelta(days=30)
    d60 = now() - timedelta(days=60)
    recent_avg = _avg([(d.get("scores") or {}).get("overall", d.get("overall_score")) for s, _, d in completed if s.created_at >= d30])
    prior_avg = _avg([(d.get("scores") or {}).get("overall", d.get("overall_score")) for s, _, d in completed if d60 <= s.created_at < d30])
    delta_pct = (
        round(((recent_avg - prior_avg) / prior_avg) * 100.0, 1)
        if (recent_avg is not None and prior_avg is not None and prior_avg > 0)
        else None
    )

    series = _build_progress_series([(s, d) for s, _, d in completed])[-10:]
    recent_summaries = [_session_summary(s, fb) for s, fb, _ in completed[:5]]

    return {
        "totalSessions": len(completed),
        "weeklySessionsCompleted": weekly_completed,
        "weeklyGoalSessions": 5,
        "streakDays": _compute_streak_days([s.created_at for s, _, _ in completed]),
        "averageScore": _avg(overall_vals),
        "grammarScore": _avg(grammar_vals),
        "vocabularyScore": _avg(vocab_vals),
        "fluencyScore": _avg(fluency_vals),
        "scoreDeltaPercent": delta_pct,
        "recentSessions": recent_summaries,
        "progressSeries": series,
    }


def _pct_delta(curr: float | None, prev: float | None) -> float | None:
    if curr is None or prev is None:
        return None
    return round(curr - prev, 1)


def analytics_summary(repo, user, range_key: str) -> dict:
    days_map = {"7d": 7, "30d": 30, "90d": 90, "all": None}
    days = days_map.get(range_key)
    cutoff = (now() - timedelta(days=days)) if days else None
    prior_cutoff = (now() - timedelta(days=days * 2)) if days else None

    sessions = repo.list_sessions(user.id)
    current: list[tuple[PracticeSession, dict]] = []
    prior: list[tuple[PracticeSession, dict]] = []
    for s in sessions:
        fb = repo.get(Feedback, s.id)
        if s.status != "completed" or not fb:
            continue
        data = fb.data or {}
        if cutoff is None or s.created_at >= cutoff:
            current.append((s, data))
        elif prior_cutoff and s.created_at >= prior_cutoff:
            prior.append((s, data))

    def _extract(items: list[tuple[PracticeSession, dict]], key: str, legacy_key: str) -> float | None:
        return _avg([(d.get("scores") or {}).get(key, d.get(legacy_key)) for _, d in items])

    avg_overall = _extract(current, "overall", "overall_score")
    avg_grammar = _extract(current, "grammar", "grammar_score")
    avg_vocab = _extract(current, "vocabulary", "vocabulary_score")
    avg_fluency = _extract(current, "fluency", "fluency_score")

    wpm_vals = [d.get("pace_wpm") for _, d in current if d.get("pace_wpm") is not None]
    avg_wpm = _avg(wpm_vals)

    total_fillers = sum(int(d.get("filler_word_count") or 0) for _, d in current)
    total_words = sum(
        int(d.get("total_words") or len((d.get("transcript") or "").split()))
        for _, d in current
    )
    filler_rate = round((total_fillers / total_words) * 100.0, 2) if total_words > 0 else None

    total_minutes = round(sum(float(d.get("durationSeconds") or 0) for _, d in current) / 60.0)

    # Category breakdown derived strictly from persisted sessions
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for _, data in current:
        cat_label = "Mock Interviews" if data.get("category") == "interview" else "AI Conversations"
        by_cat[cat_label].append(data)
    category_breakdown = [
        {
            "category": cat,
            "sessions": len(items),
            "averageScore": _avg([(d.get("scores") or {}).get("overall", d.get("overall_score")) for d in items]),
            "totalMinutes": round(sum(float(d.get("durationSeconds") or 0) for d in items) / 60.0),
            "trendDelta": None,
        }
        for cat, items in by_cat.items()
    ]

    # Weekly volume grouped by ISO week
    weeks: dict[str, dict[str, int]] = defaultdict(lambda: {"conversation": 0, "interview": 0})
    for s, data in current:
        iso_year, iso_week, _ = s.created_at.astimezone(timezone.utc).isocalendar()
        label = f"{iso_year}-W{iso_week:02d}"
        cat_key = "interview" if data.get("category") == "interview" else "conversation"
        weeks[label][cat_key] += 1
    weekly_volume = [
        {"week": wk, "conversation": counts["conversation"], "interview": counts["interview"]}
        for wk, counts in sorted(weeks.items())[-8:]
    ]

    return {
        "range": range_key,
        "totalSessions": len(current),
        "totalMinutes": total_minutes,
        "averageWpm": avg_wpm,
        "fillerWordRate": filler_rate,
        "averageScore": avg_overall,
        "grammarScore": avg_grammar,
        "vocabularyScore": avg_vocab,
        "fluencyScore": avg_fluency,
        "deltas": {
            "overall": _pct_delta(avg_overall, _extract(prior, "overall", "overall_score")),
            "grammar": _pct_delta(avg_grammar, _extract(prior, "grammar", "grammar_score")),
            "vocabulary": _pct_delta(avg_vocab, _extract(prior, "vocabulary", "vocabulary_score")),
            "fluency": _pct_delta(avg_fluency, _extract(prior, "fluency", "fluency_score")),
            "sessions": len(current) - len(prior),
        },
        "trendSeries": _build_progress_series(current),
        "categoryBreakdown": category_breakdown,
        "weeklyVolume": weekly_volume,
    }
