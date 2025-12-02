import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Shield,
  Users,
  AlertTriangle,
  TrendingUp,
  Activity,
  Clock,
  Database,
  Zap,
  Eye,
  FileText,
  Download,
  RefreshCw,
  Filter,
  Search,
  ChevronRight,
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { MetricsDashboard, MetricData } from '@/components/enterprise/metrics-dashboard'
import { ActivityFeed, ActivityItem } from '@/components/enterprise/activity-feed'
import { DataTable } from '@/components/enterprise/data-table'
import { ColumnDef } from '@tanstack/react-table'
import { useDashboardStats, useLogs } from '@/hooks/use-api'
import { LogEntry } from '@/lib/api'
import { useAuth } from '@/contexts/auth-context'
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'
import { format } from 'date-fns'

export function EnhancedDashboard() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const { stats, loading: statsLoading, error: statsError, refetch: refetchStats } = useDashboardStats()
  const { logs, loading: logsLoading, error: logsError, refetch: refetchLogs } = useLogs()
  const [timeRange, setTimeRange] = useState<'24h' | '7d' | '30d' | '90d'>('7d')
  const [selectedLog, setSelectedLog] = useState<LogEntry | null>(null)

  // Refresh data every 30 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      refetchStats()
      refetchLogs()
    }, 30000)

    return () => clearInterval(interval)
  }, [refetchStats, refetchLogs])

  // Metrics configuration
  const metrics: MetricData[] = stats ? [
    {
      id: 'total-alerts',
      title: 'Total Alerts',
      value: stats.totalAlerts.toLocaleString(),
      change: 12,
      changeLabel: 'vs last week',
      icon: AlertTriangle,
      description: 'Security events detected',
      trend: 'up',
      color: 'red',
      unit: '',
    },
    {
      id: 'active-users',
      title: 'Active Users',
      value: stats.activeUsers.toLocaleString(),
      change: 5,
      changeLabel: 'vs yesterday',
      icon: Users,
      description: 'Currently active users',
      trend: 'up',
      color: 'blue',
      unit: '',
    },
    {
      id: 'security-score',
      title: 'Security Score',
      value: stats.securityScore,
      change: stats.securityScore >= 80 ? 2 : -5,
      changeLabel: 'this month',
      icon: Shield,
      description: 'Overall security posture',
      trend: stats.securityScore >= 80 ? 'up' : 'down',
      color: stats.securityScore >= 80 ? 'green' : stats.securityScore >= 60 ? 'yellow' : 'red',
      target: 100,
      unit: '%',
    },
    {
      id: 'system-uptime',
      title: 'System Uptime',
      value: stats.systemUptime,
      change: 0,
      changeLabel: 'stable',
      icon: Zap,
      description: 'Service availability',
      trend: 'neutral',
      color: 'green',
      target: 100,
      unit: '%',
    },
  ] : []

  // Activity feed items
  const activityItems: ActivityItem[] = logs ? logs.slice(0, 20).map((log) => ({
    id: log._id,
    type: log.severity === 'high' ? 'error' : log.severity === 'medium' ? 'warning' : 'info',
    title: log.activity,
    description: log.resource || 'No additional details',
    timestamp: new Date(log.timestamp),
    user: log.user,
    metadata: {
      severity: log.severity,
      status: log.status,
    },
    action: {
      label: 'View Details',
      onClick: () => setSelectedLog(log),
    },
  })) : []

  // Table columns
  const columns: ColumnDef<LogEntry>[] = [
    {
      accessorKey: 'timestamp',
      header: 'Time',
      cell: ({ row }) => (
        <div className="flex flex-col">
          <span className="font-medium">{format(new Date(row.getValue('timestamp')), 'HH:mm:ss')}</span>
          <span className="text-xs text-muted-foreground">{format(new Date(row.getValue('timestamp')), 'MMM dd, yyyy')}</span>
        </div>
      ),
    },
    {
      accessorKey: 'user',
      header: 'User',
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center">
            <span className="text-xs font-semibold text-primary">
              {row.getValue<string>('user').charAt(0).toUpperCase()}
            </span>
          </div>
          <span className="font-medium">{row.getValue('user')}</span>
        </div>
      ),
    },
    {
      accessorKey: 'activity',
      header: 'Activity',
      cell: ({ row }) => (
        <div className="max-w-[300px]">
          <p className="font-medium truncate">{row.getValue('activity')}</p>
          <p className="text-xs text-muted-foreground truncate">{row.original.resource}</p>
        </div>
      ),
    },
    {
      accessorKey: 'severity',
      header: 'Severity',
      cell: ({ row }) => {
        const severity = row.getValue<string>('severity')
        return (
          <Badge
            variant={severity === 'high' ? 'destructive' : severity === 'medium' ? 'secondary' : 'default'}
            className={
              severity === 'high'
                ? 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300'
                : severity === 'medium'
                ? 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300'
                : 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300'
            }
          >
            {severity}
          </Badge>
        )
      },
    },
    {
      accessorKey: 'status',
      header: 'Status',
      cell: ({ row }) => {
        const status = row.getValue<string>('status')
        return (
          <Badge variant="outline" className={
            status === 'blocked'
              ? 'border-red-300 text-red-700 dark:border-red-700 dark:text-red-400'
              : status === 'allowed'
              ? 'border-green-300 text-green-700 dark:border-green-700 dark:text-green-400'
              : 'border-gray-300 text-gray-700 dark:border-gray-700 dark:text-gray-400'
          }>
            {status}
          </Badge>
        )
      },
    },
  ]

  // Chart data
  const chartData = [
    { name: 'Mon', alerts: 12, blocked: 3, allowed: 9 },
    { name: 'Tue', alerts: 19, blocked: 7, allowed: 12 },
    { name: 'Wed', alerts: 8, blocked: 2, allowed: 6 },
    { name: 'Thu', alerts: 15, blocked: 4, allowed: 11 },
    { name: 'Fri', alerts: 22, blocked: 8, allowed: 14 },
    { name: 'Sat', alerts: 6, blocked: 1, allowed: 5 },
    { name: 'Sun', alerts: 9, blocked: 2, allowed: 7 },
  ]

  const severityData = [
    { name: 'High', value: 35, color: '#ef4444' },
    { name: 'Medium', value: 45, color: '#f59e0b' },
    { name: 'Low', value: 20, color: '#10b981' },
  ]

  if (statsLoading || logsLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="flex flex-col items-center gap-4">
          <RefreshCw className="h-8 w-8 animate-spin text-primary" />
          <p className="text-muted-foreground">Loading dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800">
      {/* Header */}
      <div className="border-b bg-white/50 dark:bg-gray-900/50 backdrop-blur-lg sticky top-0 z-10">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                Security Command Center
              </h1>
              <p className="text-sm text-muted-foreground mt-1">
                Real-time monitoring and threat intelligence
              </p>
            </div>
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-green-50 dark:bg-green-950 border border-green-200 dark:border-green-800">
                <div className="h-2 w-2 rounded-full bg-green-500 animate-pulse" />
                <span className="text-sm font-medium text-green-700 dark:text-green-300">Live</span>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  refetchStats()
                  refetchLogs()
                }}
              >
                <RefreshCw className="h-4 w-4 mr-2" />
                Refresh
              </Button>
              <Button size="sm">
                <Download className="h-4 w-4 mr-2" />
                Export Report
              </Button>
            </div>
          </div>
        </div>
      </div>

      <div className="container mx-auto px-6 py-8 space-y-8">
        {/* Metrics Dashboard */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <MetricsDashboard metrics={metrics} columns={4} animated />
        </motion.div>

        {/* Charts Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="grid grid-cols-1 lg:grid-cols-3 gap-6"
        >
          {/* Alerts Trend */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Alert Trends</CardTitle>
                  <CardDescription>Security events over time</CardDescription>
                </div>
                <Tabs value={timeRange} onValueChange={(v) => setTimeRange(v as any)}>
                  <TabsList>
                    <TabsTrigger value="24h">24h</TabsTrigger>
                    <TabsTrigger value="7d">7d</TabsTrigger>
                    <TabsTrigger value="30d">30d</TabsTrigger>
                    <TabsTrigger value="90d">90d</TabsTrigger>
                  </TabsList>
                </Tabs>
              </div>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="colorAlerts" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.8} />
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="colorBlocked" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ef4444" stopOpacity={0.8} />
                      <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="name" stroke="#6b7280" />
                  <YAxis stroke="#6b7280" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'white',
                      border: '1px solid #e5e7eb',
                      borderRadius: '8px',
                    }}
                  />
                  <Legend />
                  <Area
                    type="monotone"
                    dataKey="alerts"
                    stroke="#3b82f6"
                    fillOpacity={1}
                    fill="url(#colorAlerts)"
                    name="Total Alerts"
                  />
                  <Area
                    type="monotone"
                    dataKey="blocked"
                    stroke="#ef4444"
                    fillOpacity={1}
                    fill="url(#colorBlocked)"
                    name="Blocked"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Severity Distribution */}
          <Card>
            <CardHeader>
              <CardTitle>Severity Distribution</CardTitle>
              <CardDescription>Alert breakdown by severity</CardDescription>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={severityData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                    outerRadius={80}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {severityData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
              <div className="flex justify-center gap-4 mt-4 text-xs">
                {severityData.map((item) => (
                  <div key={item.name} className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }} />
                    <span>{item.name}: {item.value}</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Main Content Tabs */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.4 }}
        >
          <Tabs defaultValue="recent" className="space-y-6">
            <TabsList className="grid w-full max-w-md grid-cols-3">
              <TabsTrigger value="recent">Recent Events</TabsTrigger>
              <TabsTrigger value="activity">Activity Feed</TabsTrigger>
              <TabsTrigger value="analytics">Analytics</TabsTrigger>
            </TabsList>

            {/* Recent Events Tab */}
            <TabsContent value="recent" className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Recent Security Events</CardTitle>
                  <CardDescription>
                    Latest activity across all monitored systems
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <DataTable
                    columns={columns}
                    data={logs || []}
                    searchKey="user"
                    onRowClick={(log) => setSelectedLog(log)}
                    enableExport
                    enableRefresh
                    onRefresh={refetchLogs}
                    isLoading={logsLoading}
                  />
                </CardContent>
              </Card>
            </TabsContent>

            {/* Activity Feed Tab */}
            <TabsContent value="activity">
              <ActivityFeed
                items={activityItems}
                maxHeight="700px"
                showFilters
                enableRealtime
                onItemClick={(item) => console.log('Activity clicked:', item)}
              />
            </TabsContent>

            {/* Analytics Tab */}
            <TabsContent value="analytics" className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <Card>
                  <CardHeader>
                    <CardTitle>Threat Intelligence</CardTitle>
                    <CardDescription>Top threats detected this week</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {[
                        { threat: 'Brute Force Attack', count: 45, severity: 'high' },
                        { threat: 'SQL Injection Attempt', count: 23, severity: 'high' },
                        { threat: 'Suspicious File Access', count: 67, severity: 'medium' },
                        { threat: 'Unauthorized API Access', count: 12, severity: 'medium' },
                        { threat: 'Port Scanning', count: 8, severity: 'low' },
                      ].map((item, idx) => (
                        <div key={idx} className="flex items-center justify-between p-3 rounded-lg border">
                          <div className="flex items-center gap-3">
                            <div className={`w-2 h-2 rounded-full ${
                              item.severity === 'high' ? 'bg-red-500' :
                              item.severity === 'medium' ? 'bg-yellow-500' : 'bg-green-500'
                            }`} />
                            <div>
                              <p className="font-medium">{item.threat}</p>
                              <p className="text-xs text-muted-foreground">{item.count} occurrences</p>
                            </div>
                          </div>
                          <ChevronRight className="h-4 w-4 text-muted-foreground" />
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Quick Actions</CardTitle>
                    <CardDescription>Common security operations</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    <Button className="w-full justify-start" variant="outline" onClick={() => navigate('/logs')}>
                      <FileText className="h-4 w-4 mr-2" />
                      View All Logs
                    </Button>
                    <Button className="w-full justify-start" variant="outline" onClick={() => navigate('/security')}>
                      <Shield className="h-4 w-4 mr-2" />
                      Security Settings
                    </Button>
                    {user?.role === 'admin' && (
                      <>
                        <Button className="w-full justify-start" variant="outline" onClick={() => navigate('/users')}>
                          <Users className="h-4 w-4 mr-2" />
                          User Management
                        </Button>
                        <Button className="w-full justify-start" variant="outline" onClick={() => navigate('/admin/devices')}>
                          <Database className="h-4 w-4 mr-2" />
                          Device Management
                        </Button>
                      </>
                    )}
                  </CardContent>
                </Card>
              </div>
            </TabsContent>
          </Tabs>
        </motion.div>
      </div>

      {/* Selected Log Detail Modal - you can add a Dialog component here if needed */}
    </div>
  )
}
