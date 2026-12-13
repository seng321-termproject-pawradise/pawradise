import { apiRequest } from './client'

// US-11 getAnimal (GET /animals/{animalId}): one Animal in any status (K22).
// 404 when the animal does not exist.
export function getAnimal(animalId) {
  return apiRequest(`/animals/${encodeURIComponent(animalId)}`)
}
