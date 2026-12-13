import { useCallback, useMemo, useSyncExternalStore } from 'react'

import { loginUser, logoutUser, registerUser } from '../api/auth'
import { AuthContext } from './authContext'
import { endSession, getSnapshot, SESSION_STATUS, startSession, subscribe } from './session'

// The session is read synchronously before the first render, so a protected page is not
// redirected to /login while a valid session is being restored.
export default function AuthProvider({ children }) {
  const session = useSyncExternalStore(subscribe, getSnapshot, getSnapshot)

  const login = useCallback(async (email, password) => {
    const response = await loginUser(email, password)
    startSession(response)
    return response.user
  }, [])

  // No automatic login after registration: the Register screen sends the user to Login.
  const register = useCallback((data) => registerUser(data), [])

  // The local session ends first. The logout request is sent afterwards with the old token;
  // its result (204, 401, 403 or a network error) is ignored and cannot redirect again.
  const logout = useCallback(() => {
    const token = endSession(SESSION_STATUS.LOGGED_OUT)
    if (token) logoutUser(token).catch(() => {})
  }, [])

  const value = useMemo(
    () => ({
      status: session.status,
      user: session.user,
      sessionId: session.sessionId,
      isAuthenticated: session.status === SESSION_STATUS.ACTIVE,
      login,
      register,
      logout,
    }),
    [session, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
