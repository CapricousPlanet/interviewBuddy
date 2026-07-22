/** Screen 2: the questions in one category, and everything you can do to them. */

import { useCallback, useState, type FormEvent } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { useApi } from "../api/ApiContext";
import { messageFor } from "../api/errors";
import type { GroupName, QuestionSummary } from "../api/types";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { Crumbs } from "../components/Crumbs";
import { Notice } from "../components/Notice";
import { groupLabel, parseGroupName } from "../domain/groups";
import { plural } from "../format";
import { useLoad } from "../hooks/useLoad";

export function QuestionsScreen() {
  const { group: groupParam } = useParams();
  const group = parseGroupName(groupParam);

  const api = useApi();
  const load = useCallback(
    () => (group ? api.listQuestions(group) : Promise.resolve([])),
    [api, group],
  );
  const { data: questions, loading, error, reload } = useLoad(load, [api, group]);

  const [draft, setDraft] = useState("");
  const [adding, setAdding] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [pendingDelete, setPendingDelete] = useState<QuestionSummary | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  if (!group) return <Navigate to="/" replace />;

  // Re-bound after the guard: TypeScript hoists the function declarations
  // below, so the narrowing above does not reach inside them.
  const category: GroupName = group;

  async function addQuestion(event: FormEvent) {
    event.preventDefault();
    if (!draft.trim()) return;
    setAdding(true);
    setActionError(null);
    try {
      await api.createQuestion(category, draft);
      setDraft("");
      reload();
    } catch (cause) {
      setActionError(messageFor(cause));
    } finally {
      setAdding(false);
    }
  }

  async function confirmDelete() {
    const target = pendingDelete;
    if (!target) return;
    setPendingDelete(null);
    setActionError(null);
    try {
      await api.deleteQuestion(target.id);
      reload();
    } catch (cause) {
      setActionError(messageFor(cause));
    }
  }

  const deleteBody = pendingDelete
    ? pendingDelete.attempt_count === 0
      ? "This question has no saved attempts. It will be removed from the list."
      : `This deletes the question and ${plural(pendingDelete.attempt_count, "past attempt")}. Past attempts cannot be recovered.`
    : "";

  return (
    <div className="wrap">
      <Crumbs trail={[{ label: "groups", to: "/" }, { label: group }]} />

      <header>
        <h1>{groupLabel(group)}</h1>
        <p className="lede">
          Start a question to answer it out loud, or review what you said last time.
        </p>
      </header>

      <form className="add-form" onSubmit={addQuestion}>
        <label className="sr-only" htmlFor="new-question">
          New question
        </label>
        <textarea
          id="new-question"
          className="field"
          rows={2}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Add a question — paste one you were asked, or write the one you keep dodging."
        />
        <button type="submit" className="btn btn-primary" disabled={adding || !draft.trim()}>
          {adding ? "Adding…" : "Add"}
        </button>
      </form>

      {error ? (
        <Notice tone="bad" title="Couldn&rsquo;t load these questions">{error}</Notice>
      ) : null}
      {actionError ? (
        <Notice tone="bad" title="That didn&rsquo;t work">{actionError}</Notice>
      ) : null}

      <div className="list">
        {loading && !questions ? <div className="empty">Loading&hellip;</div> : null}

        {questions && questions.length === 0 ? (
          <div className="empty">No questions here yet. Add one above.</div>
        ) : null}

        {questions?.map((question) =>
          editingId === question.id ? (
            <EditRow
              key={question.id}
              question={question}
              onCancel={() => setEditingId(null)}
              onSaved={() => {
                setEditingId(null);
                reload();
              }}
              onError={setActionError}
            />
          ) : (
            <div className="row" key={question.id}>
              <span className="row-main">
                <span className="q-text">{question.description}</span>
                <span className="meta row-sub">
                  {question.attempt_count === 0
                    ? "never attempted"
                    : plural(question.attempt_count, "attempt")}
                </span>
              </span>
              <span className="row-actions">
                <Link
                  className="btn btn-primary"
                  to={`/groups/${group}/questions/${question.id}/session`}
                >
                  Start
                </Link>
                {question.attempt_count === 0 ? (
                  <span className="btn" aria-disabled="true" title="No attempts to review yet">
                    Review
                  </span>
                ) : (
                  <Link
                    className="btn"
                    to={`/groups/${group}/questions/${question.id}/review`}
                  >
                    Review
                  </Link>
                )}
                <button
                  type="button"
                  className="btn btn-quiet"
                  onClick={() => setEditingId(question.id)}
                >
                  Edit
                </button>
                <button
                  type="button"
                  className="btn btn-quiet btn-danger"
                  onClick={() => setPendingDelete(question)}
                >
                  Delete
                </button>
              </span>
            </div>
          ),
        )}
      </div>

      <ConfirmDialog
        open={pendingDelete !== null}
        title="Delete this question?"
        body={deleteBody}
        confirmLabel={
          pendingDelete && pendingDelete.attempt_count > 0
            ? `Delete question and ${plural(pendingDelete.attempt_count, "attempt")}`
            : "Delete question"
        }
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
      />
    </div>
  );
}

/** Inline editor for one question's text — the only editable field it has. */
function EditRow({
  question,
  onCancel,
  onSaved,
  onError,
}: {
  question: QuestionSummary;
  onCancel(): void;
  onSaved(): void;
  onError(message: string): void;
}) {
  const api = useApi();
  const [text, setText] = useState(question.description);
  const [saving, setSaving] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!text.trim()) return;
    setSaving(true);
    try {
      await api.updateQuestion(question.id, text);
      onSaved();
    } catch (cause) {
      onError(messageFor(cause));
      onCancel();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="row">
      <form className="add-form edit-form" onSubmit={save}>
        <label className="sr-only" htmlFor={`edit-${question.id}`}>
          Question text
        </label>
        <textarea
          id={`edit-${question.id}`}
          className="field"
          rows={3}
          value={text}
          autoFocus
          onChange={(event) => setText(event.target.value)}
        />
        <div className="stack">
          <button type="submit" className="btn btn-primary" disabled={saving || !text.trim()}>
            {saving ? "Saving…" : "Save"}
          </button>
          <button type="button" className="btn" onClick={onCancel} disabled={saving}>
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
