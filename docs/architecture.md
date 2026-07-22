# Architecture

Status: **v1 implemented.** This describes the system as built. The boundaries
in §2 are enforced by `backend/tests/test_architecture.py`, which reads every
module's imports.

This document is the standing description of *how* the system is put together.
Individual decisions and the reasoning behind them are recorded in
[adr/](adr/) and are not restated here. Feature behavior lives in
[../specs/](../specs/).

---

## 1. Principles

Three principles govern this codebase. Each is stated as an enforceable rule,
with the mechanism that enforces it.

### P1 — Single responsibility

Every module does exactly one thing, stated in a one-line docstring at the top
of the file. If that line needs the word "and", the module is split.

*Enforced by:* code review; the docstring requirement in `CLAUDE.md`.

### P2 — Depend on interfaces, not implementations

Business logic depends on abstract ports. Concrete technology choices (which
LLM vendor, which database) live in adapters behind those ports and can be
replaced without touching a service.

*Enforced by:* the dependency rule in §2; an import-linter rule in CI;
contract tests in §4.

### P3 — Credentials are configuration and never enter the repository

No secret value is ever committed, logged, returned in an error, or sent to the
frontend. Secrets are obtained only through `CredentialProvider`.

*Enforced by:* `.gitignore`; a pre-commit secret scan; the logging rule in §6.

---

## 2. Boundaries and the dependency rule

```
        ┌───────────────────────────────────────────────┐
        │  api/          HTTP layer (FastAPI routers)   │
        └───────────────────────┬───────────────────────┘
                                │ depends on
        ┌───────────────────────▼───────────────────────┐
        │  services/     Use cases / orchestration      │
        └───────────────────────┬───────────────────────┘
                                │ depends on
        ┌───────────────────────▼───────────────────────┐
        │  ports/        Abstract interfaces            │
        └───────────────────────▲───────────────────────┘
                                │ implements
        ┌───────────────────────┴───────────────────────┐
        │  adapters/     Anthropic, SQLite, env, keyring │
        └───────────────────────────────────────────────┘

        ┌───────────────────────────────────────────────┐
        │  domain/       Pure types + rules, no I/O      │
        │                (imported by all of the above)  │
        └───────────────────────────────────────────────┘
```

Rules, in order of importance:

1. **`services/` must never import `adapters/`.** This is the load-bearing rule.
   Break it and P2 is dead regardless of how many interfaces exist.
2. **`domain/` imports nothing** from this project except other `domain/`
   modules, and no third-party I/O library. It holds entities
   (`QuestionGroup`, `Question`, `Answer`), enums (`QuestionType`), and
   pure rules. It is trivially testable with no fixtures.
3. **Vendor SDK imports are confined to `adapters/`.** `import anthropic`,
   `import openai`, `import sqlite3` appear nowhere else.
4. **`main.py` is the composition root** — the only place that knows which
   adapter implements which port. It reads config, constructs adapters, injects
   them into services.

Layout:

```
backend/app/
  main.py                     # composition root: config → adapters → services
  config.py                   # config surface (§5) — names/defaults, no secrets
  domain/
    models.py                 # QuestionGroup, Question, Answer, QuestionType
    rules.py                  # pure rules (e.g. attempt ordering)
    errors.py                 # the failures every layer speaks in
  ports/
    llm_provider.py           # LLMProvider
    credential_provider.py    # CredentialProvider
    answer_repository.py      # AnswerRepository
  services/
    catalog_service.py        # "serve the use cases that touch only local storage"
    feedback_service.py       # "produce feedback for one answer attempt"
    question_service.py       # "generate the next question for a category"
  adapters/
    llm/anthropic_provider.py
    llm/stub_provider.py      # second implementation: offline, no key
    llm/prompts.py            # prompt text (Anthropic-shaped; lives with adapter)
    credentials/env_credentials.py
    credentials/in_memory_credentials.py
    persistence/sqlite_repository.py
    persistence/in_memory_repository.py
    persistence/schema.sql
  api/
    dependencies.py           # resolves services for routers
    errors.py                 # every failure → the contract's error body
    schemas.py                # hand-maintained against contracts/openapi.yaml
    routers/groups.py
    routers/questions.py
    routers/answers.py
    routers/feedback.py
```

Two notes on where this differs from the sketch this document originally
carried. There is a third service, `catalog_service`, because the question
CRUD the frontend needs touches storage only and involves no model — folding it
into `feedback_service` would have given that module two responsibilities. And
there are four routers rather than two, one per tag in the contract, for the
same reason.

