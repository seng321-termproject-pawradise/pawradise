import { apiRequest } from './client'

// US-06 (FR-07): the profile of the logged-in Shelter Owner. Returns 404 when no profile exists yet.
export function getMyShelterProfile() {
  return apiRequest('/shelters/me')
}

// US-02 (FR-03): a new profile always starts as Pending (K2). A second request returns 409 (K3).
export function createShelterProfile(profile) {
  return apiRequest('/shelters', { method: 'POST', body: profile })
}

// US-06 (FR-07): only the changed fields are sent; the status cannot be changed here.
export function updateMyShelterProfile(changes) {
  return apiRequest('/shelters/me', { method: 'PATCH', body: changes })
}
