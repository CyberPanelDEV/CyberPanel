import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import { apiService, User } from '@/lib/api'

interface AuthContextType {
  user: User | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  isAuthenticated: boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Check if user is already logged in
    const token = localStorage.getItem('session_id')
    const storedUser = localStorage.getItem('user')

    if (token && storedUser) {
      try {
        const userData = JSON.parse(storedUser)
        setUser(userData)

        // Verify token is still valid
        apiService.verifyToken(token)
          .then((response) => {
            setUser(response.user)
          })
          .catch((error) => {
            // Token is invalid, clear storage
            console.warn('Token verification failed:', error)
            localStorage.removeItem('session_id')
            localStorage.removeItem('user')
            setUser(null)
          })
          .finally(() => {
            setLoading(false)
          })
      } catch (error) {
        console.error('Error parsing stored user data:', error)
        localStorage.removeItem('session_id')
        localStorage.removeItem('user')
        setUser(null)
        setLoading(false)
      }
    } else {
      setLoading(false)
    }
  }, [])

  const login = async (username: string, password: string) => {
    const response = await apiService.login(username, password)
    localStorage.setItem('session_id', response.token)
    localStorage.setItem('user', JSON.stringify(response.user))
    setUser(response.user)
  }

  const logout = () => {
    const token = localStorage.getItem('session_id')
    if (token) {
      apiService.logout(token).catch(() => {
        // Ignore logout errors
      })
    }
    localStorage.removeItem('session_id')
    localStorage.removeItem('user')
    setUser(null)
  }

  const value = {
    user,
    loading,
    login,
    logout,
    isAuthenticated: !!user
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
