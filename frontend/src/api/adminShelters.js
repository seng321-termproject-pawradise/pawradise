import { apiRequest } from './client'

// US-03 (FR-03, FR-04): Admin reviews shelter registration requests.

// status: 'Pending' (default on the server), 'Approved' or 'Rejected'
export function listShelterRequests(status = 'Pending') {
    return apiRequest(`/admin/shelters/requests?status=${encodeURIComponent(status)}`)
}

// There is no endpoint for a single shelter, so the review screen finds it in the lists.
export async function findShelterRequest(shelterId) {
    const lists = await Promise.all(
        ['Pending', 'Approved', 'Rejected'].map((status) => listShelterRequests(status)),
    )
    return lists.flat().find((shelter) => shelter.id === Number(shelterId)) ?? null
}

export function approveShelterRequest(shelterId) {
    return apiRequest(`/admin/shelters/${shelterId}/approve`, { method: 'POST' })
}

export function rejectShelterRequest(shelterId) {
    return apiRequest(`/admin/shelters/${shelterId}/reject`, { method: 'POST' })
}