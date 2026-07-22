/** In-memory fake backend, so the UI runs before backend/ exists. */

import type { ApiClient } from "./client";
import { ApiError } from "./errors";
import type {
  Answer,
  Feedback,
  Group,
  GroupName,
  QuestionDetail,
  QuestionSummary,
} from "./types";

// This file exists to let the frontend be built and demoed against the contract
// alone. It is a development aid, never shipped behavior: nothing here reaches
// a model, and state lives only in this module — a page reload resets it.

interface StoredQuestion {
  id: number;
  group: GroupName;
  description: string;
  created_at: string;
}

const LATENCY = { read: 120, write: 180, model: 1800 } as const;

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function seedQuestions(): StoredQuestion[] {
  const at = (days: number) =>
    new Date(Date.now() - days * 86_400_000).toISOString();

  return [
    {
      id: 1,
      group: "behavioral",
      description:
        "Tell me about a time you disagreed with a technical decision your team had already committed to. What did you do?",
      created_at: at(21),
    },
    {
      id: 2,
      group: "behavioral",
      description: "Describe a project that slipped. What was the first signal you missed?",
      created_at: at(18),
    },
    {
      id: 3,
      group: "behavioral",
      description: "Walk me through a piece of feedback that changed how you work.",
      created_at: at(11),
    },
    {
      id: 4,
      group: "system_design",
      description:
        "Design a URL shortener that serves 10k redirects per second with a 100:1 read-to-write ratio.",
      created_at: at(14),
    },
    {
      id: 5,
      group: "system_design",
      description:
        "Design the notification fan-out for a social feed with 50M users. Where does it break first?",
      created_at: at(6),
    },
  ];
}

function seedAnswers(): Answer[] {
  const at = (days: number) =>
    new Date(Date.now() - days * 86_400_000).toISOString();

  return [
    {
      id: 1,
      question_id: 1,
      created_at: at(13),
      transcript:
        "We'd already picked Kafka for the events pipeline and I thought it was too much operational weight for the volume we actually had. I brought it up in the design review, got outvoted, and went along with it. About six weeks later we were spending a day a week on broker issues, and I wrote up the numbers and we moved to SQS.",
      feedback: {
        strengths:
          "Concrete situation with a clear decision point, and you named the technology and the tradeoff rather than staying abstract.\nYou came back with measured evidence instead of relitigating the opinion, which is the stronger version of this story.",
        improvements:
          "The result is buried in the last clause. Say what the migration saved — hours, incidents, dollars — as its own sentence.\nYou skipped over the six weeks of going along with the decision. Interviewers want to hear how you disagreed and committed, not just that you were eventually right.",
      },
    },
    {
      id: 2,
      question_id: 1,
      created_at: at(4),
      transcript:
        "Our team committed to Kafka for a pipeline sized for about two hundred events a second. I owned the on-call rotation and thought the operational cost was wrong for that volume. I disagreed in review, lost the vote, and committed anyway — but I instrumented broker time so we'd have real numbers. After six weeks we had twelve engineer-days in broker maintenance. I took that to the tech lead with an SQS migration plan. Two-day migration, on-call pages down about seventy percent, and we now instrument ops cost on every infra choice.",
      feedback: {
        strengths:
          "Clean structure — situation, action, and result were all followable without reconstruction.\nQuantified twice, and the second number (70% fewer pages) is the one that actually lands.\nYou explicitly covered disagree-and-commit, which was the gap the question was probing.",
        improvements:
          "Slightly over-rehearsed. Keep the structure, but let it sound like recall rather than recitation.\nAdd one sentence on how the tech lead reacted. Persuading a person is the part of this story you still leave out.",
      },
    },
  ];
}

