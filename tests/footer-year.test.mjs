import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { test } from 'node:test'
import { chromium } from 'playwright-core'

const files = new Set(readdirSync('out', { recursive: true }))
const origin = 'https://limitlab.test'

test('copyright year on a static export', async (t) => {
  const browser = await chromium.launch({ channel: 'chrome' })
  t.after(() => browser.close())

  for (const path of ['/', '/publications/', '/events-reports/', '/contact/']) {
    const html = readFileSync('out' + path + 'index.html', 'utf8')
    const text = html.replace(/<!--.*?-->/g, '')
    const match = text.match(/© (\d{4}) LIMIT\.Lab/)
    assert.ok(match, 'the static HTML includes the copyright year')

    for (const offset of [0, 1]) {
      const year = Number(match[1]) + offset
      await t.test(path + ' in ' + year, async (t) => {
        const page = await browser.newPage()
        t.after(() => page.close())
        const errors = []
        page.on('pageerror', (error) => errors.push(error.message))
        page.on('console', (message) => {
          if (
            message.type() === 'error' &&
            /hydration|#418/i.test(message.text())
          ) {
            errors.push(message.text())
          }
        })

        // Serve only the exported files. Never send test traffic to Analytics.
        await page.route('**/*', (route) => {
          const url = new URL(route.request().url())
          const file =
            url.pathname.slice(1) +
            (url.pathname.endsWith('/') ? 'index.html' : '')
          if (url.origin !== origin || !files.has(file)) return route.abort()
          return route.fulfill({ path: 'out/' + file })
        })
        await page.clock.setFixedTime(new Date(Date.UTC(year, 6, 1)))
        await page.goto(origin + path)
        await page.locator('#theme-mode').waitFor({ timeout: 5000 })
        assert.deepEqual(errors, [])
        await page
          .locator('footer')
          .getByText('© ' + year + ' LIMIT.Lab')
          .waitFor({ timeout: 5000 })
      })
    }
  }
})
