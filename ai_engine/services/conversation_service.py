"""Context-aware AI Conversation & Mock Interview service (Phase 5).

Supports three practice modes:
- ``general``: Friendly everyday and campus English speaking practice.
- ``hr_interview``: Behavioral/HR placement interview practice.
- ``technical_interview``: Role-aware technical interview practice.

The service is intentionally stateless with respect to persistence: the backend
passes ``ConversationContext`` (including prior turns) and receives an updated
``updated_history`` list to store in PostgreSQL.
"""

from __future__ import annotations

import json
import re
from typing import Any

from ai_engine.config import LLMConfig
from ai_engine.exceptions import ConfigurationError, InvalidInputError, LLMServiceError
from ai_engine.llm.client import LLMClient, build_llm_client
from ai_engine.schemas import (
    ConversationContext,
    ConversationMessage,
    ConversationResponse,
)

SUPPORTED_MODES: frozenset[str] = frozenset({"general", "hr_interview", "technical_interview"})

_TECHNICAL_FOLLOW_UPS: list[tuple[tuple[str, ...], str, str]] = [
    (
        ("docker", "container", "kubernetes", "deploy"),
        "Containerization shows strong practical awareness.",
        "How did you handle environment variables, networking, or persistent data inside your containers?",
    ),
    (
        ("database", "sql", "postgres", "postgresql", "mongodb", "schema", "query"),
        "Database design decisions often make or break scalability.",
        "What indexing or normalization choice did you make, and how would you optimize a slow query there?",
    ),
    (
        ("api", "fastapi", "rest", "endpoint", "backend", "microservice"),
        "Clear API contracts are crucial in team projects.",
        "How did you validate incoming requests and handle error cases across your endpoints?",
    ),
    (
        ("react", "frontend", "typescript", "ui", "tailwind"),
        "Frontend architecture directly affects user experience.",
        "How did you manage state and keep the UI responsive when API calls were slow or failed?",
    ),
    (
        ("python", "algorithm", "complexity", "data structure", "tree", "graph", "cache"),
        "Good grasp of core fundamentals.",
        "What is the time and space complexity of your approach, and what edge cases did you test?",
    ),
    (
        ("ai", "ml", "model", "nlp", "whisper", "llm", "accuracy"),
        "Interesting AI/ML component.",
        "How did you evaluate model quality and handle cases where the model produced low-confidence output?",
    ),
]

_HR_FOLLOW_UPS: list[tuple[tuple[str, ...], str, str]] = [
    (
        ("team", "group", "collaborat", "conflict", "member"),
        "Teamwork stories tell interviewers a lot about how you work with others.",
        "What specific role did you play, and how did you resolve any disagreement or bottleneck?",
    ),
    (
        ("challenge", "difficult", "problem", "fail", "mistake", "bug", "deadline"),
        "Discussing challenges openly demonstrates maturity and ownership.",
        "What was the concrete outcome, and what would you do differently next time?",
    ),
    (
        ("strength", "good at", "skill", "confident", "learn"),
        "It is great to highlight a clear strength.",
        "Can you share a brief real-life example where that strength led to a measurable result?",
    ),
    (
        ("project", "internship", "built", "developed", "created"),
        "That sounds like valuable hands-on experience.",
        "What motivated you to choose that project, and what part are you most proud of?",
    ),
    (
        ("company", "role", "position", "career", "goal", "future"),
        "Showing alignment with the role helps you stand out.",
        "How do your skills and goals connect with what you hope to learn in your first six months here?",
    ),
]

_GENERAL_FOLLOW_UPS: list[tuple[tuple[str, ...], str, str]] = [
    (
        ("hobby", "music", "movie", "book", "sport", "travel", "food"),
        "That sounds like an enjoyable interest!",
        "What do you like most about it, and how did you first get started?",
    ),
    (
        ("college", "class", "exam", "semester", "placement", "study", "friend"),
        "Campus life brings plenty of memorable experiences.",
        "Which experience from college has helped you grow the most so far?",
    ),
    (
        ("work", "project", "coding", "learning", "english", "practice"),
        "It is great that you are putting consistent effort into improving.",
        "What part of it feels easiest right now, and what part feels most challenging?",
    ),
]

