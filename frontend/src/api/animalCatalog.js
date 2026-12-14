import { apiRequest } from './client'

// US-10 listAnimals (GET /animals) for the adopter catalog (Screen 3).
// Query parameters from api/openapi.yaml: species, minAge, maxAge (years, inclusive), status.
// Empty values are left out by apiRequest. The response is an array of Animal.
// (A separate file from api/animals.js, which the shelter-side branches add for Screen 9.)
export function listAnimals({ species, minAge, maxAge, status } = {}) {
  return apiRequest('/animals', { query: { species, minAge, maxAge, status } })
}
