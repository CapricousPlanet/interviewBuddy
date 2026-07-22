/** Turns any API failure into one error type the screens can render. */

import type { ErrorCode } from "./types";

/**
 * `code` is `provider_unavailable` for both a 503 and an unreachable server:
 * from the user's side those are the same situation, and the UI treats them
 * the same way (architecture.md §7).
 */
export class ApiError extends Error {
  readonly code: ErrorCode;

  constructor(code: ErrorCode, message: string) {
    super(message);
    this.name = "ApiError";
    this.code = code;
  }

  static notFound(message = "That question no longer exists."): ApiError {
    return new ApiError("not_found", message);
  }

  static unreachable(): ApiError {
    return new ApiError(
      "provider_unavailable",
      "Cannot reach the model provider. Check your connection and try again.",
    );
  }
}

/** Message safe to show a user for any thrown value, including a non-Error. */
export function messageFor(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error && error.message) return error.message;
  return "Something went wrong.";
}
