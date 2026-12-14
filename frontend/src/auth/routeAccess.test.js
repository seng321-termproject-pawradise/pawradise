// Run from frontend/ after `npm ci`: node --test src/auth/routeAccess.test.js
// Uses only Node's built-in test runner (no extra dependency).
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { describe, test } from 'node:test'

import { ALL_ROLES, ROLES } from './roles.js'
import { canAccess, findRouteAccess, PUBLIC_PATHS, ROUTE_ACCESS } from './routeAccess.js'

const { ADOPTER, SHELTER_OWNER, ADMIN } = ROLES

const appSource = readFileSync(new URL('../App.jsx', import.meta.url), 'utf8')
const appPaths = [...appSource.matchAll(/\bpath="([^"]+)"/g)].map((match) => match[1])
const protectedAppPaths = appPaths.filter((path) => !PUBLIC_PATHS.includes(path))
const tablePaths = ROUTE_ACCESS.map((entry) => entry.path)

// Expected access, written separately from the table. Source: docs/09-ui-ux.md, Section 5.
// /animals and /animals/:animalId follow the temporary rule V2 (see T4). Screens 9 and 14: K25.
const EXPECTED_ACCESS = {
  '/animals': [ADOPTER],
  '/animals/:animalId': [ADOPTER],
  '/animals/:animalId/apply': [ADOPTER],
  '/my-applications': [ADOPTER],
  '/my-applications/:applicationId': [ADOPTER],
  '/shelter/profile': [SHELTER_OWNER],
  '/shelter/animals': [SHELTER_OWNER, ADMIN],
  '/shelter/animals/new': [SHELTER_OWNER],
  '/shelter/animals/:animalId/edit': [SHELTER_OWNER],
  '/shelter/applications': [SHELTER_OWNER],
  '/shelter/applications/:applicationId': [SHELTER_OWNER],
  '/shelter/animals/:animalId/history': [SHELTER_OWNER, ADMIN],
  '/shelter/animals/:animalId/handover': [SHELTER_OWNER],
  '/admin/users': [ADMIN],
  '/admin/shelter-requests': [ADMIN],
  '/admin/shelter-requests/:shelterId': [ADMIN],
}

// '/animals/:animalId/apply' -> '/animals/7/apply'
const samplePath = (pattern) => pattern.replace(/:[A-Za-z]+/g, '7')

describe('T1 – App.jsx and the access table are in sync', () => {
  test('App.jsx declares routes', () => {
    assert.ok(appPaths.length > 0, 'No path="..." found in App.jsx')
  })

  test('every protected route in App.jsx has an access entry', () => {
    const missing = protectedAppPaths.filter((path) => !tablePaths.includes(path))
    assert.deepEqual(missing, [], `Add these routes to src/auth/routeAccess.js: ${missing.join(', ')}`)
  })

  test('every access entry exists in App.jsx', () => {
    const unknown = tablePaths.filter((path) => !appPaths.includes(path))
    assert.deepEqual(unknown, [], `These entries have no route in App.jsx: ${unknown.join(', ')}`)
  })

  test('every public path exists in App.jsx', () => {
    const unknown = PUBLIC_PATHS.filter((path) => !appPaths.includes(path))
    assert.deepEqual(unknown, [], `Public paths missing from App.jsx: ${unknown.join(', ')}`)
  })

  test('App.jsx declares each path only once', () => {
    const duplicates = appPaths.filter((path, index) => appPaths.indexOf(path) !== index)
    assert.deepEqual(duplicates, [])
  })
})

describe('T2 – every route has valid roles', () => {
  test('no path is listed twice', () => {
    const duplicates = tablePaths.filter((path, index) => tablePaths.indexOf(path) !== index)
    assert.deepEqual(duplicates, [])
  })

  for (const entry of ROUTE_ACCESS) {
    test(`${entry.path} has at least one known role and no duplicates`, () => {
      assert.ok(Array.isArray(entry.roles) && entry.roles.length > 0, 'roles must not be empty')
      for (const role of entry.roles) assert.ok(ALL_ROLES.includes(role), `unknown role: ${role}`)
      assert.equal(new Set(entry.roles).size, entry.roles.length, 'duplicate role')
    })
  }

  test('no public path is in the access table', () => {
    const overlap = tablePaths.filter((path) => PUBLIC_PATHS.includes(path))
    assert.deepEqual(overlap, [])
  })
})