const CANNED_FEEDBACK: Record<GroupName, Feedback> = {
  behavioral: {
    strengths:
      "You anchored the story in a specific week and a specific artifact rather than describing a general habit.\nThe outcome includes a process change that outlived the incident, which is what this question is really asking for.",
    improvements:
      'You narrated the team\'s actions in "we" throughout. Interviewers are scoring you — switch to "I" for the parts you personally did.\nYour most vivid detail arrives mid-sentence. Lead with it.\nYou never said what would have happened otherwise. One sentence of stakes makes the outcome matter.',
  },
  system_design: {
    strengths:
      "Opening with capacity math before naming any component is the right order, and the arithmetic was auditable out loud.\nYou justified the cache from the working-set size rather than reaching for it reflexively.",
    improvements:
      "You chose a sharding strategy without discussing what it costs you. Name the tradeoff.\nNothing about failure yet. Walk through what a user sees when the cache is cold or a shard is unreachable.\nYou haven't drawn a boundary between the read path and the write path. Separating them makes the rest of the discussion faster.",
  },
};

export function createMockClient(): ApiClient {
  let questions = seedQuestions();
  let answers = seedAnswers();
  let nextQuestionId = 6;
  let nextAnswerId = 3;

  const attemptsFor = (questionId: number): Answer[] =>
    answers
      .filter((answer) => answer.question_id === questionId)
      .sort((a, b) => a.created_at.localeCompare(b.created_at));

  const summarize = (question: StoredQuestion): QuestionSummary => ({
    ...question,
    attempt_count: attemptsFor(question.id).length,
  });

  const mustFind = (questionId: number): StoredQuestion => {
    const found = questions.find((question) => question.id === questionId);
    if (!found) throw ApiError.notFound(`No question with id ${questionId}.`);
    return found;
  };

  const cleanText = (description: string): string => {
    const trimmed = description.trim();
    if (!trimmed) throw new ApiError("invalid_request", "A question needs some text.");
    return trimmed;
  };

  return {
    async listGroups(): Promise<Group[]> {
      await wait(LATENCY.read);
      return [
        { id: 1, name: "behavioral", question_count: countIn("behavioral") },
        { id: 2, name: "system_design", question_count: countIn("system_design") },
      ];

      function countIn(group: GroupName): number {
        return questions.filter((question) => question.group === group).length;
      }
    },

    async listQuestions(group): Promise<QuestionSummary[]> {
      await wait(LATENCY.read);
      return questions
        .filter((question) => question.group === group)
        .map(summarize);
    },

    async createQuestion(group, description): Promise<QuestionSummary> {
      await wait(LATENCY.write);
      const question: StoredQuestion = {
        id: nextQuestionId++,
        group,
        description: cleanText(description),
        created_at: new Date().toISOString(),
      };
      questions = [...questions, question];
      return summarize(question);
    },

    async getQuestion(questionId): Promise<QuestionDetail> {
      await wait(LATENCY.read);
      const question = mustFind(questionId);
      return { ...summarize(question), attempts: attemptsFor(questionId) };
    },

    async updateQuestion(questionId, description): Promise<QuestionSummary> {
      await wait(LATENCY.write);
      const question = mustFind(questionId);
      question.description = cleanText(description);
      return summarize(question);
    },

    async deleteQuestion(questionId): Promise<void> {
      await wait(LATENCY.write);
      mustFind(questionId);
      questions = questions.filter((question) => question.id !== questionId);
      answers = answers.filter((answer) => answer.question_id !== questionId);
    },

    async requestFeedback(questionId, transcript): Promise<Feedback> {
      const question = mustFind(questionId);
      if (!transcript.trim()) {
        throw new ApiError("invalid_request", "There's nothing to give feedback on yet.");
      }
      await wait(LATENCY.model);
      return CANNED_FEEDBACK[question.group];
    },

    async addAnswer(questionId, transcript, feedback): Promise<Answer> {
      await wait(LATENCY.write);
      mustFind(questionId);
      const answer: Answer = {
        id: nextAnswerId++,
        question_id: questionId,
        transcript,
        feedback,
        created_at: new Date().toISOString(),
      };
      answers = [...answers, answer];
      return answer;
    },
  };
}
