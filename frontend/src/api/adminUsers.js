import { apiRequest } from './client'

// US-04 (FR-06): Admin lists users and bans or unbans them.

// role: '' (all), 'ADMIN', 'SHELTER_OWNER' or 'ADOPTER'
export function listUsers(role = '') {
    const query = role ? `?role=${encodeURIComponent(role)}` : ''
    return apiRequest(`/admin/users${query}`)
}

// Returns { user, autoRejectedApplicationIds }
export function banUser(userId) {
    return apiRequest(`/admin/users/${userId}/ban`, { method: 'POST' })
}

export function unbanUser(userId) {
    return apiRequest(`/admin/users/${userId}/unban`, { method: 'POST' })
}