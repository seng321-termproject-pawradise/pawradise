// Run from the frontend folder: node --test src/pages/animalDetail.test.js
import assert from 'node:assert/strict'
import { describe, test } from 'node:test'

import {
  ageLabel,
  animalSubtitle,
  applyAvailability,
  applyPath,
  detailView,
  imageUrlsOf,
  normalizeAnimal,
  parseAnimalId,
} from './animalDetail.js'

// Shape of the getAnimal 200 response (api/openapi.yaml, backend AnimalOut).
const milo = {
  id: 42,
  shelterId: 3,
  name: 'Milo',
  species: 'Dog',
  breed: 'Golden Retriever',
  ageYears: 2,
  gender: 'Male',
  description: 'Friendly and vaccinated.',
  imageUrls: ['https://images.example.com/animals/milo-1.jpg', 'https://images.example.com/animals/milo-2.jpg'],
  status: 'Available',
  ownerAdopterId: null,
  createdAt: '2026-11-01T09:00:00Z',
  updatedAt: '2026-11-01T09:00:00Z',
}
const adopter = { id: 7, role: 'ADOPTER', banned: false }

describe('parseAnimalId (route parameter)', () => {
  test('a positive whole number is the animal id', () => {
    assert.equal(parseAnimalId('42'), 42)
    assert.equal(parseAnimalId('1'), 1)
  })

  for (const value of ['0', '-1', '1.5', 'abc', '', '042', '1e3', ' 5', undefined, '99999999999999999999']) {
    test(`"${value}" is not a valid id (shown as not found, no API call)`, () => {
      assert.equal(parseAnimalId(value), null)
    })
  }
})

describe('normalizeAnimal (response check)', () => {
  test('an Animal object is returned unchanged', () => {
    assert.equal(normalizeAnimal(milo), milo)
  })

  test('a response without an id, an array or null is an error', () => {
    assert.throws(() => normalizeAnimal({ name: 'x' }))
    assert.throws(() => normalizeAnimal([milo]))
    assert.throws(() => normalizeAnimal(null))
  })
})

describe('detailView (screen state)', () => {
  test('loading', () => {
    assert.equal(detailView({ loading: true, error: null, animal: null }), 'loading')
  })

  test('successful response', () => {
    assert.equal(detailView({ loading: false, error: null, animal: milo }), 'ready')
  })

  test('404 is not found', () => {
    assert.equal(detailView({ loading: false, error: { status: 404 }, animal: null }), 'notFound')
  })

  test('403 is forbidden', () => {
    assert.equal(detailView({ loading: false, error: { status: 403 }, animal: null }), 'forbidden')
  })

  test('server, network and unexpected response errors are errors (retry offered)', () => {
    for (const error of [{ status: 500 }, { status: 0 }, new Error('Unexpected response')]) {
      assert.equal(detailView({ loading: false, error, animal: null }), 'error')
    }
  })
})

describe('display helpers', () => {
  test('subtitle: breed · age · gender', () => {
    assert.equal(animalSubtitle(milo), 'Golden Retriever · 2 years · Male')
  })

  test('subtitle uses species without a breed and skips missing values', () => {
    assert.equal(animalSubtitle({ ...milo, breed: '', gender: undefined }), 'Dog · 2 years')
  })

  test('ageLabel', () => {
    assert.equal(ageLabel(0), 'Under 1 year')
    assert.equal(ageLabel(1), '1 year')
    assert.equal(ageLabel(2), '2 years')
    assert.equal(ageLabel(null), '')
  })

  test('all HTTP(S) image URLs are kept in order', () => {
    assert.deepEqual(imageUrlsOf(milo), milo.imageUrls)
  })

  test('unusable image URLs are dropped (placeholder when none is left)', () => {
    assert.deepEqual(imageUrlsOf({ imageUrls: ['ftp://x/a.jpg', ' https://img/b.png ', 'javascript:alert(1)', 5] }), [
      'https://img/b.png',
    ])
    assert.deepEqual(imageUrlsOf({ imageUrls: [] }), [])
    assert.deepEqual(imageUrlsOf({}), [])
  })
})

describe('Apply to adopt (navigation to Screen 5)', () => {
  test('the apply link carries the animal id', () => {
    assert.equal(applyPath(42), '/animals/42/apply')
  })

  test('an Adopter who is not banned can apply for an Available animal', () => {
    assert.deepEqual(applyAvailability(milo, adopter), { allowed: true, reason: '' })
  })

  for (const status of ['Reserved', 'Adopted', 'Archived']) {
    test(`no apply for a ${status} animal`, () => {
      const result = applyAvailability({ ...milo, status }, adopter)
      assert.equal(result.allowed, false)
      assert.match(result.reason, /not available/)
    })
  }

  test('a banned Adopter cannot apply (BR-07)', () => {
    const result = applyAvailability(milo, { ...adopter, banned: true })
    assert.equal(result.allowed, false)
    assert.match(result.reason, /banned/)
  })

  test('other roles cannot apply', () => {
    for (const role of ['SHELTER_OWNER', 'ADMIN']) {
      assert.equal(applyAvailability(milo, { id: 1, role, banned: false }).allowed, false)
    }
  })
})
