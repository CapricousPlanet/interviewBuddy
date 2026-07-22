/** Renders one Feedback object as its two labelled halves. */

import type { Feedback } from "../api/types";

/**
 * The contract carries strengths and improvements as free text where newlines
 * are significant, so each line becomes a list item. A model that returns one
 * paragraph renders as one item — that is correct, not a bug.
 */
function lines(text: string): string[] {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

export function FeedbackPanel({ feedback }: { feedback: Feedback }) {
  return (
    <div className="fb">
      <section className="fb-cell">
        <span className="tag tag-good">Strengths</span>
        <ul>
          {lines(feedback.strengths).map((line, index) => (
            <li key={index}>{line}</li>
          ))}
        </ul>
      </section>
      <section className="fb-cell">
        <span className="tag tag-warn">Work on</span>
        <ul>
          {lines(feedback.improvements).map((line, index) => (
            <li key={index}>{line}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
