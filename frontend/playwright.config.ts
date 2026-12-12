import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
const edge = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 90000,
  outputDir: "../.runtime/playwright",
  use: {
    baseURL: "http://127.0.0.1:8011",
    viewport: { width: 1440, height: 960 },
    launchOptions: {
      args: [
        "--renderer-process-limit=1",
        "--disable-gpu",
        "--disable-extensions",
      ],
      ...(existsSync(edge) ? { executablePath: edge } : {}),
    },
  },
  webServer: {
    command: "python ../scripts/test_server.py",
    url: "http://127.0.0.1:8011/api/health/",
    timeout: 90000,
  },
});
