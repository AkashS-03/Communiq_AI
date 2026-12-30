/**
 * =============================================================================
 * Mock Fixture Adapter (Independent Frontend Testing Only)
 * =============================================================================
 *
 * Returns canned fixture responses when `VITE_USE_MOCK_API=true`.
 * IMPORTANT: No AI/NLP analysis is performed in the frontend — all scores,
 * transcripts, and suggestions below are static demo fixtures simulating
 * backend responses so every page and flow can be tested independently.
 */

import type {
  AnalyticsRange,
  AnalyticsSummary,
  AudioUploadPayload,
  AuthSession,
  ChangePasswordPayload,
  ConversationSession,
  ConversationTopic,
  DashboardSummary,
  DifficultyLevel,
  FeedbackReport,
  InterviewAnswerRecord,
  InterviewConfig,
  InterviewQuestion,
  InterviewSession,
  LoginPayload,
  PracticeSessionSummary,
  ProgressPoint,
  RegisterPayload,
  SpeakingTurn,
  UpdateProfilePayload,
  UserProfile,
} from '@/types';
import { ApiError } from './httpClient';

const MOCK_USER_KEY = 'communiqai_mock_user';
const MOCK_TOKEN = 'mock-session-token-demo';

const DEFAULT_USER: UserProfile = {
  id: 'user-demo-01',
  fullName: 'Ananya Sharma',
  email: 'ananya.sharma@example.com',
  targetRole: 'Product Analyst',
  proficiencyLevel: 'Upper-Intermediate',
  weeklyGoalSessions: 5,
  bio: 'Preparing for cross-functional product interviews and sharpening executive storytelling.',
  createdAt: '2026-09-14T10:00:00.000Z',
  streakDays: 6,
  totalMinutesPracticed: 428,
  preferences: {
    emailNotifications: true,
    weeklySummary: true,
    autoPlayCoachReplies: false,
    showLiveTranscript: true,
    highContrastFocus: false,
    preferredAudioDeviceId: 'default',
  },
};

function readMockUser(): UserProfile {
  try {
    const raw = localStorage.getItem(MOCK_USER_KEY);
    if (raw) return JSON.parse(raw) as UserProfile;
  } catch {
    // Fallback to default
  }
  return DEFAULT_USER;
}

function writeMockUser(user: UserProfile): void {
  try {
    localStorage.setItem(MOCK_USER_KEY, JSON.stringify(user));
  } catch {
    // Ignore storage issues
  }
}

function delay(ms = 320): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

const TOPICS: ConversationTopic[] = [
  {
    id: 'topic-standup',
    title: 'Daily Team Standup Update',
    category: 'Workplace',
    description:
      'Practice giving a concise, structured update on progress, blockers, and next steps to your team.',
    difficulty: 'beginner',
    suggestedPrompts: [
      'What did you accomplish yesterday?',
      'Any dependencies slowing down today’s milestone?',
    ],
    estimatedMinutes: 8,
  },
  {
    id: 'topic-stakeholder',
    title: 'Stakeholder Pitch & Alignment',
    category: 'Leadership',
    description:
      'Present a product proposal, defend prioritization choices, and respond calmly to tough questions.',
    difficulty: 'intermediate',
    suggestedPrompts: [
      'Walk me through why this initiative matters right now.',
      'How will you measure success in the first 60 days?',
    ],
    estimatedMinutes: 12,
  },
  {
    id: 'topic-negotiation',
    title: 'Salary & Offer Negotiation',
    category: 'Career',
    description:
      'Navigate a compensation conversation professionally while keeping rapport strong and points concrete.',
    difficulty: 'advanced',
    suggestedPrompts: [
      'What compensation range are you targeting for this role?',
      'How do you justify adjusting the base package?',
    ],
    estimatedMinutes: 15,
  },
  {
    id: 'topic-conflict',
    title: 'Resolving a Team Disagreement',
    category: 'Collaboration',
    description:
      'De-escalate conflicting priorities between engineering and design while keeping focus on user outcomes.',
    difficulty: 'intermediate',
    suggestedPrompts: [
      'How would you open the conversation so both sides feel heard?',
      'What compromise would keep the launch date realistic?',
    ],
    estimatedMinutes: 10,
  },
  {
    id: 'topic-networking',
    title: 'Conference Networking Intro',
    category: 'Everyday',
    description:
      'Deliver a memorable 30-second introduction and keep a natural professional conversation flowing.',
    difficulty: 'beginner',
    suggestedPrompts: [
      'Tell me a bit about what you are working on lately.',
      'What brought you to this event today?',
    ],
    estimatedMinutes: 6,
  },
  {
    id: 'topic-retro',
    title: 'Post-Incident Retrospective',
    category: 'Technical',
    description:
      'Communicate root causes clearly without blame, outlining preventive actions and timelines.',
    difficulty: 'advanced',
    suggestedPrompts: [
      'Walk through the timeline of what occurred and when impact ended.',
      'Which systemic safeguard will prevent this from recurring?',
    ],
    estimatedMinutes: 14,
  },
];

