import { apiRequest } from './client'

// US-12 submitApplication (POST /applications). Body: NewApplication
// { animalId, livesInApartment, documents: [{ type, url }], note? }. 201 returns the Application.
// (A separate file from api/applications.js, which the Screen 6/7 branch adds.)
export function submitApplication(application) {
  return apiRequest('/applications', { method: 'POST', body: application })
}
