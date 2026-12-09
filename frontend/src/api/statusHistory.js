import { apiRequest } from './client'

// US-15 (FR-21): status changes of one animal, oldest first.
export function getAnimalStatusHistory(animalId) {
  return apiRequest(`/animals/${animalId}/status-history`)
}

// getAnimal (US-11), for the animal card. Returns null until that endpoint exists,
// so the history is still shown.
export async function getAnimalSafe(animalId) {
  try {
    return await apiRequest(`/animals/${animalId}`)
  } catch {
    return null
  }
}
