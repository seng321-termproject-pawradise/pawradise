// Screen 4 – Animal Detail (US-11): rules and display helpers (no React, tested with node:test).
// Fields follow the Animal schema in api/openapi.yaml.

// Route parameter → animal id. Only positive whole numbers are valid ids; anything else is
// treated as "not found" without calling the API.
export function parseAnimalId(value) {
  const text = String(value ?? '')
  if (!/^[1-9]\d*$/.test(text)) return null
  const id = Number(text)
  return Number.isSafeInteger(id) ? id : null
}

// The response must be an Animal object; anything else is treated as a server error.
export function normalizeAnimal(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data) || data.id === undefined || data.id === null) {
    throw new Error('Unexpected response from GET /animals/{animalId}.')
  }
  return data
}

// What the screen shows for a request: loading, ready, notFound, forbidden or error.
export function detailView({ loading, error, animal }) {
  if (loading) return 'loading'
  if (error) {
    if (error.status === 404) return 'notFound'
    if (error.status === 403) return 'forbidden'
    return 'error'
  }
  return animal ? 'ready' : 'notFound'
}

export function ageLabel(ageYears) {
  if (!Number.isInteger(ageYears) || ageYears < 0) return ''
  if (ageYears === 0) return 'Under 1 year'
  return ageYears === 1 ? '1 year' : `${ageYears} years`
}

// "Golden Retriever · 2 years · Male"; species is used when breed is missing.
export function animalSubtitle(animal) {
  return [animal.breed || animal.species, ageLabel(animal.ageYears), animal.gender].filter(Boolean).join(' · ')
}

// All HTTP(S) image URLs in order; an empty list means the placeholder is shown.
export function imageUrlsOf(animal) {
  const urls = Array.isArray(animal?.imageUrls) ? animal.imageUrls : []
  return urls
    .filter((url) => typeof url === 'string' && /^https?:\/\//i.test(url.trim()))
    .map((url) => url.trim())
}

export function applyPath(animalId) {
  return `/animals/${animalId}/apply`
}

// Docs 09-ui-ux.md: Apply is available only while the status is Available, and only an
// Adopter who is not banned can submit an application (BR-07). Returns { allowed, reason }.
export function applyAvailability(animal, user) {
  if (!animal || animal.status !== 'Available') {
    return { allowed: false, reason: 'This animal is not available for adoption right now.' }
  }
  if (user?.role !== 'ADOPTER') {
    return { allowed: false, reason: 'Only adopters can apply for an animal.' }
  }
  if (user.banned === true) {
    return { allowed: false, reason: 'Your account is banned, so you cannot submit adoption applications.' }
  }
  return { allowed: true, reason: '' }
}
