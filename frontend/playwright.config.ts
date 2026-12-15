import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  use: {
    baseURL: "http://localhost:3000",
    launchOptions: { executablePath: process.env.CHROMIUM },
  },
  webServer: [
    {
      command: "cd ../backend && .venv/Scripts/python.exe -m uvicorn app.main:create_app --factory --port 8000",
      url: "http://localhost:8000/docs",
      reuseExistingServer: true,
    },
    {
      command: "npm run dev",
      url: "http://localhost:3000",
      reuseExistingServer: true,
    },
  ],
});
