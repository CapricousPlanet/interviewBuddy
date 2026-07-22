/** The frontend's entire configuration surface, read from Vite env vars. */

// Mirrors architecture.md §5. Nothing else in the frontend reads import.meta.env.
//
// No secret may ever appear here. Vite inlines every VITE_-prefixed variable
// into the client bundle, so anything in this file is public by construction —
// the LLM API key stays in the backend process and never crosses this boundary
// (architecture.md §6).

export interface Config {
  apiBaseUrl: string;
  useMockApi: boolean;
}

export const config: Config = {
  apiBaseUrl: import.meta.env["VITE_API_BASE_URL"] ?? "http://localhost:8000",
  useMockApi: import.meta.env["VITE_USE_MOCK_API"] === "true",
};
