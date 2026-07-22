/** Shows one inline message about the app's state, good or bad. */

import type { ReactNode } from "react";

export function Notice({
  tone = "neutral",
  title,
  children,
}: {
  tone?: "neutral" | "bad";
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className={`notice${tone === "bad" ? " notice-bad" : ""}`} role="status">
      <span className="notice-dot" aria-hidden="true" />
      <span>
        <strong>{title}</strong>
        {children ? <p>{children}</p> : null}
      </span>
    </div>
  );
}
