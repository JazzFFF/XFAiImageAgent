import { chromium } from 'playwright'
import fs from 'fs'

const outDir = '<PROJECT_ROOT>/all_docs/qa/evidence/m6/'
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } })
await page.route('**/*', (route) => {
  if (route.request().resourceType() === 'font') return route.abort()
  return route.continue()
})
await page.addInitScript(() => {
  localStorage.setItem('xfai_onboarding_done', 'done')
  Object.defineProperty(document, 'fonts', {
    get: () => ({
      ready: Promise.resolve(),
      status: 'loaded',
      check: () => true,
      load: async () => [],
      addEventListener() {},
      removeEventListener() {},
    }),
  })
})
const base = 'http://127.0.0.1:3101'

async function shot(path, file, action) {
  await page.goto(base + path, { waitUntil: 'domcontentloaded', timeout: 20000 })
  if (action) await action()
  await page.waitForTimeout(800)
  const cdp = await page.context().newCDPSession(page)
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', fromSurface: true })
  fs.writeFileSync(outDir + file, Buffer.from(data, 'base64'))
  console.log('ok', file)
}

await shot('/projects', 'SCR-07-projects.png')
await shot('/projects', 'SCR-07b-project-cards.png', async () => {
  await page.getByRole('button', { name: '卡' }).click()
  await page.waitForTimeout(400)
})
await shot('/projects', 'SCR-07c-projects-empty-search.png', async () => {
  await page.getByRole('button', { name: '表' }).click()
  await page.getByPlaceholder('搜索项目…').fill('__no_match_xfai__')
  await page.getByRole('button', { name: '搜索' }).click()
  await page.waitForTimeout(600)
})

await browser.close()
