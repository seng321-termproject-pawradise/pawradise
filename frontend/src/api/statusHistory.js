import { apiRequest } from './client'

// US-15 (FR-21): status changes of one animal, oldest first.
export function getAnimalStatusHistory(animalId) {
  return apiRequest(`/animals/${animalId}/status-history`)
}

// Only used for the page title; the history is still shown if the animal cannot be loaded.
export async function getAnimalName(animalId) {
  try {
    const animal = await apiRequest(`/animals/${animalId}`)
    return animal?.name ?? null
  } catch {
    return null
  }
}
