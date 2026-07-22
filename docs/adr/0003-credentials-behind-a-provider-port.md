# ADR-0003: Credentials sit behind a `CredentialProvider` port, separate from the LLM port

- **Status:** Accepted
- **Date:** 2026-07-22
- **Deciders:** project owner

## Context

The stated requirement was: *the API key must not be uploaded to GitHub, it must
be configurable, a different vendor's key may be used later, and — like the
interface principle — it should have an interface with swappable
implementations.*

That single sentence fuses three genuinely separate concerns:

1. **Where the secret comes from** — `.env` today; an OS keychain or a secret
   manager later.
2. **Which vendor consumes it** — Anthropic today; possibly another later.
3. **Never committing it** — a repository and CI concern.

Folding all three into one abstraction produces a leaky one: a
`CredentialProvider` that knows about Anthropic, or an `LLMProvider` that knows
about `.env` files.

## Decision

Split them. Three separate mechanisms:

1. **`CredentialProvider`** — one method, `get_secret(name) -> str`. Today
   `EnvCredentialProvider`; the named plausible second is
   `KeyringCredentialProvider`.
2. **`LLMProvider`** — vendor swap (ADR-0002). It receives an already-resolved
   key at construction time and has no idea where it came from.
3. **Repository hygiene** — `.gitignore`, a committed `.env.example` containing
   names only, and a pre-commit secret scan mirrored in CI. Not an interface at
   all.

The secret is named `LLM_API_KEY`, not `ANTHROPIC_API_KEY`. Swapping vendors
changes `LLM_PROVIDER`; it does not change the name of the secret or require
users to re-key their environment.

## Consequences

**Positive**

- Moving from `.env` to an OS keychain is one new adapter. Nothing else changes.
- Nothing outside `adapters/credentials/` reads the environment for a secret,
  so there is exactly one place to audit.
- `main.py` fails at startup with a clear message naming the *missing variable*
  when a required secret is absent — never printing its value.
- The vendor-neutral variable name means the "swap to OpenAI later" story is a
  config edit rather than a migration.

**Negative — accepted**

- One extra indirection for what is, at v1, a single `os.environ` lookup. This
  is the clearest case in the codebase of paying abstraction cost up front, and
  it is paid deliberately: retrofitting a credential seam after keys are read
  from a dozen places is exactly the failure this project is trying to avoid.
- The port returns `str`, so it cannot express short-lived or auto-refreshing
  credentials (OAuth, STS). If that is ever needed, the signature changes.
- The pre-commit hook is bypassable with `--no-verify`. This is why the same
  scan runs in CI — the hook is convenience, CI is the actual gate.

## Alternatives considered

- **Read `ANTHROPIC_API_KEY` directly in `config.py`.** The original design.
  Rejected: it hard-codes both the vendor and the credential source into one
  module, satisfying neither principle 2 nor the configurability requirement.
- **One combined port (`get_llm_credentials()` returning a vendor-specific
  object).** Rejected: it couples the credential source to the vendor, so
  switching either one forces changes to both.
- **`.gitignore` and nothing else.** Rejected: it addresses only the third
  concern, and it addresses it weakly — an already-tracked file keeps being
  tracked no matter what `.gitignore` says, which is precisely how keys get
  committed.
