import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import type { ApiErrorShape } from '@/types';

const TOKEN_STORAGE_KEY = 'communiqai_auth_token';

export function getStoredToken(): string | null {
  try {
    return (
      localStorage.getItem(TOKEN_STORAGE_KEY) ??
      sessionStorage.getItem(TOKEN_STORAGE_KEY)
    );
  } catch {
    return null;
  }
}

export function setStoredToken(token: string, remember = true): void {
  try {
    clearStoredToken();
    if (remember) {
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    }
  } catch {
    // Storage unavailable (e.g. privacy mode)
  }
}

export function clearStoredToken(): void {
  try {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  } catch {
    // Ignore storage errors
  }
}

export const USE_MOCK_API =
  String(import.meta.env.VITE_USE_MOCK_API ?? 'true').toLowerCase() === 'true';

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').trim();

const DEFAULT_TIMEOUT = Number(import.meta.env.VITE_API_TIMEOUT_MS ?? 30000);

type UnauthorizedListener = () => void;
let onUnauthorized: UnauthorizedListener | null = null;

export function registerUnauthorizedHandler(handler: UnauthorizedListener): void {
  onUnauthorized = handler;
}

export class ApiError extends Error implements ApiErrorShape {
  public readonly status?: number;
  public readonly code?: string;
  public readonly details?: Record<string, string>;

  constructor(shape: ApiErrorShape) {
    super(shape.message);
    this.name = 'ApiError';
    this.status = shape.status;
    this.code = shape.code;
    this.details = shape.details;
  }
}

export function normalizeApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;

  if (axios.isAxiosError(error)) {
    const axiosErr = error as AxiosError<{
      detail?: string | Array<{ loc?: Array<string | number>; msg?: string }>;
      message?: string;
      error?: string;
      code?: string;
      details?: Record<string, string>;
    }>;

    const status = axiosErr.response?.status;
    const responseData = axiosErr.response?.data;

    let serverMessage: string | undefined;
    let fieldDetails: Record<string, string> | undefined = responseData?.details;

    if (typeof responseData?.detail === 'string') {
      serverMessage = responseData.detail;
    } else if (Array.isArray(responseData?.detail) && responseData.detail.length > 0) {
      const messages: string[] = [];
      const parsedDetails: Record<string, string> = {};
      for (const item of responseData.detail) {
        if (item?.msg) {
          const field = Array.isArray(item.loc)
            ? String(item.loc[item.loc.length - 1] ?? 'field')
            : 'field';
          messages.push(`${field}: ${item.msg}`);
          parsedDetails[field] = item.msg;
        }
      }
      if (messages.length > 0) {
        serverMessage = messages.join('; ');
        fieldDetails = parsedDetails;
      }
    }

    if (!serverMessage) {
      serverMessage = responseData?.message || responseData?.error;
    }

    if (axiosErr.code === 'ECONNABORTED') {
      return new ApiError({
        message: 'The request timed out. Please check your connection and try again.',
        code: 'TIMEOUT',
        status,
      });
    }

    if (!axiosErr.response) {
      return new ApiError({
        message:
          'Unable to reach the backend server. Confirm VITE_API_BASE_URL is configured and running.',
        code: 'NETWORK_ERROR',
      });
    }

    return new ApiError({
      message: serverMessage || `Request failed with status ${status}.`,
      status,
      code: responseData?.code,
      details: fieldDetails,
    });
  }

  if (error instanceof Error) {
    return new ApiError({ message: error.message });
  }

  return new ApiError({ message: 'An unexpected error occurred. Please try again.' });
}

export const httpClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL || undefined,
  timeout: Number.isFinite(DEFAULT_TIMEOUT) && DEFAULT_TIMEOUT > 0 ? DEFAULT_TIMEOUT : 30000,
  headers: {
    Accept: 'application/json',
  },
});

httpClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

httpClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    const normalized = normalizeApiError(error);
    if (normalized.status === 401 && onUnauthorized) {
      onUnauthorized();
    }
    return Promise.reject(normalized);
  },
);

export function assertLiveBaseUrl(): void {
  if (!API_BASE_URL) {
    throw new ApiError({
      message:
        'VITE_API_BASE_URL is not configured. Set it in your .env file to connect to the backend, or enable VITE_USE_MOCK_API=true for independent testing.',
      code: 'CONFIG_MISSING',
    });
  }
}
