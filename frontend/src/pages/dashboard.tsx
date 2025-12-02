import { useState } from "react"
import { motion } from "framer-motion"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { useDashboardStats, useChartData, useLogs } from "@/hooks/use-api"
import { useNavigate } from "react-router-dom"
import { 
  LayoutDashboard, 
  Activity, 
  Users, 
  Shield, 
  Server,
  AlertTriangle,
  Loader2,
  Bell,
  Eye,
  TrendingUp,
  TrendingDown,
  Clock,
  FileText,
  User,
  Search,
  RefreshCw,
  BarChart3,
  PieChart,
  Power
} from "lucide-react"
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart as RechartsPieChart, Cell, Pie } from "recharts"
import type { LogEntry } from "@/lib/api"

export function Dashboard() {
  const navigate = useNavigate()
  const { stats, loading: statsLoading, error: statsError } = useDashboardStats()
  const { alertsByDay, alertCategories, loading: chartsLoading, error: chartsError } = useChartData()
  const { logs, loading: logsLoading, error: logsError } = useLogs()
  const [selectedLog, setSelectedLog] = useState<LogEntry | null>(null)

  const recentActivities = logs ? logs.slice(0, 5) : []

  // Fallback data for charts if API doesn't return data
  const chartData = alertsByDay && alertsByDay.length > 0 ? alertsByDay : [
    { day: 'Mon', alerts: 12, blocked: 3 },
    { day: 'Tue', alerts: 19, blocked: 7 },
    { day: 'Wed', alerts: 8, blocked: 2 },
    { day: 'Thu', alerts: 15, blocked: 4 },
    { day: 'Fri', alerts: 22, blocked: 8 },
    { day: 'Sat', alerts: 6, blocked: 1 },
    { day: 'Sun', alerts: 9, blocked: 2 }
  ]

  const pieData = alertCategories && alertCategories.length > 0 ? alertCategories : [
    { name: 'High Severity', value: 35, severity: 'high' },
    { name: 'Medium Severity', value: 25, severity: 'medium' },
    { name: 'Low Severity', value: 20, severity: 'low' },
    { name: 'System Events', value: 15, severity: 'low' },
    { name: 'Other', value: 5, severity: 'low' }
  ]

  // Color mapping for severity levels
  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'high': return '#ef4444' // red
      case 'medium': return '#f59e0b' // orange
      case 'low': return '#10b981' // green
      default: return '#6b7280' // gray
    }
  }

  const handleSearchResultClick = (log: LogEntry) => {
    setSelectedLog(log)
    const activityElement = document.getElementById('activity-table')
    if (activityElement) {
      activityElement.scrollIntoView({ behavior: 'smooth' })
    }
  }

  if (statsLoading || chartsLoading || logsLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="bg-white rounded-xl shadow-sm border p-8 flex items-center space-x-3">
          <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
          <span className="text-gray-700 font-medium">Loading dashboard...</span>
        </div>
      </div>
    )
  }

  if (statsError || chartsError || logsError) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="bg-white rounded-xl shadow-sm border p-8 text-center max-w-md">
          <AlertTriangle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-gray-900 mb-2">Failed to load dashboard</h3>
          <p className="text-gray-600 mb-4">
            {statsError || chartsError || logsError}
          </p>
          <Button 
            onClick={() => window.location.reload()}
            className="bg-blue-600 hover:bg-blue-700 text-white"
          >
            Try Again
          </Button>
        </div>
      </div>
    )
  }

  const dashboardStats = stats ? [
    {
      title: "Total Alerts",
      value: stats.totalAlerts.toLocaleString(),
      change: "+12%",
      changeType: "negative" as const,
      icon: AlertTriangle,
      color: "text-red-600",
      bgColor: "bg-red-50",
      borderColor: "border-red-200",
      isPrimary: true,
      severity: stats.totalAlerts > 100 ? "high" : stats.totalAlerts > 50 ? "medium" : "low"
    },
    {
      title: "Active Users",
      value: stats.activeUsers.toLocaleString(),
      change: "+5%",
      changeType: "positive" as const,
      icon: Users,
      color: "text-blue-600",
      bgColor: "bg-blue-50",
      borderColor: "border-blue-200",
      isPrimary: false
    },
    {
      title: "Security Score",
      value: `${stats.securityScore}%`,
      change: stats.securityScore >= 80 ? "+2%" : stats.securityScore >= 60 ? "-5%" : "-15%",
      changeType: stats.securityScore >= 80 ? "positive" : stats.securityScore >= 60 ? "neutral" : "negative" as const,
      icon: Shield,
      color: stats.securityScore >= 80 ? "text-green-600" : stats.securityScore >= 60 ? "text-orange-600" : "text-red-600",
      bgColor: stats.securityScore >= 80 ? "bg-green-50" : stats.securityScore >= 60 ? "bg-orange-50" : "bg-red-50",
      borderColor: stats.securityScore >= 80 ? "border-green-200" : stats.securityScore >= 60 ? "border-orange-200" : "border-red-200",
      isPrimary: true
    },
    {
      title: "System Uptime",
      value: `${stats.systemUptime}%`,
      change: "0%",
      changeType: "neutral" as const,
      icon: Power,
      color: "text-green-600",
      bgColor: "bg-green-50",
      borderColor: "border-green-200",
      isPrimary: false
    }
  ] : []

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200">
        <div className="w-full">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
                  <Shield className="w-5 h-5 text-white" />
                </div>
                <h1 className="text-xl font-bold text-gray-900">CyberPanel</h1>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <Button variant="outline" size="sm" className="text-gray-600">
                <Bell className="w-4 h-4 mr-2" />
                Notifications
              </Button>
              <Button variant="outline" size="sm" className="text-gray-600">
                <RefreshCw className="w-4 h-4 mr-2" />
                Refresh
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 w-full">
        {/* Welcome Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mb-6"
        >
          <h2 className="text-xl font-bold text-gray-900 mb-1">Security Dashboard</h2>
          <p className="text-sm text-gray-600">Monitor your security infrastructure and user activities in real-time.</p>
        </motion.div>

        {/* Stats Grid */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8"
        >
          {dashboardStats.map((stat, index) => (
            <motion.div
              key={stat.title}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.1 + index * 0.1 }}
            >
              <Card className={`border-2 ${stat.borderColor} shadow-sm hover:shadow-lg transition-all duration-200 ${
                stat.isPrimary ? 'ring-2 ring-opacity-20 ' + stat.color.replace('text-', 'ring-') : ''
              }`}>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <p className={`text-sm font-medium mb-1 ${stat.isPrimary ? 'font-semibold' : 'text-gray-600'}`}>
                        {stat.title}
                      </p>
                      <p className={`${stat.isPrimary ? 'text-3xl font-extrabold' : 'text-2xl font-bold'} text-gray-900`}>
                        {stat.value}
                      </p>
                      <div className="flex items-center mt-2">
                        {stat.changeType === "positive" ? (
                          <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
                        ) : stat.changeType === "negative" ? (
                          <TrendingDown className="w-4 h-4 text-red-500 mr-1" />
                        ) : (
                          <div className="w-4 h-4 mr-1" />
                        )}
                        <span className={`text-sm font-medium ${
                          stat.changeType === "positive" ? "text-green-600" : 
                          stat.changeType === "negative" ? "text-red-600" : "text-gray-500"
                        }`}>
                          {stat.change}
                        </span>
                      </div>
                    </div>
                    <div className={`w-14 h-14 ${stat.bgColor} rounded-xl flex items-center justify-center shadow-sm`}>
                      <stat.icon className={`w-7 h-7 ${stat.color}`} />
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </motion.div>

        {/* Charts Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="grid grid-cols-1 xl:grid-cols-2 gap-6 mb-8"
        >
          {/* Alerts by Day Chart */}
          <Card className="border-0 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-4">
              <div className="flex items-center justify-between">
                <CardTitle className="text-lg font-semibold text-gray-900 flex items-center">
                  <BarChart3 className="w-5 h-5 mr-2 text-blue-600" />
                  Alerts by Day (Last 7 Days)
                </CardTitle>
                <Button 
                  variant="outline" 
                  size="sm" 
                  onClick={() => navigate('/logs')}
                  className="hover:bg-blue-50 hover:border-blue-300 transition-colors"
                >
                  View All
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis 
                      dataKey="day" 
                      stroke="#666"
                      fontSize={12}
                      tick={{ fill: '#666' }}
                    />
                    <YAxis 
                      stroke="#666"
                      fontSize={12}
                      tick={{ fill: '#666' }}
                      label={{ value: 'Number of Alerts', angle: -90, position: 'insideLeft' }}
                    />
                    <Tooltip 
                      contentStyle={{
                        backgroundColor: 'white',
                        border: '1px solid #e5e7eb',
                        borderRadius: '8px',
                        boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
                      }}
                      formatter={(value, name) => [value, name === 'alerts' ? 'Total Alerts' : 'Blocked']}
                    />
                    <Bar 
                      dataKey="alerts" 
                      fill="#3b82f6"
                      radius={[4, 4, 0, 0]}
                      name="alerts"
                    />
                    <Bar 
                      dataKey="blocked" 
                      fill="#ef4444"
                      radius={[4, 4, 0, 0]}
                      name="blocked"
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>

          {/* Alert Categories Chart */}
          <Card className="border-0 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-4">
              <div className="flex items-center justify-between">
                <CardTitle className="text-lg font-semibold text-gray-900 flex items-center">
                  <PieChart className="w-5 h-5 mr-2 text-green-600" />
                  Alert Categories by Severity
                </CardTitle>
                <Button 
                  variant="outline" 
                  size="sm"
                  className="hover:bg-green-50 hover:border-green-300 transition-colors"
                >
                  Filter
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <RechartsPieChart>
                    <Pie
                      data={pieData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="value"
                    >
                      {pieData.map((entry, index) => (
                        <Cell 
                          key={`cell-${index}`} 
                          fill={getSeverityColor(entry.severity)} 
                        />
                      ))}
                    </Pie>
                    <Tooltip 
                      contentStyle={{
                        backgroundColor: 'white',
                        border: '1px solid #e5e7eb',
                        borderRadius: '8px',
                        boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
                      }}
                      formatter={(value, name) => [value, 'Count']}
                    />
                  </RechartsPieChart>
                </ResponsiveContainer>
                {/* Legend */}
                <div className="flex justify-center mt-4 space-x-4 text-xs">
                  <div className="flex items-center">
                    <div className="w-3 h-3 bg-red-500 rounded-full mr-1"></div>
                    <span>High</span>
                  </div>
                  <div className="flex items-center">
                    <div className="w-3 h-3 bg-orange-500 rounded-full mr-1"></div>
                    <span>Medium</span>
                  </div>
                  <div className="flex items-center">
                    <div className="w-3 h-3 bg-green-500 rounded-full mr-1"></div>
                    <span>Low</span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Recent Activity Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.3 }}
          className="grid grid-cols-1 xl:grid-cols-3 gap-6"
        >
          {/* Recent Activity */}
          <Card className="xl:col-span-2 border-0 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-4">
              <div className="flex items-center justify-between">
                <CardTitle className="text-lg font-semibold text-gray-900 flex items-center">
                  <Activity className="w-5 h-5 mr-2 text-blue-600" />
                  Recent Activity
                </CardTitle>
                <Button 
                  variant="outline" 
                  size="sm" 
                  onClick={() => navigate('/logs')}
                  className="hover:bg-blue-50 hover:border-blue-300 transition-colors"
                >
                  View All
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {recentActivities.length > 0 ? (
                  recentActivities.map((log, index) => (
                    <motion.div
                      key={log._id}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ duration: 0.3, delay: index * 0.1 }}
                      className="flex items-center space-x-4 p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors cursor-pointer"
                      onClick={() => setSelectedLog(log)}
                    >
                      <div className="flex-shrink-0">
                        <div className={`w-3 h-3 rounded-full ${
                          log.severity === 'high' ? 'bg-red-500' : 
                          log.severity === 'medium' ? 'bg-orange-500' : 'bg-green-500'
                        }`} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center space-x-2 mb-1">
                          <User className="w-4 h-4 text-gray-400" />
                          <span className="text-sm font-medium text-gray-900">{log.user}</span>
                          <Badge 
                            variant={log.severity === 'high' ? 'destructive' : log.severity === 'medium' ? 'secondary' : 'default'}
                            className={`text-xs ${
                              log.severity === 'high' ? 'bg-red-100 text-red-800' :
                              log.severity === 'medium' ? 'bg-orange-100 text-orange-800' :
                              'bg-green-100 text-green-800'
                            }`}
                          >
                            {log.severity}
                          </Badge>
                        </div>
                        <p className="text-sm text-gray-600 truncate">{log.activity}</p>
                        <div className="flex items-center space-x-4 text-xs text-gray-500 mt-1">
                          <div className="flex items-center space-x-1">
                            <Clock className="w-3 h-3" />
                            <span>{new Date(log.timestamp).toLocaleString()}</span>
                          </div>
                          <div className="flex items-center space-x-1">
                            <FileText className="w-3 h-3" />
                            <span>{log.resource}</span>
                          </div>
                        </div>
                      </div>
                    </motion.div>
                  ))
                ) : (
                  <div className="text-center py-8 text-gray-500">
                    <Activity className="w-12 h-12 mx-auto mb-2 text-gray-400" />
                    <p>No recent activity</p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Quick Actions */}
          <Card className="border-0 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-4">
              <CardTitle className="text-lg font-semibold text-gray-900">Quick Actions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Button 
                className="w-full justify-start bg-blue-600 hover:bg-blue-700 text-white shadow-sm hover:shadow-md transition-all"
                onClick={() => navigate('/logs')}
              >
                <FileText className="w-4 h-4 mr-2" />
                View All Logs
              </Button>
              <Button 
                variant="outline" 
                className="w-full justify-start hover:bg-gray-50 hover:shadow-sm transition-all"
                onClick={() => navigate('/profiles')}
              >
                <Users className="w-4 h-4 mr-2" />
                User Profiles
              </Button>
              <Button 
                variant="outline" 
                className="w-full justify-start hover:bg-gray-50 hover:shadow-sm transition-all"
                onClick={() => navigate('/security')}
              >
                <Shield className="w-4 h-4 mr-2" />
                Security Settings
              </Button>
              <Button 
                variant="outline" 
                className="w-full justify-start hover:bg-gray-50 hover:shadow-sm transition-all"
                onClick={() => navigate('/admin/users')}
              >
                <User className="w-4 h-4 mr-2" />
                User Management
              </Button>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </div>
  )
}
