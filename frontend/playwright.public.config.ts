import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: 'public-tests',
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:3100', launchOptions: {executablePath: process.env.CHROMIUM} },
  webServer: {command: 'npm run start -- -p 3100', url: 'http://127.0.0.1:3100'},
});