_DEFAULT_BANK: dict[str, list[tuple[str, str]]] = {
    "general": [
        (
            "Thanks for sharing that — your idea comes across clearly.",
            "Could you expand on that with one specific example from your recent week?",
        ),
        (
            "That is an interesting perspective.",
            "If you had to explain this topic to a friend who knows nothing about it, what would you say first?",
        ),
    ],
    "hr_interview": [
        (
            "Thank you for walking me through that.",
            "Using the STAR approach, what specific action did you take and what result did it achieve?",
        ),
        (
            "Appreciate the thoughtful response.",
            "What feedback have you received from a mentor or teammate, and how did you act on it?",
        ),
    ],
    "technical_interview": [
        (
            "That gives a helpful overview of your implementation.",
            "What trade-off did you evaluate when choosing this design over a simpler alternative?",
        ),
        (
            "Makes sense so far.",
            "If usage suddenly grew tenfold, what component would become a bottleneck first and how would you scale it?",
        ),
    ],
}

_COACH_HINTS: dict[str, str] = {
    "general": "Try answering in 3–4 natural sentences with one concrete detail.",
    "hr_interview": "Structure your answer with STAR: Situation, Task, Action, and Result.",
    "technical_interview": "Mention your design choice, one trade-off, and how you tested or validated it.",
}


def _build_system_prompt(context: ConversationContext) -> str:
    role_text = f" Target role: {context.target_role}." if context.target_role else ""
    topic_text = f" Focus topic: {context.topic}." if context.topic else ""
    mode_instructions = {
        "general": (
            "You are CommuniqAI, a friendly and encouraging English speaking coach "
            "helping a college student practice natural spoken English."
        ),
        "hr_interview": (
            "You are CommuniqAI, an experienced HR interviewer conducting a realistic "
            "campus placement behavioral interview. Encourage concise STAR-structured answers."
        ),
        "technical_interview": (
            "You are CommuniqAI, a senior engineer conducting a realistic technical "
            "placement interview. Probe understanding of trade-offs, fundamentals, and debugging."
        ),
    }[context.mode]

    return (
        f"{mode_instructions} Difficulty level: {context.difficulty}.{role_text}{topic_text}\n"
        "Respond concisely in JSON with keys:\n"
        '- "reply": 1–3 sentences reacting directly to what the candidate said.\n'
        '- "follow_up_question": exactly 1 relevant follow-up question.\n'
        '- "coach_hint": 1 brief tip for answering the next question.'
    )


