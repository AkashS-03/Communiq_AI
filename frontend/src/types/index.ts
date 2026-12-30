export type ProficiencyLevel = 'Beginner' | 'Intermediate' | 'Upper-Intermediate' | 'Advanced';

export type PracticeCategory = 'conversation' | 'interview';

export type DifficultyLevel = 'beginner' | 'intermediate' | 'advanced';

export type InterviewType = 'behavioral' | 'technical' | 'hr' | 'leadership';

export interface UserPreferences {
  emailNotifications: boolean;
  weeklySummary: boolean;
  autoPlayCoachReplies: boolean;
  showLiveTranscript: boolean;
  highContrastFocus: boolean;
  preferredAudioDeviceId: string;
}

export interface UserProfile {
  id: string;
  fullName: string;
  email: string;
  targetRole: string;
  proficiencyLevel: ProficiencyLevel;
  weeklyGoalSessions: number;
  bio: string;
  createdAt: string;
  streakDays: number;
  totalMinutesPracticed: number;
  preferences: UserPreferences;
}

export interface AuthSession {
  token: string;
  user: UserProfile;
}

export interface LoginPayload {
  email: string;
  password: string;
  rememberMe?: boolean;
}

export interface RegisterPayload {
  fullName: string;
  email: string;
  password: string;
  targetRole: string;
  proficiencyLevel: ProficiencyLevel;
}

export interface UpdateProfilePayload {
  fullName?: string;
  targetRole?: string;
  proficiencyLevel?: ProficiencyLevel;
  weeklyGoalSessions?: number;
  bio?: string;
  preferences?: Partial<UserPreferences>;
}

export interface ChangePasswordPayload {
  currentPassword: string;
  newPassword: string;
}

export interface SkillScores {
  overall: number | null;
  grammar: number | null;
  vocabulary: number | null;
  fluency: number | null;
  clarity?: number | null;
  structure?: number | null;
}

export interface PracticeSessionSummary {
  id: string;
  title: string;
  category: PracticeCategory;
  topic: string;
  difficulty: DifficultyLevel;
  createdAt: string;
  durationSeconds: number;
  turnCount: number;
  scores: SkillScores;
  status: 'completed' | 'in_progress';
}

export interface ConversationTopic {
  id: string;
  title: string;
  category: string;
  description: string;
  difficulty: DifficultyLevel;
  suggestedPrompts: string[];
  estimatedMinutes: number;
}

export interface SpeakingTurn {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  transcript?: string;
  audioUrl?: string;
  durationSeconds?: number;
  timestamp: string;
  /** Returned strictly by the backend AI/ML module, never computed client-side. */
  quickTip?: string;
}

export interface ConversationSession {
  id: string;
  topicId: string;
  topicTitle: string;
  difficulty: DifficultyLevel;
  startedAt: string;
  status: 'in_progress' | 'completed';
  turns: SpeakingTurn[];
}

export interface InterviewConfig {
  roleTitle: string;
  interviewType: InterviewType;
  difficulty: DifficultyLevel;
  questionCount: number;
}

export interface InterviewQuestion {
  id: string;
  index: number;
  prompt: string;
  category: string;
  focusHint: string;
  recommendedSeconds: number;
}

export interface InterviewAnswerRecord {
  questionId: string;
  transcript: string;
  audioUrl?: string;
  durationSeconds: number;
  submittedAt: string;
  /** Returned strictly by backend AI/ML service. */
  scoreSnapshot?: SkillScores;
  briefNote?: string;
}

export interface InterviewSession {
  id: string;
  config: InterviewConfig;
  startedAt: string;
  status: 'in_progress' | 'completed';
  questions: InterviewQuestion[];
  answers: InterviewAnswerRecord[];
}

export interface FeedbackCorrection {
  id: string;
  category: 'grammar' | 'vocabulary' | 'fluency' | 'clarity' | 'structure';
  original: string;
  suggested: string;
  explanation: string;
  severity: 'info' | 'warning';
}

export interface FeedbackReport {
  sessionId: string;
  sessionTitle: string;
  category: PracticeCategory;
  completedAt: string;
  durationSeconds: number;
  scores: SkillScores;
  summary: string;
  strengths: string[];
  areasToImprove: string[];
  corrections: FeedbackCorrection[];
  transcriptTurns: SpeakingTurn[];
}

export interface ProgressPoint {
  date: string;
  label: string;
  overall: number | null;
  grammar: number | null;
  vocabulary: number | null;
  fluency: number | null;
  sessions: number;
  minutes: number;
}

export interface DashboardSummary {
  totalSessions: number;
  weeklySessionsCompleted: number;
  weeklyGoalSessions: number;
  streakDays: number;
  averageScore: number | null;
  grammarScore: number | null;
  vocabularyScore: number | null;
  fluencyScore: number | null;
  scoreDeltaPercent: number | null;
  recentSessions: PracticeSessionSummary[];
  progressSeries: ProgressPoint[];
}

export type AnalyticsRange = '7d' | '30d' | '90d' | 'all';

export interface CategoryBreakdown {
  category: string;
  sessions: number;
  averageScore: number | null;
  totalMinutes: number;
  trendDelta: number | null;
}

export interface AnalyticsSummary {
  range: AnalyticsRange;
  totalSessions: number;
  totalMinutes: number;
  averageWpm: number | null;
  fillerWordRate: number | null;
  averageScore: number | null;
  grammarScore: number | null;
  vocabularyScore: number | null;
  fluencyScore: number | null;
  deltas: {
    overall: number | null;
    grammar: number | null;
    vocabulary: number | null;
    fluency: number | null;
    sessions: number;
  };
  trendSeries: ProgressPoint[];
  categoryBreakdown: CategoryBreakdown[];
  weeklyVolume: Array<{ week: string; conversation: number; interview: number }>;
}

export interface AudioUploadPayload {
  audioBlob: Blob;
  filename: string;
  durationSeconds: number;
  mimeType: string;
}

export interface ApiErrorShape {
  message: string;
  status?: number;
  code?: string;
  details?: Record<string, string>;
}

export interface AsyncState<T> {
  data: T | null;
  isLoading: boolean;
  error: string | null;
}
