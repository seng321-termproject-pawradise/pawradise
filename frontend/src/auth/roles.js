// User roles returned by the backend (backend/app/models/enums.py, UserRole).
export const ROLES = Object.freeze({
  ADOPTER: 'ADOPTER',
  SHELTER_OWNER: 'SHELTER_OWNER',
  ADMIN: 'ADMIN',
})

export const ALL_ROLES = Object.freeze(Object.values(ROLES))

// Labels shown in the top bar (Figma, screens 1–5).
export const ROLE_LABELS = Object.freeze({
  ADOPTER: 'Adopter',
  SHELTER_OWNER: 'Shelter Owner',
  ADMIN: 'Admin',
})

// Where each role lands after login and on "/".
export const ROLE_HOME = Object.freeze({
  ADOPTER: '/animals',
  SHELTER_OWNER: '/shelter/profile',
  ADMIN: '/admin/shelter-requests',
})

export function isValidRole(role) {
  return ALL_ROLES.includes(role)
}
