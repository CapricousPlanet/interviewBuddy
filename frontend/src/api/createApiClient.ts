/** Picks which ApiClient implementation the app runs against. */

// The frontend's composition root, and the only module that names a concrete
// client. Screens depend on the ApiClient interface alone.

import type { ApiClient } from "./client";
import { createHttpClient } from "./httpClient";
import { createMockClient } from "./mockClient";
import { config } from "../config";

export function createApiClient(): ApiClient {
  return config.useMockApi ? createMockClient() : createHttpClient(config.apiBaseUrl);
}
