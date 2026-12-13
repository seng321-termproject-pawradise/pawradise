import { Route, Routes } from 'react-router-dom'

import HomeRedirect from './auth/HomeRedirect'
import RequireAuth from './auth/RequireAuth'
import RequireRole from './auth/RequireRole'
import AppLayout from './layouts/AppLayout'
import AddAnimalPage from './pages/AddAnimalPage'
import AdoptionApplicationPage from './pages/AdoptionApplicationPage'
import AnimalDetailPage from './pages/AnimalDetailPage'
import EditAnimalPage from './pages/EditAnimalPage'
import ErrorPage from './pages/errors/ErrorPage'
import NotFoundPage from './pages/errors/NotFoundPage'
import LoginPage from './pages/LoginPage'
import Placeholder from './pages/Placeholder'
import ApplicationDetail from './pages/applications/ApplicationDetail'
import MyApplications from './pages/applications/MyApplications'
import ShelterRequestReview from './pages/admin/ShelterRequestReview'
import ShelterRequests from './pages/admin/ShelterRequests'
import RegisterPage from './pages/RegisterPage'
import AnimalManagement from './pages/shelter/AnimalManagement'
import AnimalStatusHistory from './pages/shelter/AnimalStatusHistory'
import ApplicationManagement from './pages/shelter/ApplicationManagement'
import Handover from './pages/shelter/Handover'
import ShelterProfile from './pages/shelter/ShelterProfile'
import UserManagement from './pages/admin/UserManagement'
import ApplicationReview from './pages/shelter/ApplicationReview'

const page = (title) => <Placeholder title={title} />

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomeRedirect />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route
        element={
          <RequireAuth>
            <RequireRole>
              <AppLayout />
            </RequireRole>
          </RequireAuth>
        }
      >
        {/* Adopter */}
        <Route path="/animals" element={page('3 – Animal Listing')} />
        <Route path="/animals/:animalId" element={<AnimalDetailPage />} />
        <Route path="/animals/:animalId/apply" element={<AdoptionApplicationPage />} />
        <Route path="/my-applications" element={<MyApplications />} />
        <Route path="/my-applications/:applicationId" element={<ApplicationDetail />} />

        {/* Shelter Owner */}
        <Route path="/shelter/profile" element={<ShelterProfile />} />
        <Route path="/shelter/animals" element={<AnimalManagement />} />
        <Route path="/shelter/animals/new" element={<AddAnimalPage />} />
        <Route path="/shelter/animals/:animalId/edit" element={<EditAnimalPage />} />
        <Route path="/shelter/applications" element={<ApplicationManagement />} />
        <Route path="/shelter/applications/:applicationId" element={<ApplicationReview />} />
        <Route path="/shelter/animals/:animalId/history" element={<AnimalStatusHistory />} />
        <Route path="/shelter/animals/:animalId/handover" element={<Handover />} />

        {/* Admin */}
        <Route path="/admin/users" element={<UserManagement />} />
        <Route path="/admin/shelter-requests" element={<ShelterRequests />} />
        <Route path="/admin/shelter-requests/:shelterId" element={<ShelterRequestReview />} />
      </Route>

      <Route path="/error/:code" element={<ErrorPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}