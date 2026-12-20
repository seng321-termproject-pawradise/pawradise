// Run from the frontend folder: node --test src/pages/registerForm.test.js
import assert from 'node:assert/strict'
import { describe, test } from 'node:test'

import {
  ACCOUNT_TYPES,
  normalizeRegisterForm,
  registerErrorMessage,
  utf8Length,
  validateRegisterForm,
} from './registerForm.js'

const valid = {
  role: 'ADOPTER',
  fullName: 'Ada Lovelace',
  email: 'ada@example.com',
  password: 'secret123',
  confirmPassword: 'secret123',
}

describe('account types', () => {
  test('only Adopter and Shelter Owner can register (no Admin)', () => {
    assert.deepEqual(
      ACCOUNT_TYPES.map((type) => type.role),
      ['ADOPTER', 'SHELTER_OWNER'],
    )
  })
})

describe('normalizeRegisterForm', () => {
  test('trims name and email but never the password', () => {
    const values = normalizeRegisterForm({ ...valid, fullName: '  Ada  ', email: ' ada@example.com ', password: ' pass word ' })
    assert.equal(values.fullName, 'Ada')
    assert.equal(values.email, 'ada@example.com')
    assert.equal(values.password, ' pass word ')
  })
})

describe('validateRegisterForm', () => {
  test('valid Adopter and Shelter Owner details have no errors', () => {
    assert.deepEqual(validateRegisterForm(valid), {})
    assert.deepEqual(validateRegisterForm({ ...valid, role: 'SHELTER_OWNER' }), {})
  })

  test('empty form: every field has an error', () => {
    const errors = validateRegisterForm({ role: '', fullName: '', email: '', password: '', confirmPassword: '' })
    assert.deepEqual(Object.keys(errors).sort(), ['confirmPassword', 'email', 'fullName', 'password', 'role'])
  })

  test('ADMIN or an unknown role is rejected', () => {
    assert.ok(validateRegisterForm({ ...valid, role: 'ADMIN' }).role)
    assert.ok(validateRegisterForm({ ...valid, role: 'x' }).role)
  })

  test('full name: 120 characters allowed, 121 rejected (backend limit)', () => {
    assert.equal(validateRegisterForm({ ...valid, fullName: 'a'.repeat(120) }).fullName, undefined)
    assert.ok(validateRegisterForm({ ...valid, fullName: 'a'.repeat(121) }).fullName)
  })

  for (const email of ['ada', 'ada@', 'ada@example', '@example.com', 'ada @example.com', 'ada@example..com', 'ada@example.com.']) {
    test(`invalid email "${email}" is rejected`, () => {
      assert.ok(validateRegisterForm({ ...valid, email }).email)
    })
  }

  for (const email of ['ada@example.com', 'ada.lovelace+test@mail.example.co.uk', 'a@b.io']) {
    test(`valid email "${email}" is accepted`, () => {
      assert.equal(validateRegisterForm({ ...valid, email }).email, undefined)
    })
  }

  test('email check stays fast on a long input without a valid domain (no backtracking)', () => {
    const started = performance.now()
    validateRegisterForm({ ...valid, email: 'a@' + 'b'.repeat(50000) + '!' })
    assert.ok(performance.now() - started < 100)
  })

  test('password: 8 characters allowed, 7 rejected', () => {
    assert.equal(validateRegisterForm({ ...valid, password: '12345678', confirmPassword: '12345678' }).password, undefined)
    assert.ok(validateRegisterForm({ ...valid, password: '1234567', confirmPassword: '1234567' }).password)
  })

  test('password: 72 bytes allowed, 73 bytes rejected', () => {
    const p72 = 'a'.repeat(72)
    const p73 = 'a'.repeat(73)
    assert.equal(validateRegisterForm({ ...valid, password: p72, confirmPassword: p72 }).password, undefined)
    assert.ok(validateRegisterForm({ ...valid, password: p73, confirmPassword: p73 }).password)
  })

  test('password: 40 Turkish letters (80 bytes) are rejected even though under 72 characters', () => {
    const turkish = 'ş'.repeat(40)
    assert.equal(utf8Length(turkish), 80)
    assert.ok(validateRegisterForm({ ...valid, password: turkish, confirmPassword: turkish }).password)
  })

  test('confirm password must match', () => {
    assert.ok(validateRegisterForm({ ...valid, confirmPassword: 'secret124' }).confirmPassword)
    assert.ok(validateRegisterForm({ ...valid, confirmPassword: '' }).confirmPassword)
  })
})

describe('registerErrorMessage', () => {
  test('409: the server message is shown under the email field', () => {
    assert.deepEqual(registerErrorMessage({ status: 409, message: 'This email address is already registered.' }), {
      field: 'email',
      message: 'This email address is already registered.',
    })
  })

  test('409 without a body still marks the email field', () => {
    assert.equal(registerErrorMessage({ status: 409, message: 'Request failed' }).field, 'email')
  })

  for (const field of ['fullName', 'email', 'password', 'role']) {
    test(`400 "${field}: …" marks the ${field} field`, () => {
      assert.equal(registerErrorMessage({ status: 400, message: `${field}: value is not valid` }).field, field)
    })
  }

  test('400 for another field or without a field is a form message', () => {
    assert.equal(registerErrorMessage({ status: 400, message: 'other: bad' }).form, true)
    assert.equal(registerErrorMessage({ status: 400, message: 'The request body is invalid.' }).form, true)
  })

  test('network error and unknown errors are form messages', () => {
    assert.match(registerErrorMessage({ status: 0, message: 'Failed to fetch' }).message, /could not reach the server/)
    assert.match(registerErrorMessage({ status: 500 }).message, /Something went wrong/)
    assert.match(registerErrorMessage(new Error('x')).message, /Something went wrong/)
  })
})
