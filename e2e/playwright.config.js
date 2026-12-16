const { defineConfig } = require('@playwright/test')
const { randomBytes } = require('node:crypto')

const baseURL = 'http://127.0.0.1:18765'
process.env.E2E_PASSWORD ??= randomBytes(16).toString('hex')

module.exports = defineConfig({
  testMatch: '**/*.spec.js',
  forbidOnly: !!process.env.CI,
  timeout: 60_000,
  use: { baseURL, screenshot: 'only-on-failure' },
  webServer: {
    command: 'npm --prefix ../frontend run build && python serve.py',
    url: baseURL + '/api/health',
    reuseExistingServer: false,
    timeout: 90_000,
  },
})
