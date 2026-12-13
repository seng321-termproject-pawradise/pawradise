import { Navigate, useLocation } from 'react-router-dom'

import { SESSION_STATUS } from './session'
import { useAuth } from './useAuth'

// Without an active session the user goes to /login. This is the only place that redirects
// when a session ends, so several 401s or a timer and a 401 together redirect only once.
// state.reason ('expired') lets the Login screen show "Your session has expired";
// state.from lets it return to the requested page.
export default function RequireAuth({ children }) {
  const { status } = useAuth()
  const location = useLocation()

  if (status !== SESSION_STATUS.ACTIVE) {
    const state = status === SESSION_STATUS.LOGGED_OUT ? undefined : { from: location, reason: status }
    return <Navigate to="/login" replace state={state} />
  }
  return children
}
