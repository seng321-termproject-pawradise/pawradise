// Screen 3 – Animal Listing (US-10): filter rules and display helpers (no React, tested with node:test).
// Fields follow the Animal schema in api/openapi.yaml.

// Species is a free string in the API (Open Issue OI-05: supported species not confirmed yet).
// These options use the values from the OpenAPI examples and the Figma cards.
export const SPECIES_OPTIONS = Object.freeze(['Dog', 'Cat'])

export const EMPTY_FILTERS = Object.freeze({ search: '', species: '', minAge: '', maxAge: '' })

const AGE_PATTERN = /^\d+$/

function parseAge(value) {
  const text = String(value ?? '').trim()
  if (text === '') return { value: undefined }
  if (!AGE_PATTERN.test(text)) return { error: 'Enter a whole number of years (0 or more).' }
  return { value: Number(text) }
}

// Returns { errors, query }. query is sent to GET /animals; search is applied in the browser
// because the API has no search parameter.
export function buildAnimalQuery(filters) {
  const errors = {}
  const min = parseAge(filters.minAge)
  const max = parseAge(filters.maxAge)
  if (min.error) errors.minAge = min.error
  if (max.error) errors.maxAge = max.error
  if (!errors.minAge && !errors.maxAge && min.value !== undefined && max.value !== undefined && min.value > max.value) {
    errors.maxAge = 'Maximum age must be the same as or higher than minimum age.'
  }

  const species = String(filters.species ?? '').trim()
  return {
    errors,
    query: {
      // US-10: adopters see Available animals only. Sent explicitly (also the API default).
      status: 'Available',
      species: species || undefined,
      minAge: min.value,
      maxAge: max.value,
    },
  }
}

// The response must be an array of animals; anything else is treated as a server error.
export function normalizeAnimals(data) {
  if (!Array.isArray(data)) throw new Error('Unexpected response from GET /animals.')
  return data.filter((animal) => animal && typeof animal === 'object' && animal.id !== undefined && animal.id !== null)
}

export function searchAnimals(animals, search) {
  const text = String(search ?? '').trim().toLocaleLowerCase('en')
  if (!text) return animals
  return animals.filter((animal) =>
    [animal.name, animal.breed].some((value) => typeof value === 'string' && value.toLocaleLowerCase('en').includes(text)),
  )
}

export function ageLabel(ageYears) {
  if (!Number.isInteger(ageYears) || ageYears < 0) return ''
  if (ageYears === 0) return 'Under 1 year'
  return ageYears === 1 ? '1 year' : `${ageYears} years`
}

// "Golden Retriever · 2 years"; falls back to species when breed is missing.
export function animalSummary(animal) {
  return [animal.breed || animal.species, ageLabel(animal.ageYears)].filter(Boolean).join(' · ')
}

// First HTTP(S) image URL, or null when the card should show the placeholder.
export function primaryImageUrl(animal) {
  const urls = Array.isArray(animal?.imageUrls) ? animal.imageUrls : []
  return urls.find((url) => typeof url === 'string' && /^https?:\/\//i.test(url.trim()))?.trim() ?? null
}

export function listingErrorMessage(error) {
  switch (error?.status) {
    case 400:
      return 'Some filters are not valid. Check them and try again.'
    case 0:
      return 'We could not reach the server. Check your connection and try again.'
    default:
      return 'We could not load the animals. Please try again.'
  }
}
