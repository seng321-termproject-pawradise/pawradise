// Screen 5 – Adoption Application Form (US-12): form rules, request body and error mapping
// (no React, tested with node:test). Request body: NewApplication in api/openapi.yaml.
// Documents are links, not uploaded files (A-06, docs/09-ui-ux.md).

export const APARTMENT_PERMISSION = 'APARTMENT_PERMISSION'
// Backend limits (NewApplication / ApplicationDocument schemas).
export const NOTE_MAX = 2000
export const DOCUMENT_TYPE_MAX = 50
export const URL_MAX = 2048

export const LIVING_ARRANGEMENTS = Object.freeze([
  Object.freeze({ value: 'HOUSE', label: 'House' }),
  Object.freeze({ value: 'APARTMENT', label: 'Apartment' }),
])

export const EMPTY_DOCUMENT = Object.freeze({ type: '', url: '' })
export const EMPTY_APPLICATION = Object.freeze({ livingArrangement: '', permissionUrl: '', documents: [], note: '' })

// The same rule as the backend (_check_documents): HTTP(S) with a host.
export function isHttpUrl(value) {
  try {
    const url = new URL(String(value).trim())
    return (url.protocol === 'http:' || url.protocol === 'https:') && Boolean(url.host)
  } catch {
    return false
  }
}

// BR-06: an Adopter who lives in an apartment needs an apartment permission document for a dog.
export function needsApartmentPermission(animal, livingArrangement) {
  return livingArrangement === 'APARTMENT' && String(animal?.species ?? '').trim().toLowerCase() === 'dog'
}

function isEmptyRow(row) {
  return !row.type.trim() && !row.url.trim()
}

function urlError(value) {
  if (value.trim().length > URL_MAX) return `Use a link of at most ${URL_MAX} characters.`
  if (!isHttpUrl(value)) return 'Enter a link that starts with http:// or https://.'
  return null
}

// Returns { fieldName: message }. Field names: livingArrangement, permissionUrl,
// documents.<i>.type, documents.<i>.url, note.
export function validateApplication(form, animal) {
  const errors = {}
  if (!LIVING_ARRANGEMENTS.some((item) => item.value === form.livingArrangement)) {
    errors.livingArrangement = 'Choose where you live.'
  }

  const permission = form.permissionUrl.trim()
  if (form.livingArrangement === 'APARTMENT' && permission) {
    const error = urlError(permission)
    if (error) errors.permissionUrl = error
  } else if (needsApartmentPermission(animal, form.livingArrangement)) {
    errors.permissionUrl = 'Add the link to your apartment permission document. It is required to adopt a dog.'
  }

  form.documents.forEach((row, index) => {
    if (isEmptyRow(row)) return
    const type = row.type.trim()
    if (!type) errors[`documents.${index}.type`] = 'Enter the document type.'
    else if (type.length > DOCUMENT_TYPE_MAX) errors[`documents.${index}.type`] = `Use at most ${DOCUMENT_TYPE_MAX} characters.`
    if (!row.url.trim()) errors[`documents.${index}.url`] = 'Enter the document link.'
    else {
      const error = urlError(row.url)
      if (error) errors[`documents.${index}.url`] = error
    }
  })

  if (form.note.trim().length > NOTE_MAX) errors.note = `Use at most ${NOTE_MAX} characters.`
  return errors
}

// Builds the NewApplication body. documentFields[i] is the form field of documents[i], so a
// backend error such as "documents.0.url: ..." can be shown under the right field.
export function buildApplication(animalId, form) {
  const documents = []
  const documentFields = []
  const permission = form.permissionUrl.trim()
  if (form.livingArrangement === 'APARTMENT' && permission) {
    documents.push({ type: APARTMENT_PERMISSION, url: permission })
    documentFields.push('permissionUrl')
  }
  form.documents.forEach((row, index) => {
    if (isEmptyRow(row)) return
    documents.push({ type: row.type.trim(), url: row.url.trim() })
    documentFields.push(`documents.${index}`)
  })

  const note = form.note.trim()
  const body = { animalId, livesInApartment: form.livingArrangement === 'APARTMENT', documents }
  if (note) body.note = note
  return { body, documentFields }
}

const SERVER_FIELDS = { livesInApartment: 'livingArrangement', note: 'note' }

// Maps a submit error to { fields } (shown under fields), { banner } (shared ErrorBanner: the
// server explains 403, 404, 409 and 422) or { message } (text above the form).
export function submitErrorResult(error, documentFields = []) {
  const status = error?.status
  if (status === 400) {
    const path = typeof error.message === 'string' ? error.message.split(':')[0].trim() : ''
    if (SERVER_FIELDS[path]) return { fields: { [SERVER_FIELDS[path]]: 'Please check this field.' } }
    const match = /^documents\.(\d+)\.(type|url)$/.exec(path)
    const owner = match ? documentFields[Number(match[1])] : undefined
    if (owner === 'permissionUrl') return { fields: { permissionUrl: 'Please check this link.' } }
    if (owner) return { fields: { [`${owner}.${match[2]}`]: 'Please check this field.' } }
    return { message: 'Please check your application and try again.' }
  }
  if ([403, 404, 409, 422].includes(status)) return { banner: error }
  if (status === 0) return { message: 'We could not reach the server. Check your connection and try again.' }
  return { message: 'Something went wrong. Please try again.' }
}
