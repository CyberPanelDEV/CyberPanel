const API_BASE_URL = '' // Use relative URLs - Vite will proxy to https://localhost

export interface LogEntry {
  _id: string
  timestamp: string
  user: string
  activity: string
  resource: string
  severity: 'high' | 'medium' | 'low'
  status: 'blocked' | 'allowed' | 'pending'
  feed: string
  device?: string
  categories?: string[]
  website?: string
  window_title?: string
  files?: string[]
  raw?: string
  summary?: string  // Human-readable summary
  readable_time?: string  // Formatted timestamp
}

export interface User {
  _id: string
  username: string
  role: 'admin' | 'user'
  created_at: string
  last_login?: string
  status: 'active' | 'inactive'
}

export interface DashboardStats {
  totalAlerts: number
  activeUsers: number
  securityScore: number
  systemUptime: number
}

class ApiService {
  private async request<T>(endpoint: string, options?: RequestInit): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`
    const response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
      ...options,
    })

    if (!response.ok) {
      throw new Error(`API request failed: ${response.status} ${response.statusText}`)
    }

    return response.json()
  }

  // Get all logs from MongoDB
  async getLogs(): Promise<LogEntry[]> {
    try {
        const response = await this.request<any>('/api/logs?limit=100')
      console.log('API Response:', response)
      
      // Handle both old format (array) and new format ({logs: [...], total: ...})
      let logsArray: any[] = []
      
      if (Array.isArray(response)) {
        // Old format: direct array
        logsArray = response
      } else if (response && response.logs && Array.isArray(response.logs)) {
        // New format: {logs: [...], total: ...}
        logsArray = response.logs
      } else {
        console.error('Invalid response structure:', response)
        return []
      }
      
      // Transform the data to match our interface
      return logsArray.map((log: any) => ({
        _id: log._id,
        timestamp: log.timestamp,
        user: log.user || log.username || 'Unknown',
        activity: log.activity || log.event_type || 'Unknown Activity',
        resource: log.resource || log.details || 'Unknown Resource',
        severity: this.determineSeverity(log),
        status: this.determineStatus(log),
        feed: log.agent || 'Unknown',
        device: log.device || log.device_name,
        categories: log.categories || [],
        website: log.website,
        window_title: log.window_title,
        files: log.files || [],
        raw: log.details,
        summary: log.summary,  // Pass through human-readable summary
        readable_time: log.readable_time  // Pass through formatted time
      }))
    } catch (error) {
      console.error('Error fetching logs:', error)
      throw error
    }
  }

  private determineSeverity(log: any): 'high' | 'medium' | 'low' {
    const activity = (log.activity || log.event_type || '').toLowerCase()
    if (activity.includes('blocked') || activity.includes('denied') || activity.includes('failed')) {
      return 'high'
    }
    if (activity.includes('warning') || activity.includes('suspicious')) {
      return 'medium'
    }
    return 'low'
  }

  private determineStatus(log: any): 'blocked' | 'allowed' | 'pending' {
    const activity = (log.activity || log.event_type || '').toLowerCase()
    if (activity.includes('blocked') || activity.includes('denied')) {
      return 'blocked'
    }
    if (activity.includes('allowed') || activity.includes('success')) {
      return 'allowed'
    }
    return 'pending'
  }

  // Get dashboard statistics
  async getDashboardStats(): Promise<DashboardStats> {
    const logs = await this.getLogs()
    
    // Calculate stats from real data
    const totalAlerts = logs.length
    const uniqueUsers = new Set(logs.map(log => log.user)).size
    const blockedCount = logs.filter(log => log.status === 'blocked').length
    const securityScore = totalAlerts > 0 ? Math.round((blockedCount / totalAlerts) * 100) : 100
    
    return {
      totalAlerts,
      activeUsers: uniqueUsers,
      securityScore,
      systemUptime: 99.9 // This would come from system monitoring
    }
  }

  // Get chart data for alerts by day
  async getAlertsByDay(): Promise<Array<{ name: string; alerts: number; blocked: number }>> {
    const logs = await this.getLogs()
    const last7Days = Array.from({ length: 7 }, (_, i) => {
      const date = new Date()
      date.setDate(date.getDate() - i)
      return date
    }).reverse()

    return last7Days.map(date => {
      const dayName = date.toLocaleDateString('en-US', { weekday: 'short' })
      const dayLogs = logs.filter(log => {
        const logDate = new Date(log.timestamp)
        return logDate.toDateString() === date.toDateString()
      })
      
      return {
        name: dayName,
        alerts: dayLogs.length,
        blocked: dayLogs.filter(log => log.status === 'blocked').length
      }
    })
  }

  // Get alert categories data
  async getAlertCategories(): Promise<Array<{ name: string; value: number; color: string }>> {
    const logs = await this.getLogs()
    const categoryCounts: Record<string, number> = {}
    
    logs.forEach(log => {
      const category = log.activity || 'Unknown'
      categoryCounts[category] = (categoryCounts[category] || 0) + 1
    })

    const colors = ['#ef4444', '#f97316', '#3b82f6', '#10b981', '#6b7280']
    return Object.entries(categoryCounts)
      .sort(([,a], [,b]) => b - a)
      .slice(0, 5)
      .map(([name, value], index) => ({
        name,
        value,
        color: colors[index] || '#6b7280'
      }))
  }

  // Get recent activities (last 10 logs)
  async getRecentActivities(): Promise<LogEntry[]> {
    const logs = await this.getLogs()
    return logs
      .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
      .slice(0, 10)
  }

  // Get users (this would need to be implemented in your Flask API)
  async getUsers(): Promise<User[]> {
    try {
      return await this.request<User[]>('/api/users')
    } catch (error) {
      // Fallback to mock data if API not available
      console.warn('Users API not available, using mock data')
      return [
        {
          _id: '1',
          username: 'admin',
          role: 'admin',
          created_at: new Date().toISOString(),
          status: 'active'
        }
      ]
    }
  }

  // Authentication methods
  async login(username: string, password: string): Promise<{ token: string; user: User }> {
    const response = await this.request<{ session_id: string; user: User }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password })
    })
    
    // Transform the response to match our interface
    return {
      token: response.session_id,
      user: response.user
    }
  }

  async verifyToken(token: string): Promise<{ user: User }> {
    return this.request<{ user: User }>('/api/auth/verify', {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
  }

  async logout(token: string): Promise<void> {
    return this.request<void>('/api/auth/logout', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
  }
}

export const apiService = new ApiService()