const PROGRESS_SERIES_ALL: ProgressPoint[] = [
  { date: '2026-10-08', label: 'Oct 8', overall: 71, grammar: 73, vocabulary: 69, fluency: 70, sessions: 2, minutes: 24 },
  { date: '2026-10-20', label: 'Oct 20', overall: 73, grammar: 75, vocabulary: 71, fluency: 73, sessions: 3, minutes: 35 },
  { date: '2026-11-02', label: 'Nov 2', overall: 76, grammar: 78, vocabulary: 74, fluency: 75, sessions: 2, minutes: 28 },
  { date: '2026-11-15', label: 'Nov 15', overall: 78, grammar: 80, vocabulary: 76, fluency: 77, sessions: 4, minutes: 52 },
  { date: '2026-11-28', label: 'Nov 28', overall: 80, grammar: 82, vocabulary: 79, fluency: 79, sessions: 3, minutes: 41 },
  { date: '2026-12-08', label: 'Dec 8', overall: 82, grammar: 84, vocabulary: 80, fluency: 81, sessions: 4, minutes: 54 },
  { date: '2026-12-16', label: 'Dec 16', overall: 84, grammar: 86, vocabulary: 82, fluency: 83, sessions: 5, minutes: 63 },
  { date: '2026-12-23', label: 'Dec 23', overall: 85, grammar: 87, vocabulary: 84, fluency: 84, sessions: 3, minutes: 42 },
  { date: '2026-12-29', label: 'Dec 29', overall: 87, grammar: 89, vocabulary: 85, fluency: 87, sessions: 4, minutes: 56 },
];

const MOCK_SESSIONS: PracticeSessionSummary[] = [
  {
    id: 'sess-101',
    title: 'Product Analyst — Behavioral Round',
    category: 'interview',
    topic: 'Behavioral Interview',
    difficulty: 'intermediate',
    createdAt: '2026-12-29T17:15:00.000Z',
    durationSeconds: 1080,
    turnCount: 5,
    scores: { overall: 87, grammar: 89, vocabulary: 85, fluency: 87, clarity: 88, structure: 86 },
    status: 'completed',
  },
  {
    id: 'sess-102',
    title: 'Stakeholder Pitch & Alignment',
    category: 'conversation',
    topic: 'Leadership',
    difficulty: 'intermediate',
    createdAt: '2026-12-27T14:40:00.000Z',
    durationSeconds: 780,
    turnCount: 8,
    scores: { overall: 84, grammar: 86, vocabulary: 83, fluency: 82, clarity: 85, structure: 84 },
    status: 'completed',
  },
  {
    id: 'sess-103',
    title: 'Frontend Engineer — Technical Screen',
    category: 'interview',
    topic: 'Technical Interview',
    difficulty: 'advanced',
    createdAt: '2026-12-24T11:20:00.000Z',
    durationSeconds: 1320,
    turnCount: 6,
    scores: { overall: 82, grammar: 85, vocabulary: 84, fluency: 78, clarity: 81, structure: 82 },
    status: 'completed',
  },
  {
    id: 'sess-104',
    title: 'Resolving a Team Disagreement',
    category: 'conversation',
    topic: 'Collaboration',
    difficulty: 'intermediate',
    createdAt: '2026-12-21T09:05:00.000Z',
    durationSeconds: 660,
    turnCount: 6,
    scores: { overall: 80, grammar: 83, vocabulary: 78, fluency: 79, clarity: 81, structure: 79 },
    status: 'completed',
  },
  {
    id: 'sess-105',
    title: 'Daily Team Standup Update',
    category: 'conversation',
    topic: 'Workplace',
    difficulty: 'beginner',
    createdAt: '2026-12-17T08:50:00.000Z',
    durationSeconds: 480,
    turnCount: 5,
    scores: { overall: 78, grammar: 81, vocabulary: 75, fluency: 77, clarity: 80, structure: 76 },
    status: 'completed',
  },
  {
    id: 'sess-106',
    title: 'HR Screening — Culture & Goals',
    category: 'interview',
    topic: 'HR Interview',
    difficulty: 'beginner',
    createdAt: '2026-12-12T16:10:00.000Z',
    durationSeconds: 900,
    turnCount: 5,
    scores: { overall: 76, grammar: 79, vocabulary: 74, fluency: 75, clarity: 78, structure: 74 },
    status: 'completed',
  },
];

