import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  EMPTY_FILTERS,
  animalOptions,
  buildApplicationQuery,
  hasFilters,
  listErrorMessage,
  reviewPath,
  sortNewestFirst,
} from './applicationManagement.js'

test('empty filters send no query parameters', () => {
  assert.deepEqual(buildApplicationQuery(EMPTY_FILTERS), {})
  assert.equal(hasFilters(EMPTY_FILTERS), false)
})

test('status and animal filters are sent together', () => {
  assert.deepEqual(buildApplicationQuery({ status: 'Pending', animalId: '42' }), { status: 'Pending', animalId: 42 })
  assert.equal(hasFilters({ status: '', animalId: '7' }), true)
})

test('unknown status and invalid animal ids are not sent', () => {
  assert.deepEqual(buildApplicationQuery({ status: 'Reserved', animalId: 'abc' }), {})
  assert.deepEqual(buildApplicationQuery({ status: '', animalId: '0' }), {})
  assert.deepEqual(buildApplicationQuery({ status: '', animalId: '-3' }), {})
})

test('applications are sorted newest first, id breaks ties', () => {
  const sorted = sortNewestFirst([
    { id: 1, createdAt: '2026-11-10T10:00:00Z' },
    { id: 3, createdAt: '2026-11-21T10:00:00Z' },
    { id: 2, createdAt: '2026-11-21T10:00:00Z' },
  ])
  assert.deepEqual(sorted.map((a) => a.id), [3, 2, 1])
})

test('sorting does not change the original list', () => {
  const list = [{ id: 1, createdAt: '2026-11-10T10:00:00Z' }, { id: 2, createdAt: '2026-11-21T10:00:00Z' }]
  sortNewestFirst(list)
  assert.deepEqual(list.map((a) => a.id), [1, 2])
})

test('animal options are unique, named and sorted by name', () => {
  const options = animalOptions(
    [{ animalId: 5 }, { animalId: 3 }, { animalId: 5 }, { animalId: 9 }],
    { 5: 'Milo', 3: 'Bella' },
  )
  assert.deepEqual(options, [
    { value: '9', label: 'Animal #9' },
    { value: '3', label: 'Bella' },
    { value: '5', label: 'Milo' },
  ])
})

test('review link opens Screen 13', () => {
  assert.equal(reviewPath(1048), '/shelter/applications/1048')
})

test('403 explains that the shelter must be approved (K2)', () => {
  assert.match(listErrorMessage({ status: 403 }), /approved/)
  assert.match(listErrorMessage({ status: 0 }), /reach the server/)
  assert.match(listErrorMessage({ status: 500 }), /could not load/)
})
