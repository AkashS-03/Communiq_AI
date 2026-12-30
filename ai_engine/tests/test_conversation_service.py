"""Unit tests for Phase 5: ConversationService."""

from __future__ import annotations

import json
import unittest

from ai_engine.config import LLMConfig
from ai_engine.exceptions import InvalidInputError
from ai_engine.schemas import ConversationContext, ConversationMessage
from ai_engine.services.conversation_service import ConversationService


class _StubLLMClient:
    provider = "stub"
    model = "stub-1"

    def __init__(self, response_text: str) -> None:
        self.response_text = response_text
        self.received_messages: list[dict[str, str]] = []

    def generate(self, messages: list[dict[str, str]]) -> str:
        self.received_messages = messages
        return self.response_text


class TestConversationService(unittest.TestCase):
    def test_technical_interview_fallback_is_keyword_aware(self) -> None:
        service = ConversationService(LLMConfig(provider="fallback"))
        ctx = ConversationContext(mode="technical_interview", target_role="Backend Engineer")
        res = service.respond("I deployed our FastAPI service with Docker and PostgreSQL.", ctx)
        self.assertTrue(res.used_fallback)
        self.assertEqual(res.mode, "technical_interview")
        self.assertEqual(res.turn_number, 1)
        self.assertTrue(res.follow_up_question.endswith("?"))
        self.assertEqual(len(res.updated_history), 2)
        self.assertIn("container", res.reply.lower())

    def test_hr_interview_maintains_history_context(self) -> None:
        service = ConversationService(LLMConfig(provider="fallback"))
        ctx = ConversationContext(
            mode="hr_interview",
            target_role="Software Trainee",
            history=[
                ConversationMessage(role="assistant", content="Tell me about yourself."),
                ConversationMessage(role="user", content="I am a final-year CS student."),
            ],
        )
        res = service.respond("We faced a tough team conflict right before the deadline.", ctx)
        self.assertEqual(res.turn_number, 2)
        self.assertEqual(len(res.updated_history), 4)
        self.assertTrue(res.follow_up_question.endswith("?"))
        self.assertIn("STAR", res.coach_hint or "")

    def test_general_practice_opening_and_turn(self) -> None:
        service = ConversationService(LLMConfig(provider="fallback"))
        ctx = ConversationContext(mode="general", topic="favorite books")
        opening = service.generate_opening(ctx)
        self.assertEqual(opening.mode, "general")
        self.assertTrue(opening.follow_up_question.endswith("?"))
        self.assertEqual(len(opening.updated_history), 1)

        ctx.history = opening.updated_history
        reply = service.respond("I enjoy reading science fiction books in my free time.", ctx)
        self.assertEqual(reply.turn_number, 1)
        self.assertEqual(len(reply.updated_history), 3)

    def test_llm_client_json_parsing_and_history_passing(self) -> None:
        stub = _StubLLMClient(
            json.dumps(
                {
                    "reply": "Strong explanation of your caching layer.",
                    "follow_up_question": "How do you handle cache invalidation when data updates?",
                    "coach_hint": "Explain one trade-off clearly.",
                }
            )
        )
        service = ConversationService(llm_client=stub)
        ctx = ConversationContext(mode="technical_interview", target_role="SDE Intern")
        res = service.respond("I added Redis caching to reduce database load.", ctx)
        self.assertFalse(res.used_fallback)
        self.assertEqual(res.provider, "stub")
        self.assertEqual(res.reply, "Strong explanation of your caching layer.")
        self.assertIn("invalidation", res.follow_up_question)
        self.assertEqual(stub.received_messages[0]["role"], "system")
        self.assertEqual(stub.received_messages[-1]["role"], "user")

    def test_rejects_empty_message_and_bad_mode(self) -> None:
        service = ConversationService(LLMConfig(provider="fallback"))
        with self.assertRaises(InvalidInputError):
            service.respond("", ConversationContext(mode="general"))
        with self.assertRaises(InvalidInputError):
            service.respond("Hello", ConversationContext(mode="invalid_mode"))


if __name__ == "__main__":
    unittest.main()

