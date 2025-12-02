import { useState, useEffect } from 'react'
import { apiService, LogEntry, User, DashboardStats } from '@/lib/api'

export function useLogs() {
  const [logs, setLogs] = useState<LogEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchLogs = async () => {
      try {
        setLoading(true)
        console.log('Fetching logs...')
        const data = await apiService.getLogs()
        console.log('Logs data received:', data)
        setLogs(data || [])
        setError(null)
      } catch (err) {
        console.error('Error fetching logs:', err)
        setError(err instanceof Error ? err.message : 'Failed to fetch logs')
      } finally {
        setLoading(false)
      }
    }

    fetchLogs()
    
    // Refresh data every 30 seconds
    const interval = setInterval(fetchLogs, 30000)
    return () => clearInterval(interval)
  }, [])

  return { logs, loading, error, refetch: () => window.location.reload() }
}

export function useDashboardStats() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchStats = async () => {
      try {
        setLoading(true)
        console.log('Fetching dashboard stats...')
        const data = await apiService.getDashboardStats()
        console.log('Stats data received:', data)
        setStats(data)
        setError(null)
      } catch (err) {
        console.error('Error fetching stats:', err)
        setError(err instanceof Error ? err.message : 'Failed to fetch stats')
      } finally {
        setLoading(false)
      }
    }

    fetchStats()
    
    // Refresh data every 30 seconds
    const interval = setInterval(fetchStats, 30000)
    return () => clearInterval(interval)
  }, [])

  return { stats, loading, error }
}

export function useChartData() {
  const [alertsByDay, setAlertsByDay] = useState<Array<{ name: string; alerts: number; blocked: number }>>([])
  const [alertCategories, setAlertCategories] = useState<Array<{ name: string; value: number; color: string }>>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchChartData = async () => {
      try {
        setLoading(true)
        console.log('Fetching chart data...')
        const [alertsData, categoriesData] = await Promise.all([
          apiService.getAlertsByDay(),
          apiService.getAlertCategories()
        ])
        console.log('Chart data received:', { alertsData, categoriesData })
        setAlertsByDay(alertsData || [])
        setAlertCategories(categoriesData || [])
        setError(null)
      } catch (err) {
        console.error('Error fetching chart data:', err)
        setError(err instanceof Error ? err.message : 'Failed to fetch chart data')
      } finally {
        setLoading(false)
      }
    }

    fetchChartData()
    
    // Refresh data every 30 seconds
    const interval = setInterval(fetchChartData, 30000)
    return () => clearInterval(interval)
  }, [])

  return { alertsByDay, alertCategories, loading, error }
}

export function useUsers() {
  const [users, setUsers] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchUsers = async () => {
      try {
        setLoading(true)
        const data = await apiService.getUsers()
        setUsers(data)
        setError(null)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch users')
        console.error('Error fetching users:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchUsers()
  }, [])

  return { users, loading, error, refetch: () => window.location.reload() }
}
