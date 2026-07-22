/** Screen 4: every saved attempt at one question, read-only. */

// Reads local history only. This screen keeps working with no network at all
// (architecture.md §7).

import { useCallback } from "react";
import { Navigate, useParams } from "react-router-dom";
import { useApi } from "../api/ApiContext";
import { Crumbs } from "../components/Crumbs";
import { FeedbackPanel } from "../components/FeedbackPanel";
import { Notice } from "../components/Notice";
import { groupLabel, parseGroupName } from "../domain/groups";
import { formatTimestamp, plural } from "../format";
import { useLoad } from "../hooks/useLoad";

export function ReviewScreen() {
  const { group: groupParam, questionId: idParam } = useParams();
  const group = parseGroupName(groupParam);
  const questionId = Number(idParam);

  const api = useApi();
  const load = useCallback(() => api.getQuestion(questionId), [api, questionId]);
  const { data: question, loading, error } = useLoad(load, [api, questionId]);

  if (!group || !Number.isInteger(questionId)) return <Navigate to="/" replace />;

  return (
    <div className="wrap">
      <Crumbs
        trail={[
          { label: "groups", to: "/" },
          { label: group, to: `/groups/${group}` },
          { label: "review" },
        ]}
      />

      {error ? <Notice tone="bad" title="Couldn&rsquo;t open this question">{error}</Notice> : null}

      <section className="prompt">
        <span className="eyebrow">Question &middot; {groupLabel(group)}</span>
        <p>{loading ? "Loading…" : (question?.description ?? "This question is no longer here.")}</p>
      </section>

      {question ? (
        <>
          <div className="section-head">
            <span className="eyebrow">
              {plural(question.attempts.length, "attempt")}, oldest first
            </span>
            <span className="meta">Read-only</span>
          </div>

          <div className="attempts">
            {question.attempts.map((attempt, index) => (
              <article className="attempt" key={attempt.id}>
                <header className="attempt-head">
                  <span className="attempt-n">Attempt {index + 1}</span>
                  <span className="meta">{formatTimestamp(attempt.created_at)}</span>
                </header>
                <div>
                  <span className="said-label">What you said</span>
                  <p className="said">{attempt.transcript}</p>
                </div>
                <FeedbackPanel feedback={attempt.feedback} />
              </article>
            ))}
          </div>
        </>
      ) : null}

      <p className="footnote">
        Past answers cannot be edited or deleted &mdash; only a question&rsquo;s text is
        editable. This screen never touches the network.
      </p>
    </div>
  );
}
