const { test, expect } = require('@playwright/test')
const { signIn, row, confirm, publishDog } = require('./helpers')

test('an approved shelter can publish a dog, accept an application and record handover', async ({ browser, page: owner }) => {
  const { dog, id } = await publishDog(browser, owner)
  const adopter = await browser.newPage()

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
