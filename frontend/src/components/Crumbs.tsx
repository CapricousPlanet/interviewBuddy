/** Shows where in the app you are, and the way back. */

import { Link } from "react-router-dom";

export interface Crumb {
  label: string;
  to?: string;
}

export function Crumbs({ trail }: { trail: Crumb[] }) {
  return (
    <nav className="crumbs" aria-label="Breadcrumb">
      {trail.map((crumb, index) => (
        <span key={crumb.label} className="crumb">
          {index > 0 ? <span aria-hidden="true">/</span> : null}
          {crumb.to ? <Link to={crumb.to}>{crumb.label}</Link> : <em>{crumb.label}</em>}
        </span>
      ))}
    </nav>
  );
}
