import { Navigate, useLocation } from 'react-router-dom'

import { findRouteAccess } from './routeAccess.js'
import { useAuth } from './useAuth'

// Checks the role of the signed-in user against the explicit access table (routeAccess.js).
// A route without an access entry is denied. The backend still authorizes every request.
export default function RequireRole({ children }) {
  const { user } = useAuth()
  const { pathname } = useLocation()
  const entry = findRouteAccess(pathname)

  if (!entry) {
    if (import.meta.env.DEV) {
      console.warn(`[RequireRole] No access entry for "${pathname}". Add it to src/auth/routeAccess.js.`)
    }
    return <Navigate to="/error/403" replace />
  }
  if (!entry.roles.includes(user?.role)) return <Navigate to="/error/403" replace />
  return children
}