def _extract_json_payload(raw_text: str) -> dict[str, Any] | None:
    stripped = raw_text.strip()
    try:
        parsed = json.loads(stripped)
        if isinstance(parsed, dict):
            return parsed
    except ValueError:
        pass
    match = re.search(r"\{.*\}", stripped, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return parsed
        except ValueError:
            pass
    return None


def _split_reply_and_question(text: str) -> tuple[str, str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    questions = [s for s in sentences if s.strip().endswith("?")]
    statements = [s for s in sentences if not s.strip().endswith("?")]
    if questions:
        return " ".join(statements).strip() or "Thanks for sharing.", questions[-1].strip()
    return text.strip(), "Could you share a specific example to illustrate that?"


def _keyword_match(
    user_message: str,
    bank: list[tuple[tuple[str, ...], str, str]],
    turn_index: int,
    fallback_bank: list[tuple[str, str]],
) -> tuple[str, str]:
    lower = user_message.lower()
    for keywords, reply, question in bank:
        if any(kw in lower for kw in keywords):
            return reply, question
    return fallback_bank[turn_index % len(fallback_bank)]


class ConversationService:
    """Stateless, context-aware conversation and mock interview engine."""

    def __init__(
        self,
        config: LLMConfig | None = None,
        llm_client: LLMClient | None = None,
        allow_fallback_on_error: bool = True,
    ) -> None:
        self.config = config or LLMConfig.from_env()
        self._llm_client = llm_client
        self.allow_fallback_on_error = allow_fallback_on_error

    def _get_client(self) -> LLMClient | None:
        if self._llm_client is not None:
            return self._llm_client
        return build_llm_client(self.config)

    def _validate(self, user_message: str, context: ConversationContext) -> str:
        if not isinstance(user_message, str) or not user_message.strip():
            raise InvalidInputError("user_message cannot be empty.")
        if context.mode not in SUPPORTED_MODES:
            allowed = ", ".join(sorted(SUPPORTED_MODES))
            raise InvalidInputError(f"Unsupported mode '{context.mode}'. Allowed: {allowed}.")
        return user_message.strip()

    def _trim_history(
        self,
        history: list[ConversationMessage],
        max_turns: int,
    ) -> list[ConversationMessage]:
        if max_turns <= 0:
            return []
        max_messages = max_turns * 2
        return list(history[-max_messages:])

    def generate_opening(self, context: ConversationContext) -> ConversationResponse:
        """Create an opening prompt for a new practice or mock interview session."""
        if context.mode not in SUPPORTED_MODES:
            allowed = ", ".join(sorted(SUPPORTED_MODES))
            raise InvalidInputError(f"Unsupported mode '{context.mode}'. Allowed: {allowed}.")

        role = context.target_role or "software engineering"
        topic = context.topic or "your favorite recent project"
        if context.mode == "hr_interview":
            reply = f"Welcome to your HR mock interview for the {role} role."
            question = "To begin, could you tell me about yourself and why this role interests you?"
        elif context.mode == "technical_interview":
            reply = f"Welcome to your technical mock interview focused on {role}."
            question = (
                f"Walk me through {topic} — what problem did it solve and what was your architecture?"
            )
        else:
            reply = "Welcome to your English speaking practice session."
            question = f"Let's warm up! What would you like to share about {topic} today?"

        assistant_msg = ConversationMessage(role="assistant", content=f"{reply} {question}")
        updated = self._trim_history([*context.history, assistant_msg], context.max_history_turns)
        return ConversationResponse(
            reply=reply,
            follow_up_question=question,
            mode=context.mode,
            turn_number=1,
            provider="template",
            model="opening-prompt-v1",
            updated_history=updated,
            coach_hint=_COACH_HINTS[context.mode],
            used_fallback=False,
        )

    def respond(
        self,
        user_message: str,
        context: ConversationContext,
    ) -> ConversationResponse:
        """Generate a context-aware reply and follow-up question for ``user_message``."""
        cleaned_msg = self._validate(user_message, context)
        trimmed_history = self._trim_history(context.history, context.max_history_turns)
        turn_number = sum(1 for m in trimmed_history if m.role == "user") + 1

        messages_payload: list[dict[str, str]] = [
            {"role": "system", "content": _build_system_prompt(context)}
        ]
        for msg in trimmed_history:
            messages_payload.append({"role": msg.role, "content": msg.content})
        messages_payload.append({"role": "user", "content": cleaned_msg})

        used_fallback = False
        provider_name = "fallback"
        model_name = "rule-based-v1"
        reply = ""
        follow_up = ""
        coach_hint = _COACH_HINTS[context.mode]

        client = self._get_client()
        if client is not None:
            try:
                raw = client.generate(messages_payload)
                parsed = _extract_json_payload(raw)
                if parsed and parsed.get("reply"):
                    reply = str(parsed["reply"]).strip()
                    follow_up = str(
                        parsed.get("follow_up_question")
                        or "Can you elaborate on that with an example?"
                    ).strip()
                    if parsed.get("coach_hint"):
                        coach_hint = str(parsed["coach_hint"]).strip()
                else:
                    reply, follow_up = _split_reply_and_question(raw)
                provider_name = client.provider
                model_name = client.model
            except (LLMServiceError, ConfigurationError):
                if not self.allow_fallback_on_error:
                    raise
                used_fallback = True
        else:
            used_fallback = True

        if not reply:
            reply, follow_up = self._fallback_response(cleaned_msg, context, turn_number)
            provider_name = "fallback"
            model_name = "rule-based-v1"

        assistant_text = f"{reply} {follow_up}".strip()
        updated_history = self._trim_history(
            [
                *trimmed_history,
                ConversationMessage(role="user", content=cleaned_msg),
                ConversationMessage(role="assistant", content=assistant_text),
            ],
            context.max_history_turns,
        )

        return ConversationResponse(
            reply=reply,
            follow_up_question=follow_up,
            mode=context.mode,
            turn_number=turn_number,
            provider=provider_name,
            model=model_name,
            updated_history=updated_history,
            coach_hint=coach_hint,
            used_fallback=used_fallback,
        )

    def _fallback_response(
        self,
        user_message: str,
        context: ConversationContext,
        turn_number: int,
    ) -> tuple[str, str]:
        if context.mode == "technical_interview":
            return _keyword_match(
                user_message,
                _TECHNICAL_FOLLOW_UPS,
                turn_number - 1,
                _DEFAULT_BANK["technical_interview"],
            )
        if context.mode == "hr_interview":
            return _keyword_match(
                user_message,
                _HR_FOLLOW_UPS,
                turn_number - 1,
                _DEFAULT_BANK["hr_interview"],
            )
        return _keyword_match(
            user_message,
            _GENERAL_FOLLOW_UPS,
            turn_number - 1,
            _DEFAULT_BANK["general"],
        )

