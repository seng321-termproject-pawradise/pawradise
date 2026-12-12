import { Navigate, Route, Routes } from 'react-router-dom'

import AppLayout from './layouts/AppLayout'
import AddAnimalPage from './pages/AddAnimalPage'
import EditAnimalPage from './pages/EditAnimalPage'
import ErrorPage from './pages/errors/ErrorPage'
import NotFoundPage from './pages/errors/NotFoundPage'
import Placeholder from './pages/Placeholder'
import ApplicationDetail from './pages/applications/ApplicationDetail'
import MyApplications from './pages/applications/MyApplications'
import ShelterProfile from './pages/shelter/ShelterProfile'
import ApplicationReview from './pages/shelter/ApplicationReview'
import ShelterRequestReview from './pages/admin/ShelterRequestReview'
import ShelterRequests from './pages/admin/ShelterRequests'
import AnimalStatusHistory from './pages/shelter/AnimalStatusHistory'

// Temporary until login is implemented (US-01): set in the browser console with
// localStorage.setItem('pawradise_role', 'ADMIN') and reload.
const role = localStorage.getItem('pawradise_role') ?? 'ADOPTER'

const page = (title) => <Placeholder title={title} />

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="/login" element={page('1 – Login')} />
      <Route path="/register" element={page('2 – Register')} />

      <Route element={<AppLayout role={role} />}>
        {/* Adopter */}
        <Route path="/animals" element={page('3 – Animal Listing')} />
        <Route path="/animals/:animalId" element={page('4 – Animal Detail')} />
        <Route path="/animals/:animalId/apply" element={page('5 – Adoption Application Form')} />
        <Route path="/my-applications" element={<MyApplications />} />
        <Route path="/my-applications/:applicationId" element={<ApplicationDetail />} />

        {/* Shelter Owner */}
        <Route path="/shelter/profile" element={<ShelterProfile />} />
        <Route path="/shelter/animals" element={page('9 – Animal Management')} />
        <Route path="/shelter/animals/new" element={<AddAnimalPage />} />
        <Route path="/shelter/animals/:animalId/edit" element={<EditAnimalPage />} />
        <Route path="/shelter/applications" element={page('12 – Application Management')} />
        <Route path="/shelter/applications/:applicationId" element={<ApplicationReview />} />
        <Route path="/shelter/animals/:animalId/history" element={<AnimalStatusHistory />} />
        <Route path="/shelter/animals/:animalId/handover" element={page('15 – Handover')} />

        {/* Admin */}
        <Route path="/admin/users" element={page('16 – User Management')} />
        <Route path="/admin/shelter-requests" element={<ShelterRequests />} />
        <Route path="/admin/shelter-requests/:shelterId" element={<ShelterRequestReview />} />
      </Route>

      <Route path="/error/:code" element={<ErrorPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}