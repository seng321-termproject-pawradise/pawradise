// Screen 9 for Admin (#182): the animal API returns only shelterId, so the shelter name comes
// from the Approved shelters (GET /admin/shelters/requests?status=Approved).

// shelters: ShelterProfile[] -> Map(id -> name). Anything that is not a list gives an empty map.
export function shelterNameMap(shelters) {
  const names = new Map()
  if (!Array.isArray(shelters)) return names
  for (const shelter of shelters) {
    const name = typeof shelter?.name === 'string' ? shelter.name.trim() : ''
    if (shelter?.id != null && name) names.set(Number(shelter.id), name)
  }
  return names
}

// The shelter name, or "Shelter #<id>" when the name is not known (for example, the list failed).
export function shelterLabel(names, shelterId) {
  if (shelterId == null) return '—'
  return names?.get(Number(shelterId)) ?? `Shelter #${shelterId}`
}
