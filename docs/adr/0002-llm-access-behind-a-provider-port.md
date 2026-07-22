# ADR-0002: LLM access sits behind an `LLMProvider` port

- **Status:** Accepted
- **Date:** 2026-07-22
- **Deciders:** project owner

## Context

The application needs two things from a language model: generate an interview
question, and produce feedback on a spoken answer. Today that is Anthropic's
API. The project has stated it may later use a different vendor.

An earlier draft of the design named the module `claude_client.py`. Naming a
module after its vendor tends to guarantee the abstraction is never built —
callers import the vendor client directly and the seam never forms.

## Decision

Services depend on an abstract `LLMProvider` port with exactly two operations,
`generate_question` and `generate_feedback`. `AnthropicProvider` implements it
in `adapters/llm/`. The `anthropic` SDK is imported nowhere else in the codebase.

The port is defined in **domain terms** — it takes a `QuestionType` and returns
a `Feedback` — not in vendor terms. It exposes no messages array, no content
blocks, no thinking configuration.

## Consequences

**Positive**

- Adding an `OpenAIProvider` is an adapter plus a contract-test run. No service
  changes.
- A `StubProvider` makes the whole app runnable and testable with no network and
  no API key, which makes CI cheap and offline development possible.
- Prompt text lives with the adapter (`adapters/llm/prompts.py`), correctly
  treating prompts as vendor-shaped implementation detail rather than as
  interface.

**Negative — accepted, and worth stating plainly**

- The port is narrow by design and therefore excludes real capabilities:
  streaming responses, tool use, and thinking-block visibility are all
  Anthropic-shaped and are **not** in the interface. Streaming feedback is
  already a v1 non-goal, so this costs nothing today. If v2 wants streaming, the
  port signature changes and both adapters change with it. That is the accepted
  price of a narrow interface at v1.
- Anthropic-specific request rules — adaptive thinking, `output_config.effort`,
  no `temperature`, no `budget_tokens`, no assistant prefill — are the adapter's
  private business. A future OpenAI adapter has an entirely different set. The
  port cannot express either, and should not try.
- Feedback quality is not portable. Prompts tuned for one vendor will need
  re-tuning for another. The port makes the *swap* mechanical; it does not make
  the *result* equivalent.
- One indirection between service and SDK, which is a real (small) cost when
  debugging.

## Alternatives considered

- **Call the `anthropic` SDK directly from services.** Simplest, least code.
  Rejected: it makes the stated vendor-swap requirement impossible without
  rewriting every service, and it makes offline testing require network mocking
  at the HTTP layer.
- **A generic "LLM client" port exposing chat completions
  (`complete(messages) -> str`).** Rejected: it looks vendor-neutral but is
  actually OpenAI-shaped, and it pushes prompt construction up into services,
  which then become vendor-aware anyway. A task-shaped port
  (`generate_feedback`) keeps the vendor knowledge on the correct side of the
  boundary.
- **An off-the-shelf abstraction layer (LangChain and similar).** Rejected: a
  much larger dependency and a much larger surface than two methods require,
  and it substitutes someone else's abstraction for one we can state in ten
  lines.
