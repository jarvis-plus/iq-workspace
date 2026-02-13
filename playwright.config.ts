import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: '.',
  testMatch: 'test.spec.ts',
  timeout: 120_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: 'https://jarvis.tail6a9bde.ts.net/iqlabs',
    headless: true,
  },
  reporter: 'list',
});
