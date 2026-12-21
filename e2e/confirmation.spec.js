const { test, expect } = require('@playwright/test')
const { randomUUID } = require('node:crypto')

// NFR-04: exercise the UI against real records, then read them back independently.
test('cancel leaves withdrawal, approval, rejection, archive and ban unchanged', async ({ page, request }) => {
  test.setTimeout(90_000)
  const id = randomUUID().slice(0, 8)
  const password = process.env.E2E_PASSWORD

  async function post(path, data, headers) {
    const response = await request.post('/api' + path, { data, headers })
    expect(response.ok(), path).toBeTruthy()
    return response.json()
  }

  async function account(email, role) {
    if (role) await post('/auth/register', { email, password, fullName: role, role })
    const session = await post('/auth/login', { email, password })
    return { email, headers: { Authorization: 'Bearer ' + session.accessToken } }
  }

  const admin = await account('admin@example.com')
  const owner = await account('owner-' + id + '@example.com', 'SHELTER_OWNER')
  const adopter = await account('user-' + id + '@example.com', 'ADOPTER')
  const shelter = await post('/shelters', {
    name: 'Rescue ' + id, address: '12 Park Street', phone: '05551234567', contactEmail: owner.email,
  }, owner.headers)
  await post('/admin/shelters/' + shelter.id + '/approve', undefined, admin.headers)
  const animal = await post('/animals', {
    name: 'Poppy ' + id, species: 'Dog', ageYears: 2, breed: 'Mixed', gender: 'Female',
    imageUrls: [new URL('/dog.svg', test.info().project.use.baseURL).href],
  }, owner.headers)
  const application = await post('/applications', {
    animalId: animal.id, livesInApartment: false, documents: [],
  }, adopter.headers)

  const mutations = []
  page.on('request', req => {
    if (['POST', 'PATCH', 'PUT', 'DELETE'].includes(req.method())) mutations.push(req.url())
  })

  async function login(user) {
    await page.goto('/login')
    await page.locator('#login-email').fill(user.email)
    await page.locator('#login-password').pressSequentially(password)
    await page.locator('button[type=submit]').click()
    await expect(page.getByRole('button', { name: 'Log out' })).toBeVisible()
  }

  async function logout() {
    await page.getByRole('button', { name: 'Log out' }).click()
    await expect(page).toHaveURL(/\/login/)
  }

  async function read(path, user) {
    const response = await request.get('/api' + path, { headers: user.headers })
    expect(response.status()).toBe(200)
    return response.json()
  }

  async function snapshot() {
    const [pet, record, users] = await Promise.all([
      read('/animals/' + animal.id, owner),
      read('/applications/' + application.id, adopter),
      read('/admin/users', admin),
    ])
    const user = users.find(item => item.email === adopter.email)
    expect(user.banned).toBe(false)
    expect(pet.status).toBe('Available')
    expect(record.status).toBe('Pending')
    return { pet, record, user }
  }

  async function cancel(name, warning, scope = page) {
    await test.step(name, async () => {
      const before = await snapshot()
      mutations.length = 0
      await scope.getByRole('button', { name, exact: true }).click()
      const dialog = page.getByRole('dialog')
      await expect(dialog).toContainText(warning)
      await dialog.getByRole('button', { name: 'Cancel', exact: true }).click()
      await expect(dialog).toBeHidden()
      expect(await snapshot()).toEqual(before)
      expect(mutations).toEqual([])
    })
  }

  await login(adopter)
  await page.goto('/my-applications/' + application.id)
  await cancel('Withdraw application', /cannot be undone/i)
  await logout()
  await login(owner)
  await page.goto('/shelter/applications/' + application.id)
  await cancel('Approve', /other Pending applications.*rejected automatically/i)
  await cancel('Reject', /animal stays available/i)
  await page.goto('/shelter/animals')
  await cancel('Archive', /no longer be visible/i, page.getByRole('row').filter({ hasText: animal.name }))
  await logout()
  await login(admin)
  await page.goto('/admin/users')
  await cancel('Ban', /Pending adoption applications.*rejected automatically/i,
    page.getByRole('row').filter({ hasText: adopter.email }))
})
