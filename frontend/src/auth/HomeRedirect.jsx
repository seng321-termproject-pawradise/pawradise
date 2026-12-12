import { Navigate } from 'react-router-dom'

import { ROLE_HOME } from './roles'
import { SESSION_STATUS } from './session'
import { useAuth } from './useAuth'

// "/" sends a signed-in user to the home page of their role, everyone else to /login.
export default function HomeRedirect() {
  const { status, user } = useAuth()

  if (status !== SESSION_STATUS.ACTIVE) {
    const state = status === SESSION_STATUS.EXPIRED ? { reason: status } : undefined
    return <Navigate to="/login" replace state={state} />
  }
  return <Navigate to={ROLE_HOME[user.role] ?? '/login'} replace />
}