describe('T3 – allowed and denied access per role', () => {
  test('the expected matrix covers exactly the access table', () => {
    assert.deepEqual(Object.keys(EXPECTED_ACCESS).sort(), [...tablePaths].sort())
  })

  for (const [pattern, allowedRoles] of Object.entries(EXPECTED_ACCESS)) {
    for (const role of ALL_ROLES) {
      const allowed = allowedRoles.includes(role)
      test(`${role} ${allowed ? 'can' : 'cannot'} open ${pattern}`, () => {
        assert.equal(canAccess(samplePath(pattern), role), allowed)
      })
    }
  }

  test('parameterised URLs resolve to the right entry', () => {
    assert.equal(findRouteAccess('/animals/5')?.path, '/animals/:animalId')
    assert.equal(findRouteAccess('/animals/5/apply')?.path, '/animals/:animalId/apply')
    assert.equal(findRouteAccess('/shelter/animals/new')?.path, '/shelter/animals/new')
    assert.equal(findRouteAccess('/shelter/animals/12/edit')?.path, '/shelter/animals/:animalId/edit')
    assert.equal(findRouteAccess('/shelter/animals/12/history')?.path, '/shelter/animals/:animalId/history')
    assert.equal(findRouteAccess('/admin/shelter-requests/3')?.path, '/admin/shelter-requests/:shelterId')
  })

  test('unknown routes are denied for every role', () => {
    for (const path of ['/unknown', '/admin', '/shelter', '/animals/5/unknown', '/my-applications/1/2']) {
      assert.equal(findRouteAccess(path), null, path)
      for (const role of ALL_ROLES) assert.equal(canAccess(path, role), false, `${role} ${path}`)
    }
  })

  test('unknown or missing roles are denied', () => {
    for (const role of ['GUEST', 'admin', '', undefined, null]) {
      assert.equal(canAccess('/animals', role), false, String(role))
      assert.equal(canAccess('/admin/users', role), false, String(role))
    }
  })
})

describe('T4 – TEMPORARY – pending PO decision (most restrictive until confirmed)', () => {
  test('K25 (V1 decided): ADMIN opens Screens 9 and 14, but not Screens 10, 11 and 15', () => {
    assert.equal(canAccess('/shelter/animals', ADMIN), true)
    assert.equal(canAccess('/shelter/animals/7/history', ADMIN), true)
    assert.equal(canAccess('/shelter/animals/new', ADMIN), false)
    assert.equal(canAccess('/shelter/animals/7/edit', ADMIN), false)
    assert.equal(canAccess('/shelter/animals/7/handover', ADMIN), false)
    assert.equal(canAccess('/shelter/animals', ADOPTER), false)
  })

  test('V2: SHELTER_OWNER cannot open Screen 3 (/animals)', () => {
    assert.equal(canAccess('/animals', SHELTER_OWNER), false)
    assert.equal(canAccess('/animals', ADOPTER), true)
  })

  test('V2: SHELTER_OWNER cannot open Screen 4 (/animals/:animalId)', () => {
    assert.equal(canAccess('/animals/7', SHELTER_OWNER), false)
    assert.equal(canAccess('/animals/7', ADOPTER), true)
  })

  test('only the two V2 entries are still marked as pending PO decisions', () => {
    const pending = ROUTE_ACCESS.filter((entry) => entry.pendingPoDecision).map((entry) => [entry.path, entry.pendingPoDecision])
    assert.deepEqual(pending, [
      ['/animals', 'V2'],
      ['/animals/:animalId', 'V2'],
    ])
  })
})
