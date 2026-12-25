// npm run check: opens the built site in Chrome and fails if something a visitor relies on is broken
import assert from 'node:assert/strict'
import { chromium } from 'playwright'
import { preview } from 'vite'

const server = await preview(), url = server.resolvedUrls.local[0]
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
const visitors = {
  desktop: { viewport: { width: 1440, height: 810 } },
  phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true },
  'reduced motion': { viewport: { width: 1440, height: 810 }, reducedMotion: 'reduce' },
}
for (const [name, options] of Object.entries(visitors)) {
  const page = await browser.newPage(options), broken = []
  page.on('pageerror', e => broken.push(e.message)); page.on('response', r => { if (r.status() >= 400) broken.push(`${r.status()} ${r.url()}`) })
  await page.goto(url + '?software'); await page.waitForSelector('html.gl', { timeout: 60_000 })
  // the climb ends with him on the summit, the mountain as tall as the path needs it and, where the stops hang on the ridge, every one of them lit
  await page.evaluate(() => { const r = document.querySelector('.trail').getBoundingClientRect(); scrollTo({ top: r.bottom + scrollY - innerHeight * .5, behavior: 'instant' }) })
  await page.waitForFunction(() => {
    const him = document.querySelector('.climber').getBoundingClientRect(), path = document.querySelector('.walked').getBoundingClientRect()
    const [rock, chart] = ['.massif', '.climb svg'].map(s => document.querySelector(s).getBoundingClientRect().height)
    return Math.abs(him.left + him.width * .393 - path.right) < 4 && Math.abs(him.bottom - path.top) < 6 && Math.abs(rock - chart * 1.6) < 2 && (innerWidth <= 900 || !document.querySelector('.climb li:not(.on)'))
  }, null, { timeout: 15_000 })
  // every menu link ends where its content can be read
  for (const [link, content] of [['Work', '#sef-kopilot h3'], ['Contact', '.mail a'], ['About', '.about h2'], ['Home', '.hero .actions']]) {
    await page.locator('.nav a', { hasText: link }).click()
    await page.waitForFunction(([link, content]) => {
      const e = document.querySelector(content), r = e.getBoundingClientRect()
      return r.top >= 0 && r.bottom <= innerHeight && e.checkVisibility({ opacityProperty: true }) && document.querySelector('.nav [aria-current]').textContent === link
    }, [link, content], { timeout: 15_000 })
  }
  assert.equal(await page.evaluate(() => Math.max(innerWidth, document.documentElement.scrollWidth)), options.viewport.width, 'the page is wider than the screen')
  await page.evaluate(() => document.querySelectorAll('img').forEach(i => { i.loading = 'eager' })); await page.waitForLoadState('networkidle')
  assert.deepEqual(broken, [], name); console.log('ok', name); await page.close()
}
await browser.close(); server.httpServer.close()
