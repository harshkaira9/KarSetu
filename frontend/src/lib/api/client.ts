import { API_BASE_URL } from "@/lib/config";

/** RFC 7807 problem detail returned by the API on error (see backend app/api/errors.py). */
export interface ProblemDetail {
  type?: string;
  title?: string;
  status: number;
  detail?: string;
  code: string;
  errors?: Record<string, unknown>;
}

/** Thrown for any non-2xx API response, carrying the parsed problem envelope when present. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly problem: ProblemDetail | null;

  constructor(
    status: number,
    code: string,
    message: string,
    problem: ProblemDetail | null,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.problem = problem;
  }
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  signal?: AbortSignal;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, signal } = options;

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    // Send and receive the HttpOnly session cookie; auth is cookie-based (TECH §3.1, §8).
    credentials: "include",
    headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal,
  });

  if (!response.ok) {
    let problem: ProblemDetail | null = null;
    try {
      problem = (await response.json()) as ProblemDetail;
    } catch {
      problem = null;
    }
    const code = problem?.code ?? "http_error";
    const message = problem?.detail ?? problem?.title ?? response.statusText;
    throw new ApiError(response.status, code, message, problem);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

/** Minimal typed HTTP surface for the SPA. All calls are same-session (cookie) credentialed. */
export const api = {
  get: <T>(path: string, signal?: AbortSignal): Promise<T> =>
    request<T>(path, { method: "GET", signal }),
  post: <T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> =>
    request<T>(path, { method: "POST", body, signal }),
};
