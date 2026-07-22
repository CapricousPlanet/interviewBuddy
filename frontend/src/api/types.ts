/** Wire types, mirroring contracts/openapi.yaml one-to-one. */

// contracts/openapi.yaml is the source of truth. These are hand-maintained to
// match it; if a shape here disagrees with the contract, the contract wins and
// this file is the bug (CLAUDE.md, "API contract").

export type GroupName = "behavioral" | "system_design";

export interface Group {
  id: number;
  name: GroupName;
  question_count: number;
}

export interface QuestionInput {
  description: string;
}

export interface QuestionSummary {
  id: number;
  group: GroupName;
  description: string;
  created_at: string;
  attempt_count: number;
}

export interface QuestionDetail extends QuestionSummary {
  attempts: Answer[];
}

export interface FeedbackRequest {
  transcript: string;
}

/** Two free-text fields. Newlines are significant — the UI renders them as lines. */
export interface Feedback {
  strengths: string;
  improvements: string;
}

export interface AnswerInput {
  transcript: string;
  feedback: Feedback;
}

export interface Answer {
  id: number;
  question_id: number;
  transcript: string;
  feedback: Feedback;
  created_at: string;
}

export type ErrorCode = "not_found" | "invalid_request" | "provider_unavailable";

export interface ApiErrorBody {
  code: ErrorCode;
  message: string;
}
