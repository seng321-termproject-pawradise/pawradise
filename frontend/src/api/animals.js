import { apiRequest } from './client'

// US-10 listAnimals with the K22 role rules: a Shelter Owner gets only the animals of
// their own shelter, and no status param means all statuses.
export function listShelterAnimals(status) {
  const query = status ? `?status=${encodeURIComponent(status)}` : ''
  return apiRequest(`/animals${query}`)
}

// US-08: only Available animals can be archived (409 otherwise).
export function archiveAnimal(animalId) {
  return apiRequest(`/animals/${animalId}/archive`, { method: 'POST' })
}
