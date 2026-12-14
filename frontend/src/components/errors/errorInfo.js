// Error behaviour from docs/09-ui-ux.md, Section 8 (shared body {status, error, message}).
const INFO = {
  401: {
    title: 'Your session has expired',
    message: 'Please log in again to continue.',
  },
  403: {
    title: 'Access denied',
    message: 'You do not have permission to perform this action.',
  },
  404: {
    title: 'Page not found',
    message: 'The page or record you are looking for does not exist or was removed.',
  },
  409: {
    title: 'This information has changed',
    message: 'Someone updated this record in the meantime. The latest data has been loaded.',
  },
  422: {
    title: 'Requirements not met',
    message: 'The request does not meet the adoption requirements.',
  },
}

const FALLBACK = {
  title: 'Something went wrong',
  message: 'Please try again in a moment.',
}

// For 403, 409 and 422 the server message explains the exact reason
// (for example the missing document or the three-animal limit), so it is shown when present.
const SERVER_MESSAGE_CODES = [403, 409, 422]

export function errorInfo(error) {
  const status = error?.status
  const base = INFO[status] ?? FALLBACK
  const useServer = SERVER_MESSAGE_CODES.includes(status) && error?.message && error.message !== 'Request failed'
  return {
    status,
    title: base.title,
    message: useServer ? error.message : base.message,
  }
}
