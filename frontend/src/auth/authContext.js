import { createContext } from 'react'

// Kept in its own file so that AuthProvider.jsx only exports a component (react-refresh rule).
export const AuthContext = createContext(null)
