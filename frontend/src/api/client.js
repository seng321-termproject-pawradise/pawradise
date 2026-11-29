const TOKEN_KEY = 'pawradise_token'

export function getToken() {
    return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
}

export async function apiRequest(path, { method = 'GET', body } = {}) {
    const headers = { 'Content-Type': 'application/json' }
    const token = getToken()
    if (token) headers.Authorization = `Bearer ${token}`

    const response = await fetch(`/api${path}`, {
        method,
        headers,
        body: body ? JSON.stringify(body) : undefined,
    })

    if (response.status === 401) setToken(null)

    const data = response.status === 204 ? null : await response.json().catch(() => null)
    if (!response.ok) {
        throw { status: response.status, message: data?.message ?? 'Request failed' }
    }
    return data
}