const MOCK_REPORTS: Record<string, FeedbackReport> = {
  'sess-101': {
    sessionId: 'sess-101',
    sessionTitle: 'Product Analyst — Behavioral Round',
    category: 'interview',
    completedAt: '2026-12-29T17:15:00.000Z',
    durationSeconds: 1080,
    scores: { overall: 87, grammar: 89, vocabulary: 85, fluency: 87, clarity: 88, structure: 86 },
    summary:
      'Strong STAR-formatted stories with measurable outcomes. Your pacing stayed steady across follow-up prompts, with minor opportunities to tighten transitional phrases and replace repetitive verbs.',
    strengths: [
      'Consistent STAR structure with clear metrics on conversion lift.',
      'Confident tone and natural pause timing between key ideas.',
      'High grammatical accuracy across past-tense narrative sentences.',
    ],
    areasToImprove: [
      'Trim opening context so you reach the key action within 25 seconds.',
      'Vary transitional phrases instead of repeating "basically" and "so yeah".',
      'Quantify team collaboration impact alongside individual ownership.',
    ],
    corrections: [
      {
        id: 'cor-1',
        category: 'fluency',
        original: 'So basically, we was trying to figure out why users dropped off.',
        suggested: 'We investigated why users were dropping off during onboarding.',
        explanation:
          'Fixes subject-verb agreement ("we were" vs "we was") and removes filler words for a more executive opening.',
        severity: 'warning',
      },
      {
        id: 'cor-2',
        category: 'vocabulary',
        original: 'The change made a really big difference in our numbers.',
        suggested: 'The change drove a 14% lift in activation within three weeks.',
        explanation:
          'Replacing general modifiers ("really big") with precise metrics increases credibility in interviews.',
        severity: 'info',
      },
      {
        id: 'cor-3',
        category: 'grammar',
        original: 'After I shared the dashboard, everyone agree to move ahead.',
        suggested: 'After I shared the dashboard, everyone agreed to move ahead.',
        explanation:
          'Keep verb tense consistent in past-tense storytelling ("agreed").',
        severity: 'warning',
      },
    ],
    transcriptTurns: [
      {
        id: 't-1',
        role: 'assistant',
        text: 'Tell me about a time you used data to persuade a skeptical stakeholder.',
        timestamp: '2026-12-29T17:02:00.000Z',
      },
      {
        id: 't-2',
        role: 'user',
        text: 'So basically, we was trying to figure out why users dropped off at step three of checkout. I built a funnel breakdown showing mobile users abandoned the form when address autofill failed. After I shared the dashboard, everyone agree to move ahead with a lightweight fix, and the change made a really big difference in our numbers.',
        transcript:
          'So basically, we was trying to figure out why users dropped off at step three of checkout. I built a funnel breakdown showing mobile users abandoned the form when address autofill failed. After I shared the dashboard, everyone agree to move ahead with a lightweight fix, and the change made a really big difference in our numbers.',
        durationSeconds: 42,
        timestamp: '2026-12-29T17:03:05.000Z',
      },
      {
        id: 't-3',
        role: 'assistant',
        text: 'Good outcome. What pushback did you receive initially, and how did you address it?',
        timestamp: '2026-12-29T17:03:20.000Z',
      },
      {
        id: 't-4',
        role: 'user',
        text: 'The engineering lead worried about sprint scope. I partnered with them to isolate the change to a two-day experiment behind a feature flag, which lowered delivery risk while still validating the hypothesis.',
        transcript:
          'The engineering lead worried about sprint scope. I partnered with them to isolate the change to a two-day experiment behind a feature flag, which lowered delivery risk while still validating the hypothesis.',
        durationSeconds: 31,
        timestamp: '2026-12-29T17:04:12.000Z',
      },
    ],
  },
  'sess-102': {
    sessionId: 'sess-102',
    sessionTitle: 'Stakeholder Pitch & Alignment',
    category: 'conversation',
    completedAt: '2026-12-27T14:40:00.000Z',
    durationSeconds: 780,
    scores: { overall: 84, grammar: 86, vocabulary: 83, fluency: 82, clarity: 85, structure: 84 },
    summary:
      'Clear value proposition and diplomatic framing during Q&A. Consider adding brief summary signposts before transitioning from problem statement to roadmap ask.',
    strengths: [
      'Calm, empathetic phrasing when addressing stakeholder concerns.',
      'Good business vocabulary around ROI, sequencing, and trade-offs.',
      'Well-paced delivery with clear articulation.',
    ],
    areasToImprove: [
      'State the decision you need within the first 20 seconds.',
      'Reduce mid-sentence restarts during complex trade-off explanations.',
    ],
    corrections: [
      {
        id: 'cor-201',
        category: 'clarity',
        original: 'I think maybe we could possibly postpone the reporting tab.',
        suggested: 'I recommend deferring the reporting tab to Q2.',
        explanation:
          'Removing stacked hedges makes your recommendation clear and actionable.',
        severity: 'info',
      },
      {
        id: 'cor-202',
        category: 'grammar',
        original: 'This give us enough room to ship onboarding first.',
        suggested: 'This gives us enough capacity to ship onboarding first.',
        explanation:
          'Third-person singular subjects require "-s" on present-tense verbs ("gives").',
        severity: 'warning',
      },
    ],
    transcriptTurns: [
      {
        id: 't-201',
        role: 'assistant',
        text: 'Why should we prioritize onboarding improvements over the new reporting tab?',
        timestamp: '2026-12-27T14:28:00.000Z',
      },
      {
        id: 't-202',
        role: 'user',
        text: 'I think maybe we could possibly postpone the reporting tab. This give us enough room to ship onboarding first, which directly impacts weekly retention for every new cohort.',
        transcript:
          'I think maybe we could possibly postpone the reporting tab. This give us enough room to ship onboarding first, which directly impacts weekly retention for every new cohort.',
        durationSeconds: 26,
        timestamp: '2026-12-27T14:29:00.000Z',
      },
    ],
  },
};

