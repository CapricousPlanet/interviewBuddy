# ADR-0004: Persistence sits behind a `SessionRepository` port

- **Status:** Superseded by ADR-0006
- **Date:** 2026-07-22
- **Deciders:** project owner

## Context

Session history — questions asked, answers given, feedback produced — must
persist locally for later review. SQLite is the obvious v1 choice: zero setup,
single file, no server.

The risk is not the choice of SQLite. The risk is that services import a `db`
module and write SQL inline, at which point "we could swap the database later"
becomes false regardless of intent.

## Decision

Services depend on an abstract `SessionRepository` port that speaks in domain
objects (`Session`, `Question`, `Answer`, `Feedback`) and never in rows, cursors,
or SQL. `SqliteSessionRepository` implements it in
`adapters/persistence/`. `sqlite3` is imported nowhere else.

`InMemorySessionRepository` is a first-class second implementation, not a test
convenience bolted on later — it runs the same contract test suite as SQLite.

## Consequences

**Positive**

- Service tests need no database, no fixtures, and no temp files.
- Substitutability is proven by the shared contract suite rather than assumed.
- Schema changes are contained to one adapter plus its `schema.sql`.

**Negative — accepted**

- No cross-call transactions. "Store the answer and its feedback" is one
  repository method precisely so it can be atomic internally; a caller cannot
  compose two repository calls into one transaction. If a future flow needs
  that, the port needs a unit-of-work concept, which is a real redesign.
- No lazy loading. `get_session` returns the session with all questions and
  answers eagerly. At single-user local scale this is free. At any other scale
  it is not, and the port would need to change.
- The repository is deliberately coarse — it is not a generic ORM and does not
  expose arbitrary queries. New read patterns mean new methods, and every new
  method must be implemented in every adapter.

## Alternatives considered

- **Direct `sqlite3` calls from services.** Simplest for v1 and genuinely
  adequate for a single-user local tool. Rejected because it makes principle 2
  untrue for the storage layer, and because retrofitting a repository onto
  working code is where this kind of refactor usually dies.
- **An ORM (SQLAlchemy) as the abstraction.** An ORM abstracts the *SQL dialect*,
  not the *storage decision* — services would still depend on ORM sessions and
  query objects, and swapping to a non-SQL store would still be a rewrite. An
  ORM could reasonably be used *inside* the adapter later; that is an
  implementation detail this decision does not touch.
- **Add the repository port later, when a second database is actually needed.**
  Rejected: by then every service has SQL in it. This is the one abstraction
  that is dramatically cheaper before the code exists than after.
