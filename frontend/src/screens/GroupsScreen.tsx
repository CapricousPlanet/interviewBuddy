/** Screen 1: the two question categories and their counts. */

import { useCallback } from "react";
import { Link } from "react-router-dom";
import { useApi } from "../api/ApiContext";
import { Crumbs } from "../components/Crumbs";
import { Notice } from "../components/Notice";
import { groupLabel } from "../domain/groups";
import { useLoad } from "../hooks/useLoad";
import { plural } from "../format";

export function GroupsScreen() {
  const api = useApi();
  const load = useCallback(() => api.listGroups(), [api]);
  const { data: groups, loading, error } = useLoad(load, [api]);

  return (
    <div className="wrap">
      <Crumbs trail={[{ label: "groups" }]} />

      <header>
        <h1>Two categories. Pick where you&rsquo;re weakest.</h1>
        <p className="lede">
          Your questions and every attempt at them stay on this machine. Only the question
          text and your transcript leave it, and only to reach the model.
        </p>
      </header>

      {error ? <Notice tone="bad" title="Couldn&rsquo;t load your categories">{error}</Notice> : null}

      {loading ? (
        <div className="list">
          <div className="empty">Loading&hellip;</div>
        </div>
      ) : null}

      {groups ? (
        <div className="list">
          {groups.map((group) => (
            <Link key={group.id} className="row row-link" to={`/groups/${group.name}`}>
              <span className="row-main">
                <span className="group-name">{groupLabel(group.name)}</span>
              </span>
              <span className="meta">{plural(group.question_count, "question")}</span>
              <span className="meta" aria-hidden="true">
                &rarr;
              </span>
            </Link>
          ))}
        </div>
      ) : null}

      <p className="footnote">
        Categories are fixed &mdash; they mirror the two question types the model is
        prompted for. There is nothing to create here.
      </p>
    </div>
  );
}
