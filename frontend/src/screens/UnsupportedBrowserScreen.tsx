/** Stands in for the whole app when the browser lacks the speech APIs. */

// Shown instead of the app, not alongside it — degrading silently into a broken
// mic button is the failure mode this exists to prevent (architecture.md §7).

export function UnsupportedBrowserScreen() {
  return (
    <div className="blocker">
      <span className="eyebrow">Chrome required</span>
      <h1>interviewBuddy needs Chrome</h1>
      <p className="lede">
        Answering out loud uses the browser&rsquo;s speech recognition, which only Chrome
        implements well enough to rely on. Open this page in Chrome to practice.
      </p>
      <p className="meta">Your saved questions and past attempts are untouched.</p>
    </div>
  );
}