function buildGenericReport(summary: PracticeSessionSummary): FeedbackReport {
  return {
    sessionId: summary.id,
    sessionTitle: summary.title,
    category: summary.category,
    completedAt: summary.createdAt,
    durationSeconds: summary.durationSeconds,
    scores: summary.scores,
    summary:
      'Demo feedback fixture: Your structure and articulation show steady progress. Connect the live backend AI/ML service to generate real speech-specific evaluations.',
    strengths: [
      'Clear intent and logical sequencing across turns.',
      'Polite, professional tone suitable for workplace communication.',
    ],
    areasToImprove: [
      'Continue expanding topic-specific vocabulary.',
      'Keep answers focused with a concise closing takeaway.',
    ],
    corrections: [
      {
        id: `cor-${summary.id}-1`,
        category: 'structure',
        original: 'We did a couple things and it worked out pretty nicely.',
        suggested: 'We prioritized two targeted fixes, cutting resolution time by 20%.',
        explanation: 'Lead with concrete actions and measurable results.',
        severity: 'info',
      },
    ],
    transcriptTurns: [
      {
        id: `tr-${summary.id}-1`,
        role: 'assistant',
        text: `Let's explore "${summary.title}". How would you approach the opening step?`,
        timestamp: summary.createdAt,
      },
      {
        id: `tr-${summary.id}-2`,
        role: 'user',
        text: 'I would start by clarifying the primary goal, confirming expectations with everyone involved, and outlining a clear next step.',
        transcript:
          'I would start by clarifying the primary goal, confirming expectations with everyone involved, and outlining a clear next step.',
        durationSeconds: 24,
        timestamp: summary.createdAt,
      },
    ],
  };
}

const activeConversations = new Map<string, ConversationSession>();
const activeInterviews = new Map<string, InterviewSession>();
const sessionList: PracticeSessionSummary[] = [...MOCK_SESSIONS];

const COACH_FIXTURE_REPLIES = [
  {
    text: 'That gives helpful context. How would you explain the trade-offs if someone pushes back on your timeline?',
    quickTip: 'Mock hint: Try structuring your reply as Context → Decision → Next Step.',
  },
  {
    text: 'Good framing. Can you give a brief example of a measurable result or outcome from that approach?',
    quickTip: 'Mock hint: Concrete numbers help anchor your explanation.',
  },
  {
    text: 'Nice progression. To wrap up this scenario, summarize your main recommendation in one clear sentence.',
    quickTip: 'Mock hint: Keep your closing takeaway concise and action-oriented.',
  },
];

