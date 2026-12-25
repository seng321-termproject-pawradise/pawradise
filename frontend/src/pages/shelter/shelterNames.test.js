import assert from 'node:assert/strict'
import { describe, test } from 'node:test'

import { shelterLabel, shelterNameMap } from './shelterNames.js'

describe('shelterNameMap', () => {
  test('maps shelter id to name', () => {
    const names = shelterNameMap([
      { id: 1, name: 'Pati Dostlari' },
      { id: 2, name: '  Mutlu Kuyruklar  ' },
    ])
    assert.equal(names.get(1), 'Pati Dostlari')
    assert.equal(names.get(2), 'Mutlu Kuyruklar')
  })

  test('skips entries without an id or a name', () => {
    const names = shelterNameMap([{ id: 3 }, { name: 'No id' }, null, { id: 4, name: '   ' }])
    assert.equal(names.size, 0)
  })

  test('a value that is not a list gives an empty map', () => {
    assert.equal(shelterNameMap(undefined).size, 0)
    assert.equal(shelterNameMap({}).size, 0)
  })
})

describe('shelterLabel', () => {
  const names = shelterNameMap([{ id: 7, name: 'Pati Dostlari' }])

  test('known shelter shows its name', () => {
    assert.equal(shelterLabel(names, 7), 'Pati Dostlari')
  })

  test('works when the id comes as a string', () => {
    assert.equal(shelterLabel(names, '7'), 'Pati Dostlari')
  })

  test('unknown shelter falls back to its id', () => {
    assert.equal(shelterLabel(names, 9), 'Shelter #9')
  })

  test('no name list (request failed) falls back to the id', () => {
    assert.equal(shelterLabel(new Map(), 7), 'Shelter #7')
    assert.equal(shelterLabel(undefined, 7), 'Shelter #7')
  })

  test('missing shelterId shows a dash', () => {
    assert.equal(shelterLabel(names, undefined), '—')
  })
})
