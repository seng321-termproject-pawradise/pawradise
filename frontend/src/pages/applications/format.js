export function formatDate(value) {
  if (!value) return '–'
  return new Date(value).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

export function errorMessage(error) {
  if (error?.status === 401) return 'Your session has expired. Please log in again.'
  if (error?.status === 403) return 'You do not have permission to view this application.'
  if (error?.status === 404) return 'The requested application was not found.'
  return error?.message ?? 'Something went wrong. Please try again.'
}
