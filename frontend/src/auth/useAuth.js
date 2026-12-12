import { useContext } from 'react'

import { AuthContext } from './authContext'

// {status, user, sessionId, isAuthenticated, login, register, logout}
export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside <AuthProvider>.')
  return auth
}