Note that `prompts.py` sits under `adapters/llm/`, not at the top level. Prompt
text is shaped by the vendor's behavior, so it is part of the implementation,
not part of the interface.

---

## 3. Ports

A port exists only when a credible second implementation exists. Three qualify.
There is no fourth.

### `LLMProvider`

```python
class LLMProvider(Protocol):
    def generate_question(
        self, question_type: QuestionType, asked_so_far: Sequence[str]
    ) -> str: ...

    def generate_feedback(
        self, question: Question, answer_text: str
    ) -> Feedback: ...
```

| | |
|---|---|
| **Today** | `AnthropicProvider` — `claude-opus-4-8`, adaptive thinking |
| **Plausible second** | `OpenAIProvider`, or `StubProvider` for offline dev and tests |
| **Cost accepted** | The port is deliberately narrow: no streaming, no tool use, no thinking-block exposure. Those are Anthropic-shaped concepts. If v2 wants streaming feedback, the port changes — see ADR-0002 for why that is the right trade at v1. |

`asked_so_far` is passed in rather than held by the provider: the provider is
stateless, and the service owns the state (which questions have already been
asked in this category).

### `CredentialProvider`

```python
class CredentialProvider(Protocol):
    def get_secret(self, name: str) -> str: ...
```

| | |
|---|---|
| **Today** | `EnvCredentialProvider` — reads a `.env`-populated environment |
| **Plausible second** | `KeyringCredentialProvider` (OS keychain), so a desktop build never writes a plaintext key to disk |
| **Cost accepted** | Missing-secret failures surface at startup, not at import time. `main.py` must fail loudly and early with the *name* of the missing secret — never its value. |

### `AnswerRepository`

```python
class AnswerRepository(Protocol):
    def list_groups(self) -> list[QuestionGroup]: ...
    def create_question(self, group: QuestionType, text: str) -> Question: ...
    def update_question(self, question_id: QuestionId, text: str) -> Question: ...
    def delete_question(self, question_id: QuestionId) -> None: ...
    def list_questions(self, group: QuestionType | None = None) -> list[Question]: ...
    def get_question(self, question_id: QuestionId) -> Question | None: ...
    def add_answer(
        self, question_id: QuestionId, transcript: str, feedback: Feedback
    ) -> Answer: ...
```

`update_question` edits only `description` — `group_id` is immutable after
creation (moving a question between categories is not a v1 requirement).
`delete_question` cascades to the question's answers: deleting a question
deletes its attempt history with it, since an orphaned answer row has no
use. This does not reopen ADR-0006/README's "editing past answers" non-goal,
which is about mutating an existing *answer's* transcript — the question's
own text and lifecycle were simply never specified until `specs/frontend.md`
needed them.

| | |
|---|---|
| **Today** | `SqliteAnswerRepository` |
| **Plausible second** | `InMemoryAnswerRepository` for tests; Postgres if multi-user ever lands (currently a v1 non-goal) |
| **Cost accepted** | No transactions across repository calls, and no lazy loading. `get_question` returns the question with all of its answer attempts eagerly, ordered oldest → newest. At single-user local scale this is free; at any other scale it is not. See ADR-0006. |

---

## 4. Contract tests

Each port has one shared test suite, parameterized over every implementation of
that port. A new adapter is "done" when it passes the existing suite unchanged.

```
backend/tests/contracts/
  test_llm_provider_contract.py         # runs against Anthropic + Stub
  test_credential_provider_contract.py  # runs against Env + InMemory
  test_answer_repository_contract.py    # runs against Sqlite + InMemory
```

This is what makes P2 verifiable rather than aspirational: substitutability is
demonstrated by a passing test, not asserted in a document. The Anthropic
provider's run is network-dependent and is marked so it can be excluded from the
default local test run.

---

## 5. Configuration surface

Every environment variable, its default, and the single component that reads it.
Nothing else reads the environment.

| Variable | Default | Read by | Secret |
|---|---|---|---|
| `LLM_PROVIDER` | `anthropic` | `main.py` | no |
| `LLM_MODEL` | `claude-opus-4-8` | `main.py` → `AnthropicProvider` | no |
| `LLM_EFFORT` | `high` | `main.py` → `AnthropicProvider` | no |
| `LLM_API_KEY` | *(none — required)* | `EnvCredentialProvider` | **yes** |
| `CREDENTIAL_PROVIDER` | `env` | `main.py` | no |
| `DATABASE_URL` | `sqlite:///./data/interviewbuddy.db` | `main.py` → `SqliteAnswerRepository` | no |
| `CORS_ORIGINS` | `http://localhost:5173` | `main.py` | no |
| `VITE_API_BASE_URL` | `http://localhost:8000` | frontend `src/config.ts` | no |
| `VITE_USE_MOCK_API` | `false` | frontend `src/config.ts` | no |

