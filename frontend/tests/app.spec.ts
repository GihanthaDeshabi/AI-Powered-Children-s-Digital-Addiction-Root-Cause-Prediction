import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

const password = process.env.DEMO_PASSWORD ?? 'Clinic!2026'

async function signIn(page: Page) {
  await page.goto('/login')
  await page.getByLabel('E-mail').fill('doctor@clinic.example')
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: /Good (morning|afternoon|evening)/ })).toBeVisible()
}

async function expectAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
  expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([])
}

test('pages need a session, and a wrong password is explained', async ({ page }) => {
  await page.goto('/reports')
  await expect(page).toHaveURL(/login/)
  await page.getByLabel('E-mail').fill('stranger@clinic.example')
  await page.getByLabel('Password').fill('wrong')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('alert')).toContainText('not correct')
  await expectAccessible(page)
})

test('a spoken interview becomes a signed report', async ({ page }) => {
  const problems: string[] = []
  page.on('pageerror', (e) => problems.push(e.message))
  page.on('console', (m) => m.type() === 'error' && !m.text().includes('401') && problems.push(m.text()))
  await signIn(page)
  const name = `Browser Test ${Date.now()}`
  await page.goto('/children')
  await page.getByRole('button', { name: 'Add a child' }).click()
  await page.getByLabel("Child's name").fill(name)
  await page.getByLabel('Date of birth').fill(`${new Date().getFullYear() - 8}-01-01`)
  await page.getByLabel('Parent or guardian').fill('Test Parent')
  await page.getByLabel('Consent given on').fill('2025-06-01')
  await page.getByRole('button', { name: 'Add child' }).click()
  await expect(page.getByRole('heading', { name })).toBeVisible()
  await page.getByRole('button', { name: 'Start interview' }).click()

  await page.getByRole('radio', { name: 'Zara' }).click()
  await expectAccessible(page)
  await page.getByRole('button', { name: 'Talk with Zara' }).click()
  await expect(page.getByRole('heading', { name: /I'm Zara/ })).toBeVisible()
  await page.getByRole('button', { name: "Let's start" }).click()
  await page.getByRole('button', { name: 'Tap and talk' }).click()
  await expect(page.getByText('Zara is listening')).toBeVisible()
  await page.waitForTimeout(6000)
  await page.getByRole('button', { name: "I'm done talking" }).click()
  await expect(page.getByText(/worried/i)).toBeVisible({ timeout: 30_000 })
  await expectAccessible(page)

  // An interrupted interview continues where it stopped.
  await page.reload()
  await page.getByRole('button', { name: "Let's carry on" }).click()
  for (let i = 0; i < 4; i++) {
    await page.getByRole('button', { name: 'Type instead' }).click()
    await page.getByRole('textbox', { name: 'Answer' }).fill('I feel worried and it helps me to calm down')
    await page.getByRole('button', { name: 'Save answer' }).click()
    await page.getByRole('button', { name: 'Next question' }).click()
  }
  for (let i = 0; i < 5; i++) await page.getByRole('button', { name: 'Skip' }).click()
  await page.getByRole('button', { name: 'Finish and see the report' }).click()

  await expect(page.getByRole('heading', { name: 'Stress / Anxiety' })).toBeVisible()
  await expect(page.getByText('5 of 10 questions were skipped')).toBeVisible()
  await expect(page.getByText(/recognition certainty/)).toBeVisible()

  await page.getByRole('button', { name: 'Correct answer 2' }).click()
  await page.getByLabel('What the child said').fill('My uncle hits me')
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Check these answers first' })).toBeVisible()

  await page.getByLabel('Notes').fill('Follow-up in two weeks.')
  await page.getByRole('button', { name: 'Sign off' }).click()
  await page.getByRole('button', { name: 'Sign off report' }).click()
  await expect(page.getByText(/Signed off on/)).toBeVisible()
  await expect(page.getByRole('button', { name: /Correct answer/ })).toHaveCount(0)

  await page.goto('/children')
  await page.getByRole('link', { name }).click()
  await page.getByRole('button', { name: 'Delete child' }).click()
  await page.getByRole('button', { name: 'Delete permanently' }).click()
  await expect(page).toHaveURL(/\/children$/)
  await expect(page.getByRole('link', { name })).toHaveCount(0)
  expect(problems).toEqual([])
})

for (const theme of ['light', 'dark'] as const) {
  test(`every page is accessible and fits a phone (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('theme', t), theme)
    await signIn(page)
    await page.goto('/reports')
    const report = await page.locator('a[href^="/reports/"]').first().getAttribute('href')
    await page.goto('/children')
    const child = await page.getByRole('link', { name: 'Amaya Perera' }).getAttribute('href')
    for (const path of ['/', '/children', child!, '/reports', report!, '/method']) {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      await expect(page.getByRole('status')).toHaveCount(0)
      await expectAccessible(page)
      await page.setViewportSize({ width: 375, height: 800 })
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
      expect(overflow, `${path} is wider than the screen`).toBeLessThanOrEqual(0)
      await page.setViewportSize({ width: 1280, height: 800 })
    }
  })
}

test('reports can be filtered', async ({ page }) => {
  await signIn(page)
  await page.goto('/reports')
  await page.getByLabel('Cause').selectOption('loneliness')
  await expect(page.getByRole('row')).toHaveCount(2)
  await expect(page.getByRole('link', { name: 'Noah Silva' })).toBeVisible()
  await page.getByLabel('Search by child').fill('nobody')
  await expect(page.getByText('No reports match these filters')).toBeVisible()
})
