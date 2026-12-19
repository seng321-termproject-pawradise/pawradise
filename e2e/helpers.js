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
  // The URL can change while registration inputs with the same names are still mounted.
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible()
  if (role) await expect(page.locator('#login-email')).toHaveValue(email)
  else await page.locator('#login-email').fill(email)
  await page.locator('#login-password').pressSequentially(password)
  await page.locator('button[type=submit]').click()
  await expect(page).toHaveURL(/\/(animals|admin|shelter)\b/)
}

async function confirm(page, name, action = name) {
  await page.getByRole('button', { name, exact: true }).click()
  await page.getByRole('dialog').getByRole('button', { name: action, exact: true }).click()
}

const row = (page, text) => page.getByRole('row').filter({ hasText: text })

async function publishDog(browser, owner) {
  const id = randomUUID().slice(0, 8)
  const shelter = 'Paws ' + id
  const dog = 'Luna ' + id
  const admin = await browser.newPage()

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
  return { dog, id, admin }
}

module.exports = { signIn, fill, row, confirm, publishDog }
