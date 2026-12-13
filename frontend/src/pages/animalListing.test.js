// Run from the frontend folder: node --test src/pages/animalListing.test.js
import assert from 'node:assert/strict'
import { describe, test } from 'node:test'

import {
  EMPTY_FILTERS,
  ageLabel,
  animalSummary,
  buildAnimalQuery,
  listingErrorMessage,
  normalizeAnimals,
  primaryImageUrl,
  searchAnimals,
} from './animalListing.js'

// Shape from the listAnimals example in api/openapi.yaml.
const pamuk = {
  id: 42,
  shelterId: 3,
  name: 'Pamuk',
  species: 'Dog',
  breed: 'Golden Retriever',
  ageYears: 2,
  gender: 'Female',
  description: 'Friendly and vaccinated.',
  imageUrls: ['https://images.example.com/animals/pamuk-1.jpg'],
  status: 'Available',
  ownerAdopterId: null,
  createdAt: '2026-11-01T09:00:00Z',
  updatedAt: '2026-11-01T09:00:00Z',
}
const luna = { ...pamuk, id: 43, name: 'Luna', species: 'Cat', breed: 'Tabby', ageYears: 1, imageUrls: [] }

describe('buildAnimalQuery', () => {
  test('no filters: only status=Available is sent', () => {
    assert.deepEqual(buildAnimalQuery(EMPTY_FILTERS), {
      errors: {},
      query: { status: 'Available', species: undefined, minAge: undefined, maxAge: undefined },
    })
  })

  test('species and age range are sent as numbers (the US-10 example request)', () => {
    const { errors, query } = buildAnimalQuery({ search: '', species: 'Dog', minAge: '1', maxAge: '5' })
    assert.deepEqual(errors, {})
    assert.deepEqual(query, { status: 'Available', species: 'Dog', minAge: 1, maxAge: 5 })
  })

  test('age 0 is kept and the bounds may be equal (inclusive)', () => {
    assert.deepEqual(buildAnimalQuery({ ...EMPTY_FILTERS, minAge: '0', maxAge: '0' }).query, {
      status: 'Available',
      species: undefined,
      minAge: 0,
      maxAge: 0,
    })
  })

  test('only one bound may be given', () => {
    assert.equal(buildAnimalQuery({ ...EMPTY_FILTERS, minAge: '3' }).query.maxAge, undefined)
    assert.equal(buildAnimalQuery({ ...EMPTY_FILTERS, maxAge: '3' }).query.minAge, undefined)
  })

  for (const value of ['-1', '1.5', 'two', '1e2', ' 2x']) {
    test(`invalid age "${value}" is an error and is not sent`, () => {
      const { errors } = buildAnimalQuery({ ...EMPTY_FILTERS, minAge: value })
      assert.ok(errors.minAge)
    })
  }

  test('minimum age higher than maximum age is an error', () => {
    assert.ok(buildAnimalQuery({ ...EMPTY_FILTERS, minAge: '6', maxAge: '2' }).errors.maxAge)
  })

  test('search text is never sent to the API (no such parameter)', () => {
    const { query } = buildAnimalQuery({ ...EMPTY_FILTERS, search: 'pamuk' })
    assert.equal('search' in query, false)
  })
})

describe('normalizeAnimals', () => {
  test('an array of animals is returned as it is', () => {
    assert.deepEqual(normalizeAnimals([pamuk, luna]), [pamuk, luna])
  })

  test('an empty array is valid (empty state)', () => {
    assert.deepEqual(normalizeAnimals([]), [])
  })

  test('items without an id are dropped', () => {
    assert.deepEqual(normalizeAnimals([pamuk, null, { name: 'x' }]), [pamuk])
  })

  test('a non-array response is an error', () => {
    assert.throws(() => normalizeAnimals({ items: [] }))
    assert.throws(() => normalizeAnimals(null))
  })
})

describe('searchAnimals', () => {
  test('matches name or breed, ignoring case', () => {
    assert.deepEqual(searchAnimals([pamuk, luna], 'PAMUK'), [pamuk])
    assert.deepEqual(searchAnimals([pamuk, luna], 'tab'), [luna])
  })

  test('empty search returns every animal', () => {
    assert.deepEqual(searchAnimals([pamuk, luna], '  '), [pamuk, luna])
  })

  test('animals without a breed are still searchable by name', () => {
    assert.deepEqual(searchAnimals([{ ...pamuk, breed: undefined }], 'pam').length, 1)
  })
})

describe('display helpers', () => {
  test('ageLabel', () => {
    assert.equal(ageLabel(0), 'Under 1 year')
    assert.equal(ageLabel(1), '1 year')
    assert.equal(ageLabel(2), '2 years')
    assert.equal(ageLabel(undefined), '')
  })

  test('animalSummary uses breed, or species when there is no breed', () => {
    assert.equal(animalSummary(pamuk), 'Golden Retriever · 2 years')
    assert.equal(animalSummary({ ...pamuk, breed: '' }), 'Dog · 2 years')
  })

  test('primaryImageUrl returns the first HTTP(S) URL', () => {
    assert.equal(primaryImageUrl(pamuk), 'https://images.example.com/animals/pamuk-1.jpg')
    assert.equal(primaryImageUrl({ imageUrls: ['ftp://x/y.jpg', ' http://img/a.png '] }), 'http://img/a.png')
  })

  test('primaryImageUrl returns null when there is no usable image (placeholder)', () => {
    assert.equal(primaryImageUrl(luna), null)
    assert.equal(primaryImageUrl({}), null)
    assert.equal(primaryImageUrl({ imageUrls: ['javascript:alert(1)', ''] }), null)
  })
})

describe('listingErrorMessage', () => {
  test('400, network error and other errors', () => {
    assert.match(listingErrorMessage({ status: 400 }), /filters are not valid/)
    assert.match(listingErrorMessage({ status: 0 }), /could not reach the server/)
    assert.match(listingErrorMessage({ status: 500 }), /could not load the animals/)
    assert.match(listingErrorMessage(new Error('x')), /could not load the animals/)
  })
})
