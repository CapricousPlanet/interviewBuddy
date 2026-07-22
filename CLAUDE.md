# CLAUDE.md

Guardrails for any agent or contributor working in this repo. These are not
suggestions — a change that violates one of them is wrong even if it works.

Full rationale: [docs/architecture.md](docs/architecture.md) and [docs/adr/](docs/adr/).

## Working method

This project is spec-driven. Before writing code for a feature:

1. Read the matching file in `specs/`. If none exists, write the spec first.
2. Check `docs/adr/` for a decision that constrains the approach.
3. Implement against the spec's acceptance criteria. Those criteria become the
   test names.

If a spec is wrong or incomplete, say so and update the spec — do not silently
implement something different.

## The three principles

### 1. Single responsibility

Each module does one thing. Every module states its one responsibility in a
one-line docstring at the top of the file. If you cannot write that line without
using "and", the module is doing too much — split it.

### 2. Depend on interfaces, not implementations

- `domain/` is pure. It imports nothing from this project except other `domain/`
  modules, and no third-party I/O libraries.
- `services/` may import `domain/` and `ports/`. **Never `adapters/`.**
- `adapters/` implement `ports/`. Nothing imports an adapter except the
  composition root (`main.py`), which wires them up.
- Vendor SDKs (`anthropic`, `openai`, `sqlite3`, …) may only be imported inside
  `adapters/`. An `import anthropic` anywhere else is a bug.
- Do not add a new port without naming a credible second implementation for it.
  Speculative abstraction is a violation of principle 1, not a fulfilment of
  principle 2.

### 3. Secrets are configuration and never reach the repo

- No API key, token, or secret literal anywhere in tracked files — including
  tests, fixtures, comments, and example payloads. Use `sk-REDACTED-EXAMPLE`
  style placeholders in docs.
- `.env` is gitignored. `.env.example` is committed and contains **names only**,
  never values.
- Secrets are read exclusively through `CredentialProvider`. No
  `os.environ["..."]` for a secret outside `adapters/credentials/`.
- The API key never crosses to the frontend, never appears in a log line, and
  never appears in an HTTP error response body.
- No model ID literal outside config. `claude-opus-4-8` belongs in the config
  surface, not in a prompt module or an adapter body.

## LLM usage

- Model: `claude-opus-4-8`, with adaptive thinking
  (`thinking={"type": "adaptive"}`) and `output_config={"effort": "..."}`.
  Do not use `budget_tokens` — it returns a 400 on this model.
- Do not pass `temperature`, `top_p`, or `top_k` — they return a 400.
- Do not use assistant-turn prefills — they return a 400. Use structured
  outputs (`output_config.format`) instead.
- All of the above is Anthropic-specific and therefore lives behind
  `LLMProvider` in `adapters/llm/anthropic_provider.py`. Services must not know
  any of it.

## API contract

`contracts/openapi.yaml` is the source of truth. Change the contract first, then
regenerate/update both sides. Do not hand-edit a request or response shape in
Python or TypeScript so that it diverges from the contract.

## Scope discipline

`README.md` lists v1 non-goals explicitly. Do not build them. If something feels
missing, raise it rather than implementing it.
