import { randomBytes } from "node:crypto";
import { defineConfig } from "@playwright/test";

// Each test invocation owns its service and credentials. Reusing a developer's
// already-running API would make fixture tests write to their real database.
process.env.EVALFORGE_E2E_TOKEN ??= randomBytes(32).toString("base64url");

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  retries: 0,
  timeout: 45_000,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:4179",
    viewport: { width: 1440, height: 960 },
    colorScheme: "dark",
    reducedMotion: "reduce",
    launchOptions: { executablePath: process.env.EVALFORGE_CHROME },
  },
  webServer: [
    {
      command: "uv run --locked python frontend/e2e/serve_api.py",
      cwd: "..",
      url: "http://127.0.0.1:8129/health",
      reuseExistingServer: false,
      timeout: 90_000,
      env: { EVALFORGE_ACCESS_TOKEN: process.env.EVALFORGE_E2E_TOKEN },
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 4179 --strictPort",
      url: "http://127.0.0.1:4179",
      reuseExistingServer: false,
      env: { EVALFORGE_API_TARGET: "http://127.0.0.1:8129" },
    },
  ],
});
