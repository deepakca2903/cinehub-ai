import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { fetchCurrentUser, TOKEN_STORAGE_KEY } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY))
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem(TOKEN_STORAGE_KEY)))

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    setToken(null)
    setUser(null)
  }, [])

  const saveSession = useCallback((accessToken, userProfile) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, accessToken)
    setToken(accessToken)
    setUser(userProfile)
  }, [])

  const refreshUser = useCallback(async () => {
    const storedToken = localStorage.getItem(TOKEN_STORAGE_KEY)
    if (!storedToken) {
      clearSession()
      return null
    }
    try {
      const profile = await fetchCurrentUser()
      setToken(storedToken)
      setUser(profile)
      return profile
    } catch {
      clearSession()
      return null
    }
  }, [clearSession])

  useEffect(() => {
    const storedToken = localStorage.getItem(TOKEN_STORAGE_KEY)
    if (!storedToken) return

    let cancelled = false
    fetchCurrentUser()
      .then((profile) => {
        if (cancelled) return
        setUser(profile)
        setLoading(false)
      })
      .catch(() => {
        if (cancelled) return
        clearSession()
        setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [clearSession])

  const value = {
    token,
    user,
    loading,
    isAuthenticated: Boolean(token && user),
    login: saveSession,
    logout: clearSession,
    refreshUser,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used inside an AuthProvider.')
  }
  return context
}