function generateInterviewQuestions(config: InterviewConfig): InterviewQuestion[] {
  const bank: Record<InterviewConfig['interviewType'], string[]> = {
    behavioral: [
      `Tell me about a challenging project you delivered as a ${config.roleTitle}. How did you navigate ambiguity?`,
      'Describe a time you received critical feedback. What did you change as a result?',
      'Walk me through a disagreement with a teammate and how you reached resolution.',
      'Share an example where you had to prioritize competing deadlines with limited resources.',
      'Tell me about a mistake you made and what process improvement came out of it.',
    ],
    technical: [
      `Walk me through the architecture or methodology behind a recent ${config.roleTitle} project.`,
      'How do you decide when to optimize for speed of delivery versus long-term maintainability?',
      'Describe a complex problem you diagnosed from incomplete signals.',
      'Explain a technical trade-off you communicated to a non-technical stakeholder.',
      'How do you validate quality before rolling out a high-impact change?',
    ],
    hr: [
      `What motivates you to pursue this ${config.roleTitle} opportunity right now?`,
      'How would your former colleagues describe your working style?',
      'What kind of team environment helps you do your best work?',
      'Where do you hope to grow professionally over the next two years?',
      'What questions do you have about our team culture or expectations?',
    ],
    leadership: [
      `Describe how you align diverse stakeholders around a shared ${config.roleTitle} vision.`,
      'Tell me about a time you mentored someone through a difficult stretch.',
      'How do you balance empowering your team with maintaining accountability?',
      'Share an example of saying no to an executive request while preserving trust.',
      'How do you communicate difficult organizational changes transparently?',
    ],
  };

  const prompts = bank[config.interviewType];
  return prompts.slice(0, Math.min(config.questionCount, prompts.length)).map((prompt, idx) => ({
    id: `q-${idx + 1}`,
    index: idx,
    prompt,
    category: config.interviewType.toUpperCase(),
    focusHint:
      idx === 0
        ? 'Aim for a 60–90s response covering situation, action, and result.'
        : 'Pause briefly to organize 2–3 clear supporting points.',
    recommendedSeconds: config.difficulty === 'advanced' ? 120 : 90,
  }));
}

