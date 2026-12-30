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
  InterviewSession,
  LoginPayload,
  PracticeSessionSummary,
  RegisterPayload,
  SpeakingTurn,
  UpdateProfilePayload,
  UserPreferences,
  UserProfile,
} from '@/types';
import { resolveEndpoint } from './apiContract';
import { assertLiveBaseUrl, httpClient, USE_MOCK_API } from './httpClient';
import { mockAdapter } from './mockAdapter';

/**
 * Unified API facade for CommuniqAI.
 *
 * - When `VITE_USE_MOCK_API=true`, routes requests to `mockAdapter` for
 *   independent frontend testing with static fixtures.
 * - When `VITE_USE_MOCK_API=false`, executes HTTP requests against the FastAPI
 *   backend configured via `VITE_API_BASE_URL` (e.g. `http://localhost:8000/api`)
 *   using paths from `src/services/apiContract.ts`. Never uses mock data.
 */

export const isMockApiEnabled = USE_MOCK_API;

interface BackendTokenResponse {
  access_token: string;
  token_type: string;
}

interface BackendUserOut {
  id: string;
  email: string;
  name: string;
  created_at: string;
}

const DEFAULT_PREFERENCES: UserPreferences = {
  emailNotifications: false,
  weeklySummary: false,
  autoPlayCoachReplies: false,
  showLiveTranscript: true,
  highContrastFocus: false,
  preferredAudioDeviceId: 'default',
};

/**
 * Maps backend `UserOut` into the frontend `UserProfile` view model.
 * Extended profile fields (targetRole, proficiencyLevel, bio, preferences) are
 * not yet columns on the backend `users` table (see docs/integration_gaps.md).
 */
function mapUserOutToProfile(user: BackendUserOut): UserProfile {
  return {
    id: user.id,
    fullName: user.name,
    email: user.email,
    targetRole: '',
    proficiencyLevel: 'Intermediate',
    weeklyGoalSessions: 5,
    bio: '',
    createdAt: user.created_at,
    streakDays: 0,
    totalMinutesPracticed: 0,
    preferences: { ...DEFAULT_PREFERENCES },
  };
}

async function liveRequest<T>(
  key: Parameters<typeof resolveEndpoint>[0],
  options?: {
    params?: Record<string, string>;
    query?: Record<string, string | number | boolean | undefined>;
    data?: unknown;
    headers?: Record<string, string>;
  },
): Promise<T> {
  assertLiveBaseUrl();
  const { method, url } = resolveEndpoint(key, options?.params);
  const response = await httpClient.request<T>({
    method,
    url,
    params: options?.query,
    data: options?.data,
    headers: options?.headers,
  });
  return response.data;
}

function buildAudioFormData(
  audio: AudioUploadPayload,
  fields: Record<string, string> = {},
): FormData {
  const formData = new FormData();
  formData.append('audio', audio.audioBlob, audio.filename);
  formData.append('durationSeconds', String(Math.round(audio.durationSeconds)));
  formData.append('mimeType', audio.mimeType);
  for (const [k, v] of Object.entries(fields)) {
    formData.append(k, v);
  }
  return formData;
}

