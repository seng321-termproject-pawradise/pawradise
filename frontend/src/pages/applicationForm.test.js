// Run from the frontend folder: node --test src/pages/applicationForm.test.js
import assert from 'node:assert/strict'
import { describe, test } from 'node:test'

import {
  APARTMENT_PERMISSION,
  EMPTY_APPLICATION,
  buildApplication,
  isHttpUrl,
  needsApartmentPermission,
  submitErrorResult,
  validateApplication,
} from './applicationForm.js'

const dog = { id: 42, name: 'Milo', species: 'Dog', status: 'Available' }
const cat = { id: 43, name: 'Luna', species: 'Cat', status: 'Available' }
const PERMISSION_URL = 'https://docs.example.com/ayse/apartment-permission.pdf'

const form = (changes = {}) => ({ ...EMPTY_APPLICATION, documents: [], ...changes })

describe('required fields and validation', () => {
  test('an empty form: the living arrangement is required', () => {
    assert.deepEqual(validateApplication(form(), cat), { livingArrangement: 'Choose where you live.' })
  })

  test('house, no documents, no note is a valid application', () => {
    assert.deepEqual(validateApplication(form({ livingArrangement: 'HOUSE' }), dog), {})
  })

  test('BR-06: apartment + dog without a permission link is an error', () => {
    const errors = validateApplication(form({ livingArrangement: 'APARTMENT' }), dog)
    assert.match(errors.permissionUrl, /required to adopt a dog/)
  })

  test('BR-06: apartment + dog with a permission link is valid', () => {
    assert.deepEqual(validateApplication(form({ livingArrangement: 'APARTMENT', permissionUrl: PERMISSION_URL }), dog), {})
  })

  test('apartment + cat: the permission link is optional', () => {
    assert.deepEqual(validateApplication(form({ livingArrangement: 'APARTMENT' }), cat), {})
  })

  test('species is compared like the backend (case and spaces ignored)', () => {
    assert.equal(needsApartmentPermission({ species: ' dog ' }, 'APARTMENT'), true)
    assert.equal(needsApartmentPermission({ species: 'DOG' }, 'HOUSE'), false)
    assert.equal(needsApartmentPermission({ species: 'Cat' }, 'APARTMENT'), false)
  })

  for (const url of ['docs.example.com/a.pdf', 'ftp://docs.example.com/a.pdf', 'https://', 'not a url', 'javascript:alert(1)']) {
    test(`invalid permission link "${url}" is an error`, () => {
      const errors = validateApplication(form({ livingArrangement: 'APARTMENT', permissionUrl: url }), cat)
      assert.match(errors.permissionUrl, /http:\/\/ or https:\/\//)
    })
  }

  test('a link longer than 2048 characters is an error', () => {
    const url = `https://example.com/${'a'.repeat(2048)}`
    assert.ok(validateApplication(form({ livingArrangement: 'APARTMENT', permissionUrl: url }), cat).permissionUrl)
  })

  test('other documents: an empty row is ignored, a half-filled row is an error', () => {
    const documents = [
      { type: '', url: '' },
      { type: 'ID_DOCUMENT', url: '' },
      { type: '', url: 'https://docs.example.com/x.pdf' },
      { type: 'x'.repeat(51), url: 'ftp://x' },
    ]
    const errors = validateApplication(form({ livingArrangement: 'HOUSE', documents }), cat)
    assert.deepEqual(Object.keys(errors).sort(), [
      'documents.1.url',
      'documents.2.type',
      'documents.3.type',
      'documents.3.url',
    ])
  })

  test('note: 2000 characters allowed, 2001 rejected', () => {
    assert.deepEqual(validateApplication(form({ livingArrangement: 'HOUSE', note: 'a'.repeat(2000) }), cat), {})
    assert.ok(validateApplication(form({ livingArrangement: 'HOUSE', note: 'a'.repeat(2001) }), cat).note)
  })

  test('isHttpUrl', () => {
    assert.equal(isHttpUrl('http://a.b/c'), true)
    assert.equal(isHttpUrl(' https://a.b '), true)
    assert.equal(isHttpUrl('mailto:a@b.c'), false)
  })
})

describe('request body (NewApplication) and animal id', () => {
  test('the animal id from the route is sent as animalId', () => {
    const { body } = buildApplication(42, form({ livingArrangement: 'HOUSE' }))
    assert.deepEqual(body, { animalId: 42, livesInApartment: false, documents: [] })
  })

  test('apartment + permission link: livesInApartment and an APARTMENT_PERMISSION document', () => {
    const { body, documentFields } = buildApplication(
      42,
      form({ livingArrangement: 'APARTMENT', permissionUrl: ` ${PERMISSION_URL} `, note: '  I have a garden. ' }),
    )
    assert.deepEqual(body, {
      animalId: 42,
      livesInApartment: true,
      documents: [{ type: APARTMENT_PERMISSION, url: PERMISSION_URL }],
      note: 'I have a garden.',
    })
    assert.deepEqual(documentFields, ['permissionUrl'])
  })

  test('a permission link typed before switching to House is not sent', () => {
    const { body } = buildApplication(42, form({ livingArrangement: 'HOUSE', permissionUrl: PERMISSION_URL }))
    assert.deepEqual(body.documents, [])
  })

  test('other documents are trimmed, empty rows skipped, field owners kept', () => {
    const documents = [
      { type: ' ID_DOCUMENT ', url: ' https://docs.example.com/id.pdf ' },
      { type: '', url: '' },
      { type: 'REFERENCE', url: 'https://docs.example.com/ref.pdf' },
    ]
    const { body, documentFields } = buildApplication(
      43,
      form({ livingArrangement: 'APARTMENT', permissionUrl: PERMISSION_URL, documents }),
    )
    assert.deepEqual(body.documents, [
      { type: APARTMENT_PERMISSION, url: PERMISSION_URL },
      { type: 'ID_DOCUMENT', url: 'https://docs.example.com/id.pdf' },
      { type: 'REFERENCE', url: 'https://docs.example.com/ref.pdf' },
    ])
    assert.deepEqual(documentFields, ['permissionUrl', 'documents.0', 'documents.2'])
  })

  test('an empty note is left out of the body', () => {
    assert.equal('note' in buildApplication(1, form({ livingArrangement: 'HOUSE', note: '   ' })).body, false)
  })
})

describe('submit errors (POST /applications)', () => {
  const fields = ['permissionUrl', 'documents.0', 'documents.2']

  test('400 for a document link is shown under the right field', () => {
    assert.deepEqual(submitErrorResult({ status: 400, message: 'documents.0.url: Value error, bad link' }, fields), {
      fields: { permissionUrl: 'Please check this link.' },
    })
    assert.deepEqual(submitErrorResult({ status: 400, message: 'documents.2.type: too long' }, fields), {
      fields: { 'documents.2.type': 'Please check this field.' },
    })
  })

  test('400 for livesInApartment or note marks that field', () => {
    assert.deepEqual(submitErrorResult({ status: 400, message: 'livesInApartment: Field required' }), {
      fields: { livingArrangement: 'Please check this field.' },
    })
    assert.deepEqual(submitErrorResult({ status: 400, message: 'note: String should have at most 2000 characters' }), {
      fields: { note: 'Please check this field.' },
    })
  })

  test('400 for another field is a message above the form', () => {
    assert.deepEqual(submitErrorResult({ status: 400, message: 'animalId: Field required' }), {
      message: 'Please check your application and try again.',
    })
  })

  for (const [status, message] of [
    [403, 'Your account is banned.'],
    [404, 'The animal was not found.'],
    [409, 'You already have a pending application for this animal.'],
    [409, 'This animal is not available for adoption.'],
    [422, 'A mandatory document is missing for this application.'],
  ]) {
    test(`${status} "${message}" is shown with the server message (ErrorBanner)`, () => {
      const error = { status, message }
      assert.deepEqual(submitErrorResult(error), { banner: error })
    })
  }

  test('network error and unknown errors', () => {
    assert.match(submitErrorResult({ status: 0 }).message, /could not reach the server/)
    assert.match(submitErrorResult({ status: 500 }).message, /Something went wrong/)
    assert.match(submitErrorResult(new Error('x')).message, /Something went wrong/)
  })
})
