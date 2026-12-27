const { test, expect } = require('@playwright/test')
const { randomUUID } = require('node:crypto')
const { signIn, fill, row, confirm, publishDog } = require('./helpers')

test('adopters cannot access owner or admin routes and logout ends access', async ({ page }) => {
  await signIn(page, randomUUID() + '@example.com', 'Adopter')
  for (const path of ['/shelter/applications', '/shelter/animals/new', '/admin/users']) {
    await page.goto(path)
    await expect(page).toHaveURL('/error/403')
  }
  await page.goto('/animals')
  await page.getByRole('button', { name: 'Log out' }).click()
  await expect(page).toHaveURL(/\/login/)
  await page.goto('/my-applications')
  await expect(page).toHaveURL(/\/login/)
})

async function startApplication(browser, owner) {
  const { dog, id, admin } = await publishDog(browser, owner)
  const adopter = await browser.newPage()
  const email = 'applicant-' + id + '@example.com'
  await signIn(adopter, email, 'Adopter')
  await adopter.goto('/animals')
  await adopter.locator('[name=species]').selectOption('Dog')
  await adopter.getByRole('button', { name: 'Apply filters' }).click()
  await adopter.getByRole('link', { name: 'View details of ' + dog }).click()
  await adopter.getByRole('link', { name: 'Apply to adopt' }).click()
  await adopter.locator('[name=livingArrangement]').selectOption('HOUSE')
  return { adopter, dog, admin, email, form: adopter.url() }
}

const submit = page => page.getByRole('button', { name: 'Submit application' }).click()

async function apply(page, status = 201) {
  const response = page.waitForResponse(r =>
    r.url().endsWith('/api/applications') && r.request().method() === 'POST')
  await submit(page)
  expect((await response).status()).toBe(status)
  if (status === 201) await expect(page.getByText('Application submitted')).toBeVisible()
}

test('BR-06 requires apartment permission for a dog before approval', async ({ browser, page }) => {
  const { adopter, dog } = await startApplication(browser, page)
  await adopter.locator('[name=livingArrangement]').selectOption('APARTMENT')
  await submit(adopter)
  await expect(adopter.getByText(/Add the link to your apartment permission/)).toBeVisible()
  await fill(adopter, { permissionUrl: 'https://example.com/permission.pdf' })
  await apply(adopter)
  await page.goto('/shelter/applications')
  await row(page, dog).getByText('Review').click()
  await confirm(page, 'Approve')
  await expect(page.getByText(/is now reserved/)).toBeVisible()
})

test('K23 rejects a duplicate with 409 and allows reapplication after withdrawal and rejection', async ({ browser, page }) => {
  const { adopter, form, dog } = await startApplication(browser, page)
  await apply(adopter)
  await adopter.getByText('View my application').click()
  await expect(adopter.getByText('Withdraw application')).toBeVisible()
  const detail = adopter.url()
  async function reapply(status) {
    await adopter.goto(form)
    await adopter.locator('[name=livingArrangement]').selectOption('HOUSE')
    await apply(adopter, status)
  }
  await reapply(409)
  await expect(adopter.getByText(/already have a pending application/i)).toBeVisible()
  await adopter.goto(detail)
  await confirm(adopter, 'Withdraw application', 'Withdraw')
  await expect(adopter.getByText('You withdrew this application.')).toBeVisible()
  await reapply(201)
  await page.goto('/shelter/applications')
  await row(page, dog).filter({ hasText: 'Pending' }).getByText('Review').click()
  await confirm(page, 'Reject')
  await expect(page.getByText('The application was rejected.')).toBeVisible()
  await reapply(201)
})

test('BR-07 ban rejects a pending application, blocks login and unban preserves rejection', async ({ browser, page }) => {
  const { admin, email, adopter, dog } = await startApplication(browser, page)
  await apply(adopter)
  await admin.goto('/admin/users')
  const user = row(admin, email)
  await user.getByRole('button', { name: 'Ban', exact: true }).click()
  await admin.getByRole('dialog').getByRole('button', { name: 'Ban', exact: true }).click()
  await expect(user).toContainText('Banned')
  await page.goto('/shelter/applications')
  await expect(row(page, dog)).toContainText('Rejected')
  const login = await browser.newPage()
  await login.goto('/login')
  await fill(login, { email, password: process.env.E2E_PASSWORD })
  await login.locator('button[type=submit]').click()
  await expect(login.getByRole('alert')).toContainText(/banned/i)
  await user.getByText('Unban').click()
  await admin.getByRole('dialog').getByText('Unban', { exact: true }).click()
  await expect(user).toContainText('Active')
  await signIn(login, email)
  await login.goto('/my-applications')
  await expect(login.getByText('Rejected', { exact: true })).toBeVisible()
})

test('K35 keeps or cancels a reservation on Screen 15 and permits reapplication', async ({ browser, page }) => {
  const { adopter, dog, form } = await startApplication(browser, page)
  await apply(adopter)
  await page.goto('/shelter/applications')
  await row(page, dog).getByText('Review').click()
  await confirm(page, 'Approve')
  await expect(page.getByText(/is now reserved/)).toBeVisible()
  await page.goto('/shelter/animals')
  await row(page, dog).getByText('Handover').click()

  const cancellations = []
  page.on('request', request => {
    if (request.method() === 'POST' && request.url().endsWith('/cancel-reservation')) {
      cancellations.push(request.url())
    }
  })
  await confirm(page, 'Cancel reservation', 'Keep reservation')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.reload()
  await expect(page.getByRole('button', { name: 'Cancel reservation' })).toBeEnabled()
  expect(cancellations).toHaveLength(0)

  const result = page.waitForResponse(r =>
    r.request().method() === 'POST' && r.url().endsWith('/cancel-reservation'))
  await confirm(page, 'Cancel reservation')
  const response = await result
  expect(response.status()).toBe(200)
  expect(await response.json()).toMatchObject({ name: dog, status: 'Available', ownerAdopterId: null })
  await expect(page.getByRole('status')).toContainText('Reservation cancelled')
  expect(cancellations).toHaveLength(1)
  await page.goto('/shelter/animals')
  await expect(row(page, dog)).toContainText('Available')
  await expect(row(page, dog).getByText('Handover')).toHaveCount(0)
  await adopter.goto('/my-applications')
  await expect(adopter.getByText('Rejected', { exact: true })).toBeVisible()
  await adopter.goto(form)
  await adopter.locator('[name=livingArrangement]').selectOption('HOUSE')
  await apply(adopter)
})
