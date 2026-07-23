# Spec: LLM-backed feedback on one answer

Governing decisions: [ADR-0002](../docs/adr/0002-llm-access-behind-a-provider-port.md)
(LLM behind a port), [ADR-0005](../docs/adr/0005-model-id-is-configuration.md)
(model ID is config), [ADR-0001](../docs/adr/0001-frontend-owns-all-audio.md)
(text only, both directions).
Wire shape: [contracts/openapi.yaml](../contracts/openapi.yaml) →
`POST /questions/{questionId}/feedback`.

This spec was written after `specs/frontend.md` and `specs/data-model.md`
described *where* feedback appears and *how* it is stored, but nothing
described what the backend actually asks the model for.

## Summary

One request, one evaluation, nothing persisted. The backend receives a
question id and a transcript, asks the model to evaluate the transcript
against that question's category, and returns two free-text fields. The
user decides afterwards whether to keep the attempt; only then does the
client call `POST /questions/{id}/answers`.

## Behavior

1. The question is loaded from local storage. An unknown id is `404
   not_found` — the model is never called.
2. A transcript that is empty or whitespace-only is `422 invalid_request` —
   the model is never called.
3. The transcript is stripped and sent as-is. It is **not** corrected,
   re-punctuated, or spell-checked: browser speech recognition produced it,
   and the prompt tells the model to judge substance rather than
   transcription quality (ADR-0001).
4. The rubric is chosen by the question's category, not by anything in the
   request. Every candidate is judged against the same fixed bar — a FAANG
   Staff Software Engineer bar-raiser standard — regardless of how they
   answer; this is not user-selectable, so it is not difficulty/topic
   customization (README v1 non-goals):
   - **behavioral** — scope of impact beyond the candidate's own task
     (team, cross-team, or org); ownership and bias for action, including
     owning failure; influence without authority (aligning peers, pushing
     back on leadership, mentoring); technical judgment shown through a
     trade-off or prioritization call, not just tasks completed; and a
     systemic lesson or change that outlived the incident, with impact
     quantified at a matching scope.
   - **system_design** — requirements and capacity established before
     components, including non-functional requirements surfaced
     unprompted (consistency vs. availability, compliance, cost);
     trade-offs justified by naming what was rejected and why; failure
     reasoning covering blast radius and graceful degradation, not just
     that failure was discussed; an evolution path at 10x scale or under
     migration; and operational maturity (observability, rollout/rollback).
5. The model returns exactly two fields, `strengths` and `improvements`,
   matching the `answers` table columns one-to-one. Newlines within them are
   significant — one point per line, no bullet characters, since the client
   renders each line itself.
6. Nothing is written. Requesting feedback twice for the same transcript
   leaves storage byte-identical.

## Provider rules (adapter-private)

These live in `adapters/llm/anthropic_provider.py` and are invisible to
services and to the port (ADR-0002):

- Structured outputs (`output_config.format`) rather than an assistant-turn
  prefill, which returns a 400 on this model family.
- Adaptive thinking, with depth controlled by `LLM_EFFORT` via
  `output_config.effort` — never `budget_tokens`, which returns a 400.
- No `temperature`, `top_p`, or `top_k` — they return a 400.
- Any provider or transport failure is caught in the adapter and re-raised as
  `ProviderUnavailableError` **before** provider response detail can reach a
  log line or an HTTP body (architecture.md §6). The client sees
  `503 provider_unavailable` with a fixed, safe message.
- A response that is not valid JSON for the declared schema is treated the
  same way as an unreachable provider.

## Acceptance criteria

- Requesting feedback on a missing question id returns `404` and does not
  call the model.
- Requesting feedback on a blank transcript returns `422` and does not call
  the model.
- A successful response has both `strengths` and `improvements` populated.
- Requesting feedback writes no `answers` row — the next Review visit is
  unchanged.
- The same transcript submitted as speech or as typed text takes the same
  path; the backend cannot tell them apart.
- An unreachable provider returns `503` with code `provider_unavailable` and
  a message safe to display verbatim, carrying no provider detail.
- History endpoints (`/groups`, `/groups/{group}/questions`,
  `/questions/{id}`) keep working while the provider is unreachable.
- No API key appears in any response body or log line.
- Latency target: p95 under 12s (architecture.md §7).

## Out of scope

- Streaming feedback (README v1 non-goal).
- Scoring, grades, or any numeric rating — the two free-text fields are the
  whole output.
- Feeding a question's prior attempts into the prompt. Each attempt is
  evaluated on its own; "you did better than last time" is not v1.
- Re-transcribing or repairing the transcript (ADR-0001 — there is no audio
  to re-process).

## Still open

`LLMProvider.generate_question` is implemented and `QuestionService` wraps
it, but no route reaches it: no v1 screen invokes question generation, so
`contracts/openapi.yaml` defines no endpoint for it
(specs/frontend.md, "Still open"). Either v1 ships with manual entry only
and the service is removed, or the action is specified in
`specs/frontend.md` and added to the contract first.
