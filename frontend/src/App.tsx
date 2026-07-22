/** Maps URLs to the four screens, behind the browser-support gate. */

import { Navigate, Route, Routes } from "react-router-dom";
import { config } from "./config";
import { GroupsScreen } from "./screens/GroupsScreen";
import { QuestionsScreen } from "./screens/QuestionsScreen";
import { ReviewScreen } from "./screens/ReviewScreen";
import { SessionScreen } from "./screens/SessionScreen";
import { UnsupportedBrowserScreen } from "./screens/UnsupportedBrowserScreen";
import { isSupportedBrowser } from "./speech/support";

export function App() {
  if (!isSupportedBrowser()) return <UnsupportedBrowserScreen />;

  return (
    <>
      <header className="topbar">
        <span className="brand">
          <b>interviewBuddy</b>
        </span>
        {config.useMockApi ? (
          <span className="chip chip-warn" title="VITE_USE_MOCK_API is true">
            Fake backend
          </span>
        ) : null}
        <span className="chip">Local only</span>
      </header>

      <main>
        <Routes>
          <Route path="/" element={<GroupsScreen />} />
          <Route path="/groups/:group" element={<QuestionsScreen />} />
          <Route
            path="/groups/:group/questions/:questionId/session"
            element={<SessionScreen />}
          />
          <Route
            path="/groups/:group/questions/:questionId/review"
            element={<ReviewScreen />}
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}
