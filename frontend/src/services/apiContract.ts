/**
 * =============================================================================
 * CommuniqAI Backend API Contract Registry (PENDING BACKEND DOCUMENTATION)
 * =============================================================================
 *
 * IMPORTANT:
 * Per project guidelines, the frontend MUST NOT invent or guess backend API
 * endpoints and MUST NOT hardcode backend URLs.
 *
 * 1. Set `VITE_API_BASE_URL` in your `.env` file (never hardcode it here).
 * 2. Once the Backend Developer publishes the agreed API specification, fill
 *    in the exact endpoint paths below and verify payload/response field names
 *    against the TypeScript types in `src/types/index.ts`.
 * 3. Set `VITE_USE_MOCK_API=false` in `.env` to switch from mock fixture mode
 *    to live backend requests.
 */

export type HttpMethod = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

export interface EndpointSpec {
  readonly method: HttpMethod;
  /** Exact relative path from agreed backend API docs, or `null` if pending. */
  readonly path: string | null;
  /** Human-readable description for backend/frontend coordination. */
  readonly description: string;
}

export const API_CONTRACT = {
  // Authentication & Session
  authLogin: {
    method: 'POST',
    path: null,
    description: 'Authenticate user with LoginPayload -> returns AuthSession.',
  },
  authRegister: {
    method: 'POST',
    path: null,
    description: 'Register a new user with RegisterPayload -> returns AuthSession.',
  },
  authLogout: {
    method: 'POST',
    path: null,
    description: 'Invalidate current auth token / session.',
  },
  authCurrentUser: {
    method: 'GET',
    path: null,
    description: 'Fetch authenticated UserProfile for the active session token.',
  },

  // User Profile & Settings
  updateProfile: {
    method: 'PATCH',
    path: null,
    description: 'Update user profile & preferences (UpdateProfilePayload) -> UserProfile.',
  },
  changePassword: {
    method: 'POST',
    path: null,
    description: 'Change user password (ChangePasswordPayload) -> { success: boolean }.',
  },

  // Dashboard & Analytics
  getDashboardSummary: {
    method: 'GET',
    path: null,
    description: 'Fetch KPIs, recent practice history, and progress trend -> DashboardSummary.',
  },
  getAnalyticsSummary: {
    method: 'GET',
    path: null,
    description: 'Fetch analytics filtered by query param range (7d|30d|90d|all) -> AnalyticsSummary.',
  },

  // AI Conversation Practice
  listConversationTopics: {
    method: 'GET',
    path: null,
    description: 'List available conversation practice scenarios -> ConversationTopic[].',
  },
  startConversation: {
    method: 'POST',
    path: null,
    description: 'Start a conversation session for a topicId & difficulty -> ConversationSession.',
  },
  submitConversationAudioTurn: {
    method: 'POST',
    path: null,
    description:
      'Upload multipart/form-data audio recording (with sessionId) -> returns user transcript + backend AI coach SpeakingTurn.',
  },
  submitConversationTextTurn: {
    method: 'POST',
    path: null,
    description:
      'Submit a text turn (with sessionId & text) -> returns user turn + backend AI coach SpeakingTurn.',
  },
  completeConversation: {
    method: 'POST',
    path: null,
    description: 'Finalize conversation session and request feedback generation -> FeedbackReport.',
  },

  // Mock Interview Simulator
  startInterview: {
    method: 'POST',
    path: null,
    description: 'Create an interview session from InterviewConfig -> InterviewSession with questions.',
  },
  submitInterviewAudioAnswer: {
    method: 'POST',
    path: null,
    description:
      'Upload multipart/form-data audio answer for (sessionId, questionId) -> returns InterviewAnswerRecord (transcript & optional snapshot from backend AI).',
  },
  completeInterview: {
    method: 'POST',
    path: null,
    description: 'Finalize interview session and generate full FeedbackReport.',
  },

  // Communication Feedback
  listPracticeSessions: {
    method: 'GET',
    path: null,
    description: 'List completed practice sessions -> PracticeSessionSummary[].',
  },
  getFeedbackReport: {
    method: 'GET',
    path: null,
    description: 'Fetch detailed AI feedback report for a given sessionId -> FeedbackReport.',
  },
} as const satisfies Record<string, EndpointSpec>;

export type ApiContractKey = keyof typeof API_CONTRACT;

/**
 * Helper to verify an endpoint has been configured before issuing a live request.
 * Throws a clear error explaining what needs to be populated from backend docs.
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
