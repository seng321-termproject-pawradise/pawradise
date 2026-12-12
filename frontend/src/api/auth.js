import { apiRequest } from './client'

// US-01 (api/openapi.yaml: loginUser, registerUser, logoutUser).

// 200: {accessToken, tokenType, expiresIn (seconds), user}. 401: wrong credentials. 403: banned.
export function loginUser(email, password) {
  return apiRequest('/auth/login', { method: 'POST', body: { email, password } })
}

// 201: the created user only (no token). 400: invalid input. 409: email already registered.
export function registerUser({ fullName, email, password, role }) {
  return apiRequest('/auth/register', { method: 'POST', body: { fullName, email, password, role } })
}

// 204. Sent with the token of the session that has just ended locally.
export function logoutUser(token) {
  return apiRequest('/auth/logout', { method: 'POST', token })
}