export const mockAdapter = {
  async login(payload: LoginPayload): Promise<AuthSession> {
    await delay(420);
    if (!payload.email.trim() || !payload.password.trim()) {
      throw new ApiError({ message: 'Please enter both email and password.', status: 400 });
    }
    const existing = readMockUser();
    const user: UserProfile = {
      ...existing,
      email: payload.email.trim().toLowerCase(),
    };
    writeMockUser(user);
    return { token: MOCK_TOKEN, user };
  },

  async register(payload: RegisterPayload): Promise<AuthSession> {
    await delay(480);
    const user: UserProfile = {
      ...DEFAULT_USER,
      id: `user-${Date.now()}`,
      fullName: payload.fullName.trim(),
      email: payload.email.trim().toLowerCase(),
      targetRole: payload.targetRole.trim() || 'Communication Learner',
      proficiencyLevel: payload.proficiencyLevel,
      createdAt: new Date().toISOString(),
      streakDays: 1,
      totalMinutesPracticed: 0,
    };
    writeMockUser(user);
    return { token: MOCK_TOKEN, user };
  },

  async logout(): Promise<void> {
    await delay(150);
  },

  async getCurrentUser(): Promise<UserProfile> {
    await delay(200);
    return readMockUser();
  },

  async updateProfile(payload: UpdateProfilePayload): Promise<UserProfile> {
    await delay(320);
    const current = readMockUser();
    const updated: UserProfile = {
      ...current,
      ...payload,
      preferences: payload.preferences
        ? { ...current.preferences, ...payload.preferences }
        : current.preferences,
    };
    writeMockUser(updated);
    return updated;
  },

  async changePassword(payload: ChangePasswordPayload): Promise<{ success: boolean }> {
    await delay(350);
    if (payload.newPassword.length < 8) {
      throw new ApiError({ message: 'New password must be at least 8 characters.', status: 400 });
    }
    return { success: true };
  },

  async getDashboardSummary(): Promise<DashboardSummary> {
    await delay(300);
    const user = readMockUser();
    return {
      totalSessions: sessionList.length + 18,
      weeklySessionsCompleted: 4,
      weeklyGoalSessions: user.weeklyGoalSessions,
      streakDays: user.streakDays,
      averageScore: 84,
      grammarScore: 86,
      vocabularyScore: 82,
      fluencyScore: 83,
      scoreDeltaPercent: 7.4,
      recentSessions: sessionList.slice(0, 5),
      progressSeries: PROGRESS_SERIES_ALL.slice(-6),
    };
  },

  async getAnalyticsSummary(range: AnalyticsRange): Promise<AnalyticsSummary> {
    await delay(340);
    const seriesMap: Record<AnalyticsRange, ProgressPoint[]> = {
      '7d': PROGRESS_SERIES_ALL.slice(-2),
      '30d': PROGRESS_SERIES_ALL.slice(-4),
      '90d': PROGRESS_SERIES_ALL.slice(-7),
      all: PROGRESS_SERIES_ALL,
    };
    const multiplierMap: Record<AnalyticsRange, number> = {
      '7d': 0.25,
      '30d': 0.55,
      '90d': 0.85,
      all: 1,
    };
    const mult = multiplierMap[range];

    return {
      range,
      totalSessions: Math.max(4, Math.round(24 * mult)),
      totalMinutes: Math.max(48, Math.round(428 * mult)),
      averageWpm: 136,
      fillerWordRate: 2.4,
      averageScore: 84,
      grammarScore: 86,
      vocabularyScore: 82,
      fluencyScore: 83,
      deltas: {
        overall: range === '7d' ? 2.1 : 7.4,
        grammar: range === '7d' ? 1.8 : 6.2,
        vocabulary: range === '7d' ? 2.4 : 8.1,
        fluency: range === '7d' ? 2.9 : 8.5,
        sessions: range === '7d' ? 1 : 6,
      },
      trendSeries: seriesMap[range],
      categoryBreakdown: [
        { category: 'Behavioral Interviews', sessions: Math.max(1, Math.round(8 * mult)), averageScore: 86, totalMinutes: Math.round(145 * mult), trendDelta: 6 },
        { category: 'Technical Interviews', sessions: Math.max(1, Math.round(5 * mult)), averageScore: 82, totalMinutes: Math.round(108 * mult), trendDelta: 5 },
        { category: 'Leadership Conversations', sessions: Math.max(1, Math.round(6 * mult)), averageScore: 85, totalMinutes: Math.round(92 * mult), trendDelta: 8 },
        { category: 'Workplace Standups', sessions: Math.max(1, Math.round(5 * mult)), averageScore: 81, totalMinutes: Math.round(83 * mult), trendDelta: 4 },
      ],
      weeklyVolume: [
        { week: 'W1', conversation: 2, interview: 1 },
        { week: 'W2', conversation: 3, interview: 1 },
        { week: 'W3', conversation: 2, interview: 2 },
        { week: 'W4', conversation: 3, interview: 2 },
      ],
    };
  },

  async listConversationTopics(): Promise<ConversationTopic[]> {
    await delay(220);
    return TOPICS;
  },

  async startConversation(
    topicId: string,
    difficulty: DifficultyLevel,
  ): Promise<ConversationSession> {
    await delay(300);
    const topic = TOPICS.find((t) => t.id === topicId) ?? TOPICS[0];
    const session: ConversationSession = {
      id: `conv-${Date.now()}`,
      topicId: topic.id,
      topicTitle: topic.title,
      difficulty,
      startedAt: new Date().toISOString(),
      status: 'in_progress',
      turns: [
        {
          id: `turn-init-${Date.now()}`,
          role: 'assistant',
          text: `Welcome to "${topic.title}". ${topic.suggestedPrompts[0]} Take your time and respond using your microphone or text.`,
          timestamp: new Date().toISOString(),
        },
      ],
    };
    activeConversations.set(session.id, session);
    return structuredClone(session);
  },

  async submitConversationAudioTurn(
    sessionId: string,
    audio: AudioUploadPayload,
  ): Promise<{ userTurn: SpeakingTurn; assistantTurn: SpeakingTurn }> {
    await delay(650);
    const session = activeConversations.get(sessionId);
    const turnIdx = session ? Math.floor(session.turns.filter((t) => t.role === 'user').length) : 0;
    const reply = COACH_FIXTURE_REPLIES[turnIdx % COACH_FIXTURE_REPLIES.length];
    const audioUrl = URL.createObjectURL(audio.audioBlob);

    const userTurn: SpeakingTurn = {
      id: `turn-user-${Date.now()}`,
      role: 'user',
      text: '[Mock transcript returned by demo adapter — live speech-to-text requires backend integration.] I focused on aligning the team around user impact, shared the latest progress metrics, and outlined our next milestone clearly.',
      transcript:
        '[Mock transcript returned by demo adapter — live speech-to-text requires backend integration.] I focused on aligning the team around user impact, shared the latest progress metrics, and outlined our next milestone clearly.',
      audioUrl,
      durationSeconds: audio.durationSeconds,
      timestamp: new Date().toISOString(),
    };

    const assistantTurn: SpeakingTurn = {
      id: `turn-ai-${Date.now() + 1}`,
      role: 'assistant',
      text: reply.text,
      quickTip: reply.quickTip,
      timestamp: new Date().toISOString(),
    };

    if (session) {
      session.turns.push(userTurn, assistantTurn);
    }

    return { userTurn, assistantTurn };
  },

  async submitConversationTextTurn(
    sessionId: string,
    text: string,
  ): Promise<{ userTurn: SpeakingTurn; assistantTurn: SpeakingTurn }> {
    await delay(480);
    const session = activeConversations.get(sessionId);
    const turnIdx = session ? Math.floor(session.turns.filter((t) => t.role === 'user').length) : 0;
    const reply = COACH_FIXTURE_REPLIES[turnIdx % COACH_FIXTURE_REPLIES.length];

    const userTurn: SpeakingTurn = {
      id: `turn-user-${Date.now()}`,
      role: 'user',
      text: text.trim(),
      transcript: text.trim(),
      timestamp: new Date().toISOString(),
    };

    const assistantTurn: SpeakingTurn = {
      id: `turn-ai-${Date.now() + 1}`,
      role: 'assistant',
      text: reply.text,
      quickTip: reply.quickTip,
      timestamp: new Date().toISOString(),
    };

    if (session) {
      session.turns.push(userTurn, assistantTurn);
    }

    return { userTurn, assistantTurn };
  },

  async completeConversation(sessionId: string): Promise<FeedbackReport> {
    await delay(500);
    const session = activeConversations.get(sessionId);
    const now = new Date().toISOString();
    const totalDuration =
      session?.turns.reduce((acc, t) => acc + (t.durationSeconds ?? 20), 0) ?? 300;
    const title = session?.topicTitle ?? 'Conversation Practice';

    const report: FeedbackReport = {
      sessionId,
      sessionTitle: title,
      category: 'conversation',
      completedAt: now,
      durationSeconds: totalDuration,
      scores: { overall: 84, grammar: 86, vocabulary: 82, fluency: 83, clarity: 85, structure: 84 },
      summary:
        'Demo feedback report: Thank you for completing this conversation practice session. When the backend AI/ML pipeline is connected, this report will contain live evaluations of your speech recordings.',
      strengths: [
        'Maintained conversational momentum across every prompt.',
        'Clear, respectful tone appropriate for workplace scenarios.',
      ],
      areasToImprove: [
        'Add concrete examples or metrics when backing up recommendations.',
        'Close multi-part responses with a one-sentence takeaway.',
      ],
      corrections: [
        {
          id: `cor-${Date.now()}`,
          category: 'clarity',
          original: 'Sample transcript snippet from mock adapter.',
          suggested: 'Live grammar/vocabulary corrections appear here once backend API is connected.',
          explanation: 'No AI analysis is performed client-side; corrections come from the backend.',
          severity: 'info',
        },
      ],
      transcriptTurns: session?.turns ?? [],
    };

    MOCK_REPORTS[sessionId] = report;
    sessionList.unshift({
      id: sessionId,
      title,
      category: 'conversation',
      topic: 'Conversation Practice',
      difficulty: session?.difficulty ?? 'intermediate',
      createdAt: now,
      durationSeconds: totalDuration,
      turnCount: session?.turns.length ?? 2,
      scores: report.scores,
      status: 'completed',
    });

    if (session) session.status = 'completed';
    return report;
  },

  async startInterview(config: InterviewConfig): Promise<InterviewSession> {
    await delay(350);
    const session: InterviewSession = {
      id: `int-${Date.now()}`,
      config,
      startedAt: new Date().toISOString(),
      status: 'in_progress',
      questions: generateInterviewQuestions(config),
      answers: [],
    };
    activeInterviews.set(session.id, session);
    return structuredClone(session);
  },

  async submitInterviewAudioAnswer(
    sessionId: string,
    questionId: string,
    audio: AudioUploadPayload,
  ): Promise<InterviewAnswerRecord> {
    await delay(700);
    const audioUrl = URL.createObjectURL(audio.audioBlob);
    const record: InterviewAnswerRecord = {
      questionId,
      transcript:
        '[Mock transcript returned by demo adapter — connect the backend speech-to-text endpoint for real transcription.] In my previous role, I scoped the problem clearly, collaborated with cross-functional partners, and tracked outcomes against our target KPI.',
      audioUrl,
      durationSeconds: audio.durationSeconds,
      submittedAt: new Date().toISOString(),
      scoreSnapshot: { overall: 83, grammar: 85, vocabulary: 81, fluency: 82 },
      briefNote: 'Demo fixture: Complete all questions to view the consolidated feedback report.',
    };

    const session = activeInterviews.get(sessionId);
    if (session) {
      session.answers = session.answers.filter((a) => a.questionId !== questionId);
      session.answers.push(record);
    }

    return record;
  },

  async completeInterview(sessionId: string): Promise<FeedbackReport> {
    await delay(550);
    const session = activeInterviews.get(sessionId);
    const now = new Date().toISOString();
    const totalDuration =
      session?.answers.reduce((acc, a) => acc + a.durationSeconds, 0) ?? 360;
    const title = session
      ? `${session.config.roleTitle} — ${session.config.interviewType.charAt(0).toUpperCase() + session.config.interviewType.slice(1)} Interview`
      : 'Mock Interview Session';

    const transcriptTurns: SpeakingTurn[] = [];
    if (session) {
      session.questions.forEach((q) => {
        transcriptTurns.push({
          id: `iq-${q.id}`,
          role: 'assistant',
          text: q.prompt,
          timestamp: session.startedAt,
        });
        const ans = session.answers.find((a) => a.questionId === q.id);
        if (ans) {
          transcriptTurns.push({
            id: `ia-${q.id}`,
            role: 'user',
            text: ans.transcript,
            transcript: ans.transcript,
            audioUrl: ans.audioUrl,
            durationSeconds: ans.durationSeconds,
            timestamp: ans.submittedAt,
          });
        }
      });
    }

    const report: FeedbackReport = {
      sessionId,
      sessionTitle: title,
      category: 'interview',
      completedAt: now,
      durationSeconds: Math.max(60, totalDuration),
      scores: { overall: 85, grammar: 87, vocabulary: 84, fluency: 83, clarity: 86, structure: 85 },
      summary:
        'Demo interview feedback fixture: You addressed each question with a structured narrative. Real AI/ML scoring and personalized feedback will populate here once connected to the backend API.',
      strengths: [
        'Completed answers within recommended speaking time.',
        'Consistent composure and clear logical transitions.',
      ],
      areasToImprove: [
        'Quantify impact with concrete percentages or timelines.',
        'Vary introductory phrasing across consecutive answers.',
      ],
      corrections: [
        {
          id: `icor-${Date.now()}`,
          category: 'structure',
          original: 'Mock response sample submitted during demo mode.',
          suggested: 'Live backend AI corrections will appear here in production.',
          explanation: 'AI evaluation is strictly delegated to backend services.',
          severity: 'info',
        },
      ],
      transcriptTurns,
    };

    MOCK_REPORTS[sessionId] = report;
    sessionList.unshift({
      id: sessionId,
      title,
      category: 'interview',
      topic: `${session?.config.interviewType ?? 'behavioral'} Interview`,
      difficulty: session?.config.difficulty ?? 'intermediate',
      createdAt: now,
      durationSeconds: Math.max(60, totalDuration),
      turnCount: session?.answers.length ?? 0,
      scores: report.scores,
      status: 'completed',
    });

    if (session) session.status = 'completed';
    return report;
  },

  async listPracticeSessions(): Promise<PracticeSessionSummary[]> {
    await delay(220);
    return [...sessionList];
  },

  async getFeedbackReport(sessionId: string): Promise<FeedbackReport> {
    await delay(300);
    if (MOCK_REPORTS[sessionId]) {
      return MOCK_REPORTS[sessionId];
    }
    const found = sessionList.find((s) => s.id === sessionId);
    if (found) {
      return buildGenericReport(found);
    }
    return MOCK_REPORTS['sess-101'];
  },
};
