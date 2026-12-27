import { expireIfDue, getCurrentToken, handleUnauthorized } from '../auth/session.js'

const TOKEN_KEY = 'pawradise_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

// Appends query parameters; undefined, null and '' are skipped (0 and false are kept).
function withQuery(path, query) {
  if (!query) return path
  const params = new URLSearchParams()
  Object.entries(query).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') params.append(key, String(value))
  })
  const queryString = params.toString()
  if (!queryString) return path
  return `${path}${path.includes('?') ? '&' : '?'}${queryString}`
}

// Optional: query (object of query parameters, used by GET /animals).
export async function apiRequest(path, { method = 'GET', body, query, token } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  let tokenUsed = token

  if (token === undefined) {
    if (expireIfDue()) {
      throw {
        status: 401,
        error: 'UNAUTHORIZED',
        message: 'The access token is invalid or expired.',
        data: null,
      }
    }
    tokenUsed = getCurrentToken()
  }

  if (tokenUsed) headers.Authorization = `Bearer ${tokenUsed}`

  let response
  try {
    response = await fetch(`/api${withQuery(path, query)}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch (networkError) {
    throw {
      status: 0,
      error: 'NETWORK_ERROR',
      message: networkError?.message ?? 'Network error',
      data: null,
    }
  }

  if (response.status === 401) handleUnauthorized(tokenUsed)

  const data = response.status === 204 ? null : await response.json().catch(() => null)

  if (!response.ok) {
    throw {
      status: response.status,
      message: data?.message ?? 'Request failed',
      error: data?.error,
      data,
    }
  }

  return data
}
