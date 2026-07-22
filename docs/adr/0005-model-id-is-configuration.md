# ADR-0005: The model ID and effort level are configuration, not code

- **Status:** Accepted
- **Date:** 2026-07-22
- **Deciders:** project owner

## Context

The original README ended with a line of prose: *"Uses `claude-opus-4-8` with
adaptive thinking."* Model identifiers stated as prose reliably become string
literals in code — typically several of them, in several modules, drifting apart
over time. Model IDs change more often than application logic does.

Effort level (`low` … `max`) has the same property and a direct cost/latency
consequence, so it belongs in the same category.

## Decision

`LLM_MODEL` and `LLM_EFFORT` are environment variables with defaults declared in
the config surface (`docs/architecture.md` §5) and in `.env.example`. No model ID
literal appears anywhere in the codebase outside `config.py`'s default value.

Defaults for v1: `LLM_MODEL=claude-opus-4-8`, `LLM_EFFORT=high`.

Anthropic-specific request parameters that are *not* configurable — adaptive
thinking on, no `temperature`/`top_p`/`top_k`, no `budget_tokens`, no assistant
prefill — are fixed inside `AnthropicProvider`. They are correctness
constraints of that vendor's API, not tuning knobs, and exposing them as config
would let a user produce a 400.

## Consequences

**Positive**

- Upgrading models is an env change, testable side by side without a code
  change or redeploy.
- Effort can be tuned per environment — lower in CI to keep test runs cheap,
  `high` for real practice sessions.
- The README documents behavior rather than pinning a version, so it stops
  being wrong the moment the model changes.

**Negative — accepted**

- A user can set `LLM_MODEL` to a model that does not exist or that rejects the
  adapter's fixed parameters. The adapter therefore validates at startup where
  it can, and surfaces provider errors as a clear domain error rather than a
  raw SDK traceback.
- `LLM_MODEL` is meaningful only for the currently selected `LLM_PROVIDER`. A
  future OpenAI adapter has an entirely different set of valid values. The
  config surface cannot express that coupling, and documents it in prose
  instead.
- Two variables that will, in practice, almost never be changed. Accepted as
  the cost of keeping literals out of the code.

## Alternatives considered

- **Hard-code the model in the adapter.** One fewer variable, and arguably
  honest given the adapter is already vendor-specific. Rejected: model upgrades
  are the single most frequent change in an LLM-backed app, and requiring a code
  edit for each one is the wrong default.
- **Make every request parameter configurable.** Rejected: `temperature` and
  `budget_tokens` return a 400 on `claude-opus-4-8`. Exposing them as config
  would be exposing a footgun. Config should not permit invalid states.
