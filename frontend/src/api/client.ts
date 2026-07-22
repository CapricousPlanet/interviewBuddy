/** The port the UI depends on: every backend operation the screens can perform. */

import type {
  Answer,
  Feedback,
  Group,
  GroupName,
  QuestionDetail,
  QuestionSummary,
} from "./types";

/**
 * Screens import this type, never a concrete implementation. Swapping the
 * in-memory fake for real HTTP is a change to one line of createApiClient —
 * the same "depend on interfaces" rule the backend follows (architecture.md §2).
 */
export interface ApiClient {
  listGroups(): Promise<Group[]>;
  listQuestions(group: GroupName): Promise<QuestionSummary[]>;
  createQuestion(group: GroupName, description: string): Promise<QuestionSummary>;
  getQuestion(questionId: number): Promise<QuestionDetail>;
  updateQuestion(questionId: number, description: string): Promise<QuestionSummary>;
  deleteQuestion(questionId: number): Promise<void>;

  /** Calls the model. Persists nothing — the user has not chosen to save yet. */
  requestFeedback(questionId: number, transcript: string): Promise<Feedback>;

  addAnswer(questionId: number, transcript: string, feedback: Feedback): Promise<Answer>;
}