Two things to note. `LLM_API_KEY` is deliberately vendor-neutral — swapping to
OpenAI changes `LLM_PROVIDER`, not the name of the secret. And the model ID is
config, not a literal: it appears in this table and in `.env.example`, and
nowhere in the code.

`VITE_USE_MOCK_API` selects `createMockClient` over `createHttpClient` in
`frontend/src/api/createApiClient.ts` — an in-memory fake backend with seeded
questions and canned feedback, so the frontend can be run and reviewed before
`backend/` exists. It is a development aid: nothing it returns comes from a
model, and nothing it stores survives a page reload.

---

## 6. Secret hygiene

P3 is a repository and process concern, not an interface concern. Four rules:

1. **`.env` is gitignored; `.env.example` is committed with names only.**
   `.env.example` contains `LLM_API_KEY=`, never a value or a realistic-looking
   placeholder.
2. **A pre-commit secret scan runs on every commit.** `gitleaks` or
   `detect-secrets`, wired via `.pre-commit-config.yaml`, plus the same check in
   CI so a bypassed hook is still caught.
3. **The key never leaves the backend process.** It is not in any API response,
   not in `/api/*` error bodies, not in the frontend bundle, and not in any
   `VITE_`-prefixed variable (Vite inlines those into client JS — anything with
   that prefix is public by construction).
4. **Never log the key.** Adapters log the *name* of a missing or invalid
   credential, never its value. Upstream LLM errors are caught in
   `AnthropicProvider` and re-raised as a domain error before they can carry
   provider response detail into a log or an HTTP body.

---

## 7. Non-functional requirements

| Concern | v1 target |
|---|---|
| Question generation latency | p95 under 6s; the UI shows a spinner and disables "next" while in flight |
| Feedback latency | p95 under 12s; same treatment |
| Offline behavior | LLM calls fail with a clear "cannot reach the model provider" message. History remains fully browsable — it never touches the network. |
| Data retention | Indefinite and local. No automatic deletion in v1; the DB is a single file the user can delete. |
| Concurrency | Single user, single request at a time. Not designed for concurrent writers. |
| Browser support | Chrome only. Other browsers show an explicit unsupported message rather than degrading silently. |

---

## 8. C4 diagrams

### Level 1 — System context

```mermaid
graph LR
    User["Candidate<br/><i>practicing for interviews</i>"]
    IB["interviewBuddy<br/><i>local interview prep tool</i>"]
    LLM["Anthropic API<br/><i>external system</i>"]

    User -->|"speaks answers,<br/>hears questions"| IB
    IB -->|"question + feedback prompts<br/>HTTPS"| LLM
```

### Level 2 — Containers

```mermaid
graph TD
    User["Candidate"]

    subgraph Local["Local machine"]
        FE["Frontend<br/><i>React + Vite, :5173</i><br/>Web Speech API — owns all audio"]
        BE["Backend<br/><i>FastAPI, :8000</i><br/>text only, never audio"]
        DB[("SQLite<br/><i>groups, questions, answers</i>")]
    end

    LLM["Anthropic API"]

    User -->|voice| FE
    FE -->|"JSON over HTTP<br/>per contracts/openapi.yaml"| BE
    BE -->|SQL| DB
    BE -->|"HTTPS"| LLM
```

### Level 3 — Backend components

```mermaid
graph TD
    R["api/routers<br/><i>HTTP, validation</i>"]

    CS["services/catalog_service"]
    QS["services/question_service"]
    FS["services/feedback_service"]

    LP(["ports/LLMProvider"])
    AR(["ports/AnswerRepository"])
    CP(["ports/CredentialProvider"])

    AP["adapters/llm/anthropic_provider"]
    SQ["adapters/persistence/sqlite_repository"]
    EC["adapters/credentials/env_credentials"]

    R --> CS
    R --> QS
    R --> FS

    CS --> AR
    QS --> LP
    QS --> AR
    FS --> LP
    FS --> AR

    AP -.implements.-> LP
    SQ -.implements.-> AR
    EC -.implements.-> CP
    EC --> AP
```

Arrows into ports point at interfaces; adapters point back at the ports they
implement. No arrow runs from a service to an adapter — that absence is the
architecture.
