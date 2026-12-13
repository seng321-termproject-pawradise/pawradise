import { apiRequest } from './client'

// US-13 (FR-17): the Adopter sees only their own applications.
export function listMyApplications() {
  return apiRequest('/applications')
}

// Screen 7: one application with its status history.
export function getApplication(applicationId) {
  return apiRequest(`/applications/${applicationId}`)
}

// US-13 (FR-18): only Pending applications can be withdrawn (BR-03).
export function withdrawApplication(applicationId) {
  return apiRequest(`/applications/${applicationId}/withdraw`, { method: 'POST' })
}

// The application only stores animalId, so the animal name and photo come from getAnimal (US-11).
export async function getAnimalSafe(animalId) {
  try {
    return await apiRequest(`/animals/${animalId}`)
  } catch {
    return null
  }
}
