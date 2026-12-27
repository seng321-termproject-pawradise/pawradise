import { apiRequest } from './client.js'

// US-09 (FR-12): Reserved -> Adopted. Returns the updated animal.
export function recordHandover(animalId) {
  return apiRequest(`/animals/${animalId}/handover`, { method: 'POST' })
}

// OI-01 (K35): the Shelter Owner cancels the reservation of a Reserved animal.
// Reserved -> Available, the approved application -> Rejected. Returns the updated animal.
export function cancelReservation(animalId) {
  return apiRequest(`/animals/${animalId}/cancel-reservation`, { method: 'POST' })
}

// The Approved application of the animal (listApplications, FR-10). BR-02 allows only one.
export async function getApprovedApplication(animalId) {
  const applications = await apiRequest(`/applications?animalId=${animalId}&status=Approved`)
  return applications[0] ?? null
}

// getAnimal (US-11). Returns null until that endpoint exists, so the screen still works.
export async function getAnimalSafe(animalId) {
  try {
    return await apiRequest(`/animals/${animalId}`)
  } catch {
    return null
  }
}
