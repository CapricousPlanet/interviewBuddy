/** Screen 3: answer one question, hear the feedback, decide whether to keep it. */

import { useCallback, useEffect, useRef, useState } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import { useApi } from "../api/ApiContext";
import { messageFor } from "../api/errors";
import type { Feedback } from "../api/types";
import { Crumbs } from "../components/Crumbs";
import { FeedbackPanel } from "../components/FeedbackPanel";
import { Notice } from "../components/Notice";
import { groupLabel, parseGroupName } from "../domain/groups";
import { countWords, plural } from "../format";
import { useLoad } from "../hooks/useLoad";
import { useDictation } from "../speech/useDictation";
import { useSpeaker } from "../speech/useSpeaker";

type Phase = "answering" | "thinking" | "feedback";

export function SessionScreen() {
  const { group: groupParam, questionId: idParam } = useParams();
  const group = parseGroupName(groupParam);
  const questionId = Number(idParam);
  const navigate = useNavigate();
  const api = useApi();

  const load = useCallback(() => api.getQuestion(questionId), [api, questionId]);
  const { data: question, loading, error: loadError } = useLoad(load, [api, questionId]);

  const [transcript, setTranscript] = useState("");
  const [phase, setPhase] = useState<Phase>("answering");
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const speaker = useSpeaker();
  const speakRef = useRef(speaker.speak);
  speakRef.current = speaker.speak;

  const appendSpoken = useCallback((text: string) => {
    // Speaking and typing write to the same string — by the time it reaches the
    // backend there is no trace of which one produced it (specs/frontend.md).
    setTranscript((current) => (current ? `${current} ${text}` : text));
  }, []);
  const dictation = useDictation(appendSpoken);

  const questionText = question?.description;

  // Read the question aloud once, when it first arrives.
  useEffect(() => {
    if (questionText) speakRef.current(questionText);
  }, [questionText]);

  if (!group || !Number.isInteger(questionId)) return <Navigate to="/" replace />;

  const backToList = `/groups/${group}`;
  const words = countWords(transcript);

  async function getFeedback() {
    if (dictation.listening) dictation.stop();
    speaker.stop();
    setPhase("thinking");
    setSubmitError(null);
    try {
      const result = await api.requestFeedback(questionId, transcript);
      setFeedback(result);
      setPhase("feedback");
      speaker.speak(`Here is your feedback. ${result.strengths} One thing to work on. ${result.improvements}`);
    } catch (cause) {
      // The transcript is untouched — a failed call must never cost the user
      // the answer they just gave (architecture.md §7).
      setSubmitError(messageFor(cause));
      setPhase("answering");
    }
  }

  async function saveAttempt() {
    if (!feedback) return;
    setSaving(true);
    setSubmitError(null);
    try {
      await api.addAnswer(questionId, transcript, feedback);
      speaker.stop();
      navigate(backToList);
    } catch (cause) {
      setSubmitError(messageFor(cause));
      setSaving(false);
    }
  }

  function answerAgain() {
    speaker.stop();
    setTranscript("");
    setFeedback(null);
    setSubmitError(null);
    setPhase("answering");
  }

  function discard() {
    // Nothing was ever written, so leaving is the whole implementation.
    speaker.stop();
    navigate(backToList);
  }

  return (
    <div className="wrap">
      <Crumbs
        trail={[
          { label: "groups", to: "/" },
          { label: group, to: backToList },
          { label: "session" },
        ]}
      />

      {loadError ? (
        <Notice tone="bad" title="Couldn&rsquo;t open this question">{loadError}</Notice>
      ) : null}

      <section className="prompt">
        <span className="eyebrow">Question &middot; {groupLabel(group)}</span>
        <p>{loading ? "Loading…" : (questionText ?? "This question is no longer here.")}</p>
        {questionText ? (
          <div className="prompt-foot">
            <button
              type="button"
              className="btn"
              onClick={() => (speaker.speaking ? speaker.stop() : speaker.speak(questionText))}
            >
              {speaker.speaking ? "Stop reading" : "Read it aloud again"}
            </button>
            <span className="meta">Spoken automatically when the screen opened.</span>
          </div>
        ) : null}
      </section>

      {submitError ? (
        <Notice tone="bad" title="Cannot reach the model provider">
          {submitError} Your answer is still here — nothing was lost.
        </Notice>
      ) : null}

      {dictation.error ? <Notice tone="bad" title="Microphone">{dictation.error}</Notice> : null}

      {phase === "feedback" && feedback ? (
        <>
          <section className="stage">
            <span className="eyebrow">What you said &middot; {plural(words, "word")}</span>
            <div className="said-block">
              <p className="said">{transcript}</p>
            </div>
          </section>

          <FeedbackPanel feedback={feedback} />

          <section className="decide">
            <p>
              <strong>Keep this attempt?</strong> Saved attempts show up in Review. Discarded
              ones leave nothing behind.
            </p>
            <button type="button" className="btn" onClick={answerAgain} disabled={saving}>
              Answer again
            </button>
            <button type="button" className="btn" onClick={discard} disabled={saving}>
              Discard
            </button>
            <button type="button" className="btn btn-primary" onClick={saveAttempt} disabled={saving}>
              {saving ? "Saving…" : "Save attempt"}
            </button>
          </section>
        </>
      ) : (
        <section className="stage">
          <div className={`capture${dictation.listening ? " is-live" : ""}`}>
            <button
              type="button"
              className="mic"
              disabled={phase === "thinking" || !questionText}
              onClick={() => (dictation.listening ? dictation.stop() : dictation.start())}
            >
              <span className="dot" aria-hidden="true" />
              {dictation.listening ? "Stop" : "Answer out loud"}
            </button>

            {dictation.listening ? (
              <>
                <span className="meter" aria-hidden="true">
                  <i /><i /><i /><i /><i /><i />
                </span>
                <span className="meta meta-live">Listening &mdash; speak naturally</span>
              </>
            ) : (
              <span className="meta">or type below &mdash; either way this becomes one transcript</span>
            )}

            <span className="meta count">{plural(words, "word")}</span>
          </div>

          <label className="sr-only" htmlFor="transcript">
            Your answer
          </label>
          <textarea
            id="transcript"
            className="field transcript"
            value={transcript}
            disabled={phase === "thinking"}
            onChange={(event) => setTranscript(event.target.value)}
            placeholder="Your answer appears here as you speak, and you can edit it before submitting."
          />
          {dictation.interim ? <p className="interim">{dictation.interim}</p> : null}

          <div className="stage-foot">
            <span className="meta">
              {phase === "thinking" ? (
                <>
                  <span className="spinner" aria-hidden="true" /> Reading your answer &mdash;
                  usually under 12 seconds
                </>
              ) : (
                "Nothing is saved until you choose to save it."
              )}
            </span>
            <button type="button" className="btn" onClick={discard} disabled={phase === "thinking"}>
              Leave
            </button>
            <button
              type="button"
              className="btn btn-primary btn-lg"
              onClick={getFeedback}
              disabled={phase === "thinking" || words === 0 || !questionText}
            >
              {phase === "thinking" ? "Getting feedback…" : "Get feedback"}
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
