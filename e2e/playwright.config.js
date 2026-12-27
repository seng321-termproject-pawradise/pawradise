const { defineConfig } = require('@playwright/test')
const { randomBytes } = require('node:crypto')

const baseURL = 'http://127.0.0.1:18765'
process.env.E2E_PASSWORD ??= randomBytes(16).toString('hex')

const sizes = [[360, 800], [768, 1024], [1440, 900]]
const matrix = ['chromium', 'firefox', 'webkit'].flatMap(browserName =>
  sizes.map(([width, height]) => ({
    name: browserName + '-' + width,
    use: { browserName, viewport: { width, height } },
  }))
)
for (const channel of ['chrome', 'msedge']) {
  matrix.push({ name: channel, use: { channel, viewport: { width: 1440, height: 900 } } })
}

module.exports = defineConfig({
  projects: process.env.E2E_MATRIX === '1' ? matrix : [{ name: 'chromium' }],
  workers: 1,
  testMatch: '**/*.spec.js',
  forbidOnly: !!process.env.CI,
  timeout: 60_000,
  reporter: [
    ['list'],
    ['html', { open: 'never' }],
    ['junit', { outputFile: 'results/junit.xml' }],
  ],
  use: { baseURL, screenshot: 'only-on-failure' },
  webServer: {
    command: 'npm --prefix ../frontend run build && python serve.py',
    url: baseURL + '/api/health',
    reuseExistingServer: false,
    timeout: 90_000,
  },
})
