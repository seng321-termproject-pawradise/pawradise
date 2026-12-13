import { matchPath } from 'react-router-dom'

import { ROLES } from './roles.js'

const { ADOPTER, SHELTER_OWNER, ADMIN } = ROLES

// Routes that are reachable without a session. Every other route in App.jsx must have
// an entry in ROUTE_ACCESS; routeAccess.test.js fails when one is missing.
export const PUBLIC_PATHS = Object.freeze(['/', '/login', '/register', '/error/:code', '*'])

// Explicit roles for every protected route. Source: docs/09-ui-ux.md, Section 5 (screens 3–18).
// Each path must match the path written in App.jsx exactly.
export const ROUTE_ACCESS = Object.freeze([
  // Adopter
  // TEMPORARY – pending PO decision (V2): Shelter Owner access to Screens 3–4 is denied
  // (most restrictive) until the Product Owner confirms. Not a final product requirement.
  { path: '/animals', roles: [ADOPTER], pendingPoDecision: 'V2' }, // Screen 3
  { path: '/animals/:animalId', roles: [ADOPTER], pendingPoDecision: 'V2' }, // Screen 4
  { path: '/animals/:animalId/apply', roles: [ADOPTER] }, // Screen 5
  { path: '/my-applications', roles: [ADOPTER] }, // Screen 6
  { path: '/my-applications/:applicationId', roles: [ADOPTER] }, // Screen 7

  // Shelter Owner
  { path: '/shelter/profile', roles: [SHELTER_OWNER] }, // Screen 8
  // TEMPORARY – pending PO decision (V1): docs/09-ui-ux.md describes Screen 9 as shared with
  // Admin, but Admin access is denied (most restrictive) until the Product Owner confirms.
  // Not a final product requirement.
  { path: '/shelter/animals', roles: [SHELTER_OWNER], pendingPoDecision: 'V1' }, // Screen 9
  { path: '/shelter/animals/new', roles: [SHELTER_OWNER] }, // Screen 10
  { path: '/shelter/animals/:animalId/edit', roles: [SHELTER_OWNER] }, // Screen 11
  { path: '/shelter/applications', roles: [SHELTER_OWNER] }, // Screen 12
  { path: '/shelter/applications/:applicationId', roles: [SHELTER_OWNER] }, // Screen 13
  { path: '/shelter/animals/:animalId/history', roles: [SHELTER_OWNER] }, // Screen 14
  { path: '/shelter/animals/:animalId/handover', roles: [SHELTER_OWNER] }, // Screen 15

  // Admin
  { path: '/admin/users', roles: [ADMIN] }, // Screen 16
  { path: '/admin/shelter-requests', roles: [ADMIN] }, // Screen 17
  { path: '/admin/shelter-requests/:shelterId', roles: [ADMIN] }, // Screen 18
])

// The access entry whose path matches the whole pathname, or null.
export function findRouteAccess(pathname) {
  return ROUTE_ACCESS.find((entry) => matchPath({ path: entry.path, end: true }, pathname)) ?? null
}

// Unknown routes and unknown roles are denied. This only controls what the UI shows;
// the backend still authorizes every request.
export function canAccess(pathname, role) {
  const entry = findRouteAccess(pathname)
  return Boolean(entry && entry.roles.includes(role))
}
