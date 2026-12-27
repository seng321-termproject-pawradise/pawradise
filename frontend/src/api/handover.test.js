// Tests for api/handover.js: the requests Screen 15 sends (handover, cancel reservation, loading).
// Run from the frontend folder: node --test src/api/handover.test.js
// fetch is replaced by a stub that records the request and returns a prepared response.
import assert from 'node:assert/strict'
import { afterEach, beforeEach, describe, test } from 'node:test'

import { cancelReservation, getAnimalSafe, getApprovedApplication, recordHandover } from './handover.js'

let requests
let nextResponse
const realFetch = globalThis.fetch

function respond(status, body) {
  nextResponse = { status, body }
}

beforeEach(() => {
  requests = []
  respond(200, {})
  globalThis.fetch = async (url, options) => {
    requests.push({ url, method: options.method })
    const { status, body } = nextResponse
    return { status, ok: status >= 200 && status < 300, json: async () => body }
  }
})

afterEach(() => {
  globalThis.fetch = realFetch
})

describe('cancelReservation (OI-01, K35)', () => {
  test('sends POST /api/animals/{animalId}/cancel-reservation', async () => {
    await cancelReservation(42)
    assert.deepEqual(requests, [{ url: '/api/animals/42/cancel-reservation', method: 'POST' }])
  })

  test('returns the updated animal', async () => {
    respond(200, { id: 42, status: 'Available', ownerAdopterId: null })
    const animal = await cancelReservation(42)
    assert.equal(animal.status, 'Available')
    assert.equal(animal.ownerAdopterId, null)
  })

  test('409 (animal not Reserved) is passed on with its status and message', async () => {
    respond(409, { status: 409, error: 'CONFLICT', message: 'The animal is not Reserved.' })
    await assert.rejects(cancelReservation(42), (error) => {
      assert.equal(error.status, 409)
      assert.equal(error.message, 'The animal is not Reserved.')
      return true
    })
  })
})

describe('other Screen 15 requests', () => {
  test('recordHandover sends POST /api/animals/{animalId}/handover', async () => {
    await recordHandover(7)
    assert.deepEqual(requests, [{ url: '/api/animals/7/handover', method: 'POST' }])
  })

  test('getApprovedApplication returns the first approved application or null', async () => {
    respond(200, [{ id: 5, status: 'Approved' }])
    assert.deepEqual(await getApprovedApplication(7), { id: 5, status: 'Approved' })
    assert.equal(requests[0].url, '/api/applications?animalId=7&status=Approved')

    respond(200, [])
    assert.equal(await getApprovedApplication(7), null)
  })

  test('getAnimalSafe returns null when the animal cannot be loaded', async () => {
    respond(404, { status: 404, message: 'Not found' })
    assert.equal(await getAnimalSafe(7), null)
  })
})
