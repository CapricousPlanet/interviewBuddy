# ADR-0001: The frontend owns all audio; the backend is text-only

- **Status:** Accepted
- **Date:** 2026-07-22
- **Deciders:** project owner

## Context

The product is voice-driven: the candidate hears a question and speaks an
answer. Speech-to-text and text-to-speech have to happen somewhere. Two places
are available — the browser (Web Speech API) or the backend (a speech service or
a local model).

The project is explicitly local-only and single-user, with no cloud deployment
and no accounts in v1.

## Decision

All audio capture, transcription, and synthesis happen in the browser using the
Web Speech API. The backend receives and returns **text only** and never sees an
audio byte.

## Consequences

**Positive**

- The backend has no audio dependencies, no file uploads, no streaming audio
  endpoints, and no temporary media storage. The HTTP contract is small enough
  to specify fully in `contracts/openapi.yaml`.
- Voice is entirely swappable in the frontend without touching the backend.
- Recorded voice never leaves the machine at all — not even to our own backend.

**Negative — accepted**

- We are bound to the browser's speech quality. `SpeechRecognition` is
  effectively Chrome-only with good support, which forces the Chrome-only
  constraint recorded in the README's non-goals.
- No server-side transcript correction or audio re-processing is possible,
  because there is no audio to re-process.
- Transcription errors flow straight into the LLM prompt as if the candidate
  had said them. Feedback quality is capped by browser ASR accuracy.

## Alternatives considered

- **Backend transcription (e.g. Whisper, local or hosted).** Better and more
  uniform accuracy, browser-independent. Rejected for v1: it adds an audio
  upload path, a media dependency, and either a second external service or a
  heavyweight local model — all for a single-user practice tool.
- **Hybrid: browser ASR with optional backend re-transcription.** Rejected as
  strictly more work than either pure option, with no v1 payoff.
