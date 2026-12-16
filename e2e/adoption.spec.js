const { test, expect } = require('@playwright/test')
const { randomUUID } = require('node:crypto')

async function fill(page, fields) {
  for (const [name, value] of Object.entries(fields)) {
    await page.locator('[name="' + name + '"]').fill(value)
  }
}

async function signIn(page, email, role) {
  const password = process.env.E2E_PASSWORD
  if (role) {
    await page.goto('/register')
    await page.getByText(role, { exact: true }).click()
    await fill(page, { fullName: role, email, password, confirmPassword: password })
    await page.locator('button[type=submit]').click()
    await expect(page).toHaveURL('/login')
  } else {
    await page.goto('/login')
  }
  await fill(page, { email, password })
  await page.locator('button[type=submit]').click()
  await expect(page).toHaveURL(/\/(animals|admin|shelter)\b/)
}

async function confirm(page, name) {
  await page.getByRole('button', { name, exact: true }).click()
  await page.getByRole('dialog').getByRole('button', { name, exact: true }).click()
}

test('an approved shelter can publish a dog, accept an application and record handover', async ({ browser, page: owner }) => {
  const id = randomUUID().slice(0, 8)
  const shelter = 'Paws ' + id
  const dog = 'Luna ' + id
  const admin = await browser.newPage()
  const adopter = await browser.newPage()
  const row = (page, text) => page.getByRole('row').filter({ hasText: text })

  await test.step('Register the shelter and approve it as admin', async () => {
    await signIn(owner, id + '@example.com', 'Shelter Owner')
    await owner.goto('/shelter/profile')
    await fill(owner, {
      name: shelter, address: '12 Park Street', phone: '05551234567',
      contactEmail: id + '@example.com',
    })
    await owner.locator('button[type=submit]').click()
    await expect(owner.getByText(/waiting for admin review/)).toBeVisible()

    await signIn(admin, 'admin@example.com')
    await admin.goto('/admin/shelter-requests')
    await row(admin, shelter).getByText('Review').click()
    await confirm(admin, 'Approve')
    await expect(admin.getByText(/shelter registration was approved/)).toBeVisible()
  })

  await test.step('Publish an available dog', async () => {
    await owner.goto('/shelter/animals/new')
    await fill(owner, { name: dog, species: 'Dog', ageYears: '2' })
    const image = new URL('/dog.svg', owner.url())
    await owner.getByPlaceholder('https://images.example.com/pet.jpg').fill(image.href)
    await owner.getByRole('button', { name: 'Save animal' }).click()
    await expect(row(owner, dog)).toContainText('Available')
  })

  await test.step('Register an adopter and apply from the listing', async () => {
    await signIn(adopter, 'adopter-' + id + '@example.com', 'Adopter')
    await adopter.goto('/animals')
    await adopter.getByRole('link', { name: 'View details of ' + dog }).click()
    await adopter.getByRole('link', { name: 'Apply to adopt' }).click()
    await adopter.locator('[name=livingArrangement]').selectOption('HOUSE')
    await adopter.getByRole('button', { name: 'Submit application' }).click()
    await expect(adopter.getByRole('status').filter({ hasText: dog })).toContainText('Pending')
  })

  await test.step('Approve the pending application and verify the reservation', async () => {
    await owner.goto('/shelter/applications')
    await expect(row(owner, dog)).toContainText('Pending')
    await row(owner, dog).getByText('Review').click()
    await confirm(owner, 'Approve')
    await expect(owner.getByText(/is now reserved/)).toBeVisible()
    await owner.goto('/shelter/animals')
    await expect(row(owner, dog)).toContainText('Reserved')
  })

  await test.step('Record handover and verify persisted adoption', async () => {
    await row(owner, dog).getByText('Handover').click()
    await confirm(owner, 'Record handover')
    await expect(owner.getByRole('status')).toContainText(dog + ' is now Adopted')
    await owner.goto('/shelter/animals')
    await expect(row(owner, dog)).toContainText('Adopted')
    await expect(row(owner, dog).getByRole('link', { name: 'Handover' })).toHaveCount(0)
  })
})
