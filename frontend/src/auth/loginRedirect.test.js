// Run from frontend/ after `npm ci`: node --test src/auth/loginRedirect.test.js
// Uses only Node's built-in test runner (no extra dependency).
import assert from 'node:assert/strict'
import { describe, test } from 'node:test'

import { loginRedirectTarget } from './loginRedirect.js'
import { ROLE_HOME, ROLES } from './roles.js'

const { ADOPTER, SHELTER_OWNER, ADMIN } = ROLES

describe('without a previous page', () => {
  for (const role of [ADOPTER, SHELTER_OWNER, ADMIN]) {
    test(`${role} goes to the home page of the role`, () => {
      assert.equal(loginRedirectTarget(role, undefined), ROLE_HOME[role])
      assert.equal(loginRedirectTarget(role, null), ROLE_HOME[role])
    })
  }
  test('home pages are the agreed ones', () => {
    assert.equal(loginRedirectTarget(ADOPTER), '/animals')
    assert.equal(loginRedirectTarget(SHELTER_OWNER), '/shelter/profile')
    assert.equal(loginRedirectTarget(ADMIN), '/admin/shelter-requests')
  })
})

describe('previous page open to the role', () => {
  test('Adopter returns to an application detail page (location object)', () => {
    assert.equal(loginRedirectTarget(ADOPTER, { pathname: '/my-applications/12' }), '/my-applications/12')
  })
  test('query string and hash are kept', () => {
    assert.equal(
      loginRedirectTarget(SHELTER_OWNER, { pathname: '/shelter/applications', search: '?status=Pending', hash: '#top' }),
      '/shelter/applications?status=Pending#top',
    )
  })
  test('a path string also works', () => {
    assert.equal(loginRedirectTarget(ADMIN, '/admin/users'), '/admin/users')
  })
})

describe('previous page not open to the role -> home page', () => {
  test('Admin after an Adopter page', () => {
    assert.equal(loginRedirectTarget(ADMIN, { pathname: '/my-applications' }), '/admin/shelter-requests')
  })
  test('Adopter after a Shelter Owner page', () => {
    assert.equal(loginRedirectTarget(ADOPTER, { pathname: '/shelter/animals/3/edit' }), '/animals')
  })
  test('K25: Admin is sent back to Screen 9, but not to the Shelter Owner-only Screen 10', () => {
    assert.equal(loginRedirectTarget(ADMIN, { pathname: '/shelter/animals' }), '/shelter/animals')
    assert.equal(loginRedirectTarget(ADMIN, { pathname: '/shelter/animals/new' }), '/admin/shelter-requests')
  })
  test('TEMPORARY pending PO (V2): Shelter Owner is not sent to Screens 3–4', () => {
    assert.equal(loginRedirectTarget(SHELTER_OWNER, { pathname: '/animals' }), '/shelter/profile')
    assert.equal(loginRedirectTarget(SHELTER_OWNER, { pathname: '/animals/5' }), '/shelter/profile')
  })
})

describe('unknown, public or invalid previous pages -> home page', () => {
  for (const pathname of ['/login', '/register', '/', '/error/403', '/unknown', '/animals/5/unknown', '', 'animals', 'https://evil.example/animals', '//evil.example/animals']) {
    test(`"${pathname}"`, () => {
      assert.equal(loginRedirectTarget(ADOPTER, { pathname }), '/animals')
    })
  }
  test('non-string pathname', () => {
    assert.equal(loginRedirectTarget(ADOPTER, { pathname: 42 }), '/animals')
    assert.equal(loginRedirectTarget(ADOPTER, {}), '/animals')
  })
})

describe('unknown role', () => {
  for (const role of ['GUEST', '', undefined, null]) {
    test(`${String(role)} goes back to /login`, () => {
      assert.equal(loginRedirectTarget(role, { pathname: '/animals' }), '/login')
    })
  }
})
