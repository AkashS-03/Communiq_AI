/**
 * =============================================================================
 * CommuniqAI Backend API Contract Registry (Aligned with FastAPI backend)
 * =============================================================================
 *
 * Set `VITE_API_BASE_URL` in your `.env` to the backend API base including `/api`
 * (for example: `http://localhost:8000/api`).
 * Set `VITE_USE_MOCK_API=false` to use these live endpoints.
 */

export type HttpMethod = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

export interface EndpointSpec {
  readonly method: HttpMethod;
  /** Exact relative path under `VITE_API_BASE_URL` (e.g. `http://localhost:8000/api`). */
  readonly path: string | null;
  /** Human-readable description for backend/frontend coordination. */
  readonly description: string;
}

export const API_CONTRACT = {
  // Authentication & Session
  authLogin: {
    method: 'POST',
    path: '/auth/login',
    description: 'Authenticate user with { email, password } -> returns { access_token, token_type }.',
  },
  authRegister: {
    method: 'POST',
    path: '/auth/register',
    description: 'Register a new user with { email, name, password } -> returns UserOut.',
  },
  authLogout: {
    method: 'POST',
    path: '/auth/logout',
    description: 'Invalidate current auth token / session (204 No Content).',
  },
  authCurrentUser: {
    method: 'GET',
    path: '/users/me',
    description: 'Fetch authenticated UserOut for the active bearer token.',
  },

  // User Profile & Settings
  updateProfile: {
    method: 'PATCH',
    path: '/users/me',
    description: 'Update user display name ({ name }) -> UserOut (extended fields deferred).',
  },
  changePassword: {
    method: 'POST',
    path: '/users/me/password',
    description: 'Change user password ({ currentPassword, newPassword }) -> { success, reauthRequired }.',
  },

  // Dashboard & Analytics
  getDashboardSummary: {
    method: 'GET',
    path: '/dashboard/summary',
    description: 'Fetch real persisted KPIs, recent history, and progress trend -> DashboardSummary.',
  },
  getAnalyticsSummary: {
    method: 'GET',
    path: '/analytics/summary',
    description: 'Fetch real persisted analytics filtered by query param range (7d|30d|90d|all).',
  },

  // AI Conversation Practice
  listConversationTopics: {
    method: 'GET',
    path: '/conversations/topics',
    description: 'List available conversation practice scenarios -> ConversationTopic[].',
  },
  startConversation: {
    method: 'POST',
    path: '/conversations',
    description: 'Start a conversation session for { topicId, difficulty } -> ConversationSession.',
  },
  submitConversationAudioTurn: {
    method: 'POST',
    path: '/conversations/:sessionId/turns/audio',
    description:
      'Upload multipart/form-data audio recording (field: "audio") -> returns { userTurn, assistantTurn }.',
  },
  submitConversationTextTurn: {
    method: 'POST',
    path: '/conversations/:sessionId/turns/text',
    description: 'Submit a text turn ({ text }) -> returns { userTurn, assistantTurn }.',
  },
  completeConversation: {
    method: 'POST',
    path: '/conversations/:sessionId/complete',
    description: 'Finalize conversation session and generate FeedbackReport.',
  },

  // Mock Interview Simulator
  startInterview: {
    method: 'POST',
    path: '/interviews',
    description: 'Create an interview session from InterviewConfig -> InterviewSession.',
  },
  submitInterviewAudioAnswer: {
    method: 'POST',
    path: '/interviews/:sessionId/questions/:questionId/audio',
    description:
      'Upload multipart/form-data audio answer (field: "audio") -> returns InterviewAnswerRecord.',
  },
  completeInterview: {
    method: 'POST',
    path: '/interviews/:sessionId/complete',
    description: 'Finalize interview session and generate FeedbackReport.',
  },

  // Communication Feedback
  listPracticeSessions: {
    method: 'GET',
    path: '/feedback/sessions',
    description: 'List completed practice sessions -> PracticeSessionSummary[].',
  },
  getFeedbackReport: {
    method: 'GET',
    path: '/feedback/reports/:sessionId',
    description: 'Fetch detailed AI feedback report for a given sessionId -> FeedbackReport.',
  },
} as const satisfies Record<string, EndpointSpec>;

export type ApiContractKey = keyof typeof API_CONTRACT;

/**
 * Resolve an endpoint definition and substitute `:param` placeholders safely.
 */
export function resolveEndpoint(
  key: ApiContractKey,
  params?: Record<string, string>,
): { method: HttpMethod; url: string } {
  const spec: EndpointSpec = API_CONTRACT[key];
  if (!spec.path) {
    throw new Error(
      `API endpoint "${key}" is not configured yet. Add the agreed path from backend API documentation in src/services/apiContract.ts (or enable VITE_USE_MOCK_API=true for independent testing).`,
    );
  }

  let resolvedPath = spec.path;
  if (params) {
    for (const [paramKey, value] of Object.entries(params)) {
      resolvedPath = resolvedPath.replace(`:${paramKey}`, encodeURIComponent(value));
    }
  }

  return { method: spec.method, url: resolvedPath };
}
