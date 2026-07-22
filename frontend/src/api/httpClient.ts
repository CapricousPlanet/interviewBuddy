/** Talks to the real backend over HTTP, per contracts/openapi.yaml. */

import type { ApiClient } from "./client";
import { ApiError } from "./errors";
import type {
  Answer,
  ApiErrorBody,
  ErrorCode,
  Feedback,
  Group,
  QuestionDetail,
  QuestionSummary,
} from "./types";

const CODES: readonly ErrorCode[] = ["not_found", "invalid_request", "provider_unavailable"];

function isErrorBody(value: unknown): value is ApiErrorBody {
  if (typeof value !== "object" || value === null) return false;
  const body = value as Record<string, unknown>;
  return (
    typeof body["message"] === "string" &&
    typeof body["code"] === "string" &&
    CODES.includes(body["code"] as ErrorCode)
  );
}

export function createHttpClient(baseUrl: string): ApiClient {
  const root = baseUrl.replace(/\/+$/, "");

  async function send<T>(path: string, init?: RequestInit): Promise<T> {
    const request: RequestInit = { ...init };
    if (request.body) request.headers = { "Content-Type": "application/json" };

    let response: Response;
    try {
      response = await fetch(`${root}${path}`, request);
    } catch {
      // Backend down, DNS failure, connection refused. Indistinguishable from
      // the provider being unreachable as far as the user is concerned.
      throw ApiError.unreachable();
    }

    if (response.status === 204) return undefined as T;

    const body: unknown = await response.json().catch(() => null);

    if (!response.ok) {
      if (isErrorBody(body)) throw new ApiError(body.code, body.message);
      throw new ApiError("invalid_request", `Request failed (${response.status}).`);
    }

    return body as T;
  }

  // Returns `string`, not `RequestInit["body"]`: that alias includes
  // `undefined`, which `exactOptionalPropertyTypes` refuses to assign to
  // `body` at the call sites below.
  const json = (value: unknown): string => JSON.stringify(value);

  return {
    listGroups: () => send<Group[]>("/groups"),

    listQuestions: (group) => send<QuestionSummary[]>(`/groups/${group}/questions`),

    createQuestion: (group, description) =>
      send<QuestionSummary>(`/groups/${group}/questions`, {
        method: "POST",
        body: json({ description }),
      }),

    getQuestion: (questionId) => send<QuestionDetail>(`/questions/${questionId}`),

    updateQuestion: (questionId, description) =>
      send<QuestionSummary>(`/questions/${questionId}`, {
        method: "PATCH",
        body: json({ description }),
      }),

    deleteQuestion: (questionId) =>
      send<void>(`/questions/${questionId}`, { method: "DELETE" }),

    requestFeedback: (questionId, transcript) =>
      send<Feedback>(`/questions/${questionId}/feedback`, {
        method: "POST",
        body: json({ transcript }),
      }),

    addAnswer: (questionId, transcript, feedback) =>
      send<Answer>(`/questions/${questionId}/answers`, {
        method: "POST",
        body: json({ transcript, feedback }),
      }),
  };
}