export const communiqApi = {
  // ---- Auth ----
  async login(payload: LoginPayload): Promise<AuthSession> {
    if (USE_MOCK_API) return mockAdapter.login(payload);
    const tokenRes = await liveRequest<BackendTokenResponse>('authLogin', {
      data: { email: payload.email, password: payload.password },
    });
    const accessToken = tokenRes.access_token;
    const me = await liveRequest<BackendUserOut>('authCurrentUser', {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    return { token: accessToken, user: mapUserOutToProfile(me) };
  },

  async register(payload: RegisterPayload): Promise<AuthSession> {
    if (USE_MOCK_API) return mockAdapter.register(payload);
    await liveRequest<BackendUserOut>('authRegister', {
      data: {
        email: payload.email,
        name: payload.fullName,
        password: payload.password,
      },
    });
    return this.login({
      email: payload.email,
      password: payload.password,
      rememberMe: true,
    });
  },

  async logout(): Promise<void> {
    if (USE_MOCK_API) return mockAdapter.logout();
    return liveRequest<void>('authLogout');
  },

  async getCurrentUser(): Promise<UserProfile> {
    if (USE_MOCK_API) return mockAdapter.getCurrentUser();
    const me = await liveRequest<BackendUserOut>('authCurrentUser');
    return mapUserOutToProfile(me);
  },

  // ---- Profile ----
  async updateProfile(payload: UpdateProfilePayload): Promise<UserProfile> {
    if (USE_MOCK_API) return mockAdapter.updateProfile(payload);
    const updated = await liveRequest<BackendUserOut>('updateProfile', {
      data: { name: payload.fullName ?? '' },
    });
    return mapUserOutToProfile(updated);
  },

  async changePassword(payload: ChangePasswordPayload): Promise<{ success: boolean }> {
    if (USE_MOCK_API) return mockAdapter.changePassword(payload);
    return liveRequest<{ success: boolean }>('changePassword', { data: payload });
  },

  // ---- Dashboard & Analytics ----
  async getDashboardSummary(): Promise<DashboardSummary> {
    if (USE_MOCK_API) return mockAdapter.getDashboardSummary();
    return liveRequest<DashboardSummary>('getDashboardSummary');
  },

  async getAnalyticsSummary(range: AnalyticsRange): Promise<AnalyticsSummary> {
    if (USE_MOCK_API) return mockAdapter.getAnalyticsSummary(range);
    return liveRequest<AnalyticsSummary>('getAnalyticsSummary', {
      query: { range },
    });
  },

  // ---- Conversation Practice ----
  async listConversationTopics(): Promise<ConversationTopic[]> {
    if (USE_MOCK_API) return mockAdapter.listConversationTopics();
    return liveRequest<ConversationTopic[]>('listConversationTopics');
  },

  async startConversation(
    topicId: string,
    difficulty: DifficultyLevel,
  ): Promise<ConversationSession> {
    if (USE_MOCK_API) return mockAdapter.startConversation(topicId, difficulty);
    return liveRequest<ConversationSession>('startConversation', {
      data: { topicId, difficulty },
    });
  },

  async submitConversationAudioTurn(
    sessionId: string,
    audio: AudioUploadPayload,
  ): Promise<{ userTurn: SpeakingTurn; assistantTurn: SpeakingTurn }> {
    if (USE_MOCK_API) return mockAdapter.submitConversationAudioTurn(sessionId, audio);
    const formData = buildAudioFormData(audio);
    return liveRequest<{ userTurn: SpeakingTurn; assistantTurn: SpeakingTurn }>(
      'submitConversationAudioTurn',
      {
        params: { sessionId },
        data: formData,
        headers: { 'Content-Type': 'multipart/form-data' },
      },
    );
  },

  async submitConversationTextTurn(
    sessionId: string,
    text: string,
  ): Promise<{ userTurn: SpeakingTurn; assistantTurn: SpeakingTurn }> {
    if (USE_MOCK_API) return mockAdapter.submitConversationTextTurn(sessionId, text);
    return liveRequest<{ userTurn: SpeakingTurn; assistantTurn: SpeakingTurn }>(
      'submitConversationTextTurn',
      {
        params: { sessionId },
        data: { sessionId, text },
      },
    );
  },

  async completeConversation(sessionId: string): Promise<FeedbackReport> {
    if (USE_MOCK_API) return mockAdapter.completeConversation(sessionId);
    return liveRequest<FeedbackReport>('completeConversation', {
      params: { sessionId },
      data: {},
    });
  },

  // ---- Mock Interview ----
  async startInterview(config: InterviewConfig): Promise<InterviewSession> {
    if (USE_MOCK_API) return mockAdapter.startInterview(config);
    return liveRequest<InterviewSession>('startInterview', { data: config });
  },

  async submitInterviewAudioAnswer(
    sessionId: string,
    questionId: string,
    audio: AudioUploadPayload,
  ): Promise<InterviewAnswerRecord> {
    if (USE_MOCK_API) {
      return mockAdapter.submitInterviewAudioAnswer(sessionId, questionId, audio);
    }
    const formData = buildAudioFormData(audio);
    return liveRequest<InterviewAnswerRecord>('submitInterviewAudioAnswer', {
      params: { sessionId, questionId },
      data: formData,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  async completeInterview(sessionId: string): Promise<FeedbackReport> {
    if (USE_MOCK_API) return mockAdapter.completeInterview(sessionId);
    return liveRequest<FeedbackReport>('completeInterview', {
      params: { sessionId },
      data: {},
    });
  },

  // ---- Feedback ----
  async listPracticeSessions(): Promise<PracticeSessionSummary[]> {
    if (USE_MOCK_API) return mockAdapter.listPracticeSessions();
    return liveRequest<PracticeSessionSummary[]>('listPracticeSessions');
  },

  async getFeedbackReport(sessionId: string): Promise<FeedbackReport> {
    if (USE_MOCK_API) return mockAdapter.getFeedbackReport(sessionId);
    return liveRequest<FeedbackReport>('getFeedbackReport', {
      params: { sessionId },
    });
  },
};
