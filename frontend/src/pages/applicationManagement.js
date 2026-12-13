// Screen 12 – Application Management (US-14, FR-10): filter and display helpers
// (no React, tested with node:test). Fields follow the Application schema in api/openapi.yaml.

export const APPLICATION_STATUSES = Object.freeze(['Pending', 'Approved', 'Rejected', 'Withdrawn'])

export const EMPTY_FILTERS = Object.freeze({ status: '', animalId: '' })

// Query for GET /applications. Empty filters are left out; an unknown status or a
// non-numeric animal id is ignored instead of being sent.
export function buildApplicationQuery(filters = EMPTY_FILTERS) {
  const query = {}
  if (APPLICATION_STATUSES.includes(filters.status)) query.status = filters.status
  const id = Number(filters.animalId)
  if (filters.animalId !== '' && Number.isSafeInteger(id) && id > 0) query.animalId = id
  return query
}

export function hasFilters(filters = EMPTY_FILTERS) {
  return Object.keys(buildApplicationQuery(filters)).length > 0
}

// Newest first; the id breaks ties so the order is stable.
export function sortNewestFirst(applications) {
  return [...applications].sort((a, b) => {
    const diff = new Date(b.createdAt) - new Date(a.createdAt)
    return diff !== 0 && !Number.isNaN(diff) ? diff : (b.id ?? 0) - (a.id ?? 0)
  })
}

// Animal filter options: one entry per animal that has applications, sorted by name.
// names maps animalId -> name (missing names fall back to "Animal #id").
export function animalOptions(applications, names = {}) {
  const ids = [...new Set(applications.map((a) => a.animalId).filter((id) => id !== undefined && id !== null))]
  return ids
    .map((id) => ({ value: String(id), label: names[id] ?? `Animal #${id}` }))
    .sort((a, b) => a.label.localeCompare(b.label, 'en'))
}

export function reviewPath(applicationId) {
  return `/shelter/applications/${applicationId}`
}

// 403 means the Shelter Owner's shelter is not Approved yet (K2) or the role is wrong.
export function listErrorMessage(error) {
  switch (error?.status) {
    case 403:
      return 'Your shelter must be approved before you can manage applications.'
    case 0:
      return 'We could not reach the server. Check your connection and try again.'
    default:
      return 'We could not load the applications. Please try again.'
  }
}
