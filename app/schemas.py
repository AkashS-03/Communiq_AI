from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from .ai import Analysis

Difficulty = Literal["beginner", "intermediate", "advanced"]
InterviewType = Literal["behavioral", "technical", "hr", "leadership"]
AnalyticsRange = Literal["7d", "30d", "90d", "all"]


class Register(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime


class UserOut(Out):
    email: str
    name: str


class ProfileUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class PasswordChange(BaseModel):
    currentPassword: str = Field(min_length=1, max_length=128)
    newPassword: str = Field(min_length=8, max_length=128)


class PasswordChangeOut(BaseModel):
    success: bool = True
    reauthRequired: bool = True


class SessionIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class SessionOut(Out):
    title: str
    status: str


class FeedbackOut(Analysis):
    session_id: str
    created_at: datetime


class Point(BaseModel):
    session_id: str
    date: datetime
    overall_score: float


class Progress(BaseModel):
    total_sessions: int
    completed_sessions: int
    average_score: float | None
    trend: list[Point]


# ---------------------------------------------------------------------------
# Frontend-aligned Conversation, Interview, Feedback & Analytics schemas
# ---------------------------------------------------------------------------


class SkillScoresOut(BaseModel):
    overall: float | None = None
    grammar: float | None = None
    vocabulary: float | None = None
    fluency: float | None = None
    clarity: float | None = None
    structure: float | None = None


class PracticeSessionSummaryOut(BaseModel):
    id: str
    title: str
    category: Literal["conversation", "interview"]
    topic: str
    difficulty: Difficulty
    createdAt: str
    durationSeconds: int
    turnCount: int
    scores: SkillScoresOut
    status: Literal["completed", "in_progress"]


class ConversationTopicOut(BaseModel):
    id: str
    title: str
    category: str
    description: str
    difficulty: Difficulty
    suggestedPrompts: list[str]
    estimatedMinutes: int


class SpeakingTurnOut(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    text: str
    transcript: str | None = None
    audioUrl: str | None = None
    durationSeconds: float | None = None
    timestamp: str
    quickTip: str | None = None


class ConversationStartIn(BaseModel):
    topicId: str = Field(min_length=1, max_length=100)
    difficulty: Difficulty = "intermediate"


class ConversationSessionOut(BaseModel):
    id: str
    topicId: str
    topicTitle: str
    difficulty: Difficulty
    startedAt: str
    status: Literal["in_progress", "completed"]
    turns: list[SpeakingTurnOut]


class ConversationTextTurnIn(BaseModel):
    sessionId: str | None = None
    text: str = Field(min_length=1, max_length=5000)


class ConversationTurnPairOut(BaseModel):
    userTurn: SpeakingTurnOut
    assistantTurn: SpeakingTurnOut


class InterviewConfigIn(BaseModel):
    roleTitle: str = Field(min_length=1, max_length=120)
    interviewType: InterviewType = "behavioral"
    difficulty: Difficulty = "intermediate"
    questionCount: int = Field(default=4, ge=1, le=5)


class InterviewQuestionOut(BaseModel):
    id: str
    index: int
    prompt: str
    category: str
    focusHint: str
    recommendedSeconds: int


class InterviewAnswerRecordOut(BaseModel):
    questionId: str
    transcript: str
    audioUrl: str | None = None
    durationSeconds: float
    submittedAt: str
    scoreSnapshot: SkillScoresOut | None = None
    briefNote: str | None = None


class InterviewSessionOut(BaseModel):
    id: str
    config: InterviewConfigIn
    startedAt: str
    status: Literal["in_progress", "completed"]
    questions: list[InterviewQuestionOut]
    answers: list[InterviewAnswerRecordOut]


class FeedbackCorrectionOut(BaseModel):
    id: str
    category: Literal["grammar", "vocabulary", "fluency", "clarity", "structure"]
    original: str
    suggested: str
    explanation: str
    severity: Literal["info", "warning"]


class FeedbackReportOut(BaseModel):
    sessionId: str
    sessionTitle: str
    category: Literal["conversation", "interview"]
    completedAt: str
    durationSeconds: int
    scores: SkillScoresOut
    summary: str
    strengths: list[str]
    areasToImprove: list[str]
    corrections: list[FeedbackCorrectionOut]
    transcriptTurns: list[SpeakingTurnOut]
    isMock: bool = False
    caveat: str | None = None


class ProgressPointOut(BaseModel):
    date: str
    label: str
    overall: float | None = None
    grammar: float | None = None
    vocabulary: float | None = None
    fluency: float | None = None
    sessions: int
    minutes: int


class DashboardSummaryOut(BaseModel):
    totalSessions: int
    weeklySessionsCompleted: int
    weeklyGoalSessions: int
    streakDays: int
    averageScore: float | None = None
    grammarScore: float | None = None
    vocabularyScore: float | None = None
    fluencyScore: float | None = None
    scoreDeltaPercent: float | None = None
    recentSessions: list[PracticeSessionSummaryOut]
    progressSeries: list[ProgressPointOut]


class CategoryBreakdownOut(BaseModel):
    category: str
    sessions: int
    averageScore: float | None = None
    totalMinutes: int
    trendDelta: float | None = None


class AnalyticsDeltasOut(BaseModel):
    overall: float | None = None
    grammar: float | None = None
    vocabulary: float | None = None
    fluency: float | None = None
    sessions: int


class WeeklyVolumeOut(BaseModel):
    week: str
    conversation: int
    interview: int


class AnalyticsSummaryOut(BaseModel):
    range: AnalyticsRange
    totalSessions: int
    totalMinutes: int
    averageWpm: float | None = None
    fillerWordRate: float | None = None
    averageScore: float | None = None
    grammarScore: float | None = None
    vocabularyScore: float | None = None
    fluencyScore: float | None = None
    deltas: AnalyticsDeltasOut
    trendSeries: list[ProgressPointOut]
    categoryBreakdown: list[CategoryBreakdownOut]
    weeklyVolume: list[WeeklyVolumeOut]
