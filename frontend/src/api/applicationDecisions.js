import { apiRequest } from './client'

// US-14 (FR-11, FR-19, FR-20): the Shelter Owner approves or rejects a Pending application.

// Returns { application, animal, autoRejectedApplicationIds }
export function approveApplication(applicationId) {
    return apiRequest(`/applications/${applicationId}/approve`, { method: 'POST' })
}

// Returns the rejected application
export function rejectApplication(applicationId) {
    return apiRequest(`/applications/${applicationId}/reject`, { method: 'POST' })
}
