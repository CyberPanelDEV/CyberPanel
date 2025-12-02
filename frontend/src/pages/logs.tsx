import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { useNavigate } from "react-router-dom"
import { useAuth } from "@/contexts/auth-context"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import {
  Search,
  Download,
  MoreHorizontal,
  Eye,
  Shield,
  AlertTriangle,
  Clock,
  User,
  FileText,
  Loader2,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  X,
  Monitor,
  HardDrive,
  Globe
} from "lucide-react"
import { formatDateTime } from "@/lib/utils"
import type { LogEntry } from "@/lib/api"

interface LogsResponse {
  total: number
  page: number
  limit: number
  logs: LogEntry[]
}

interface Device {
  _id: string
  name: string
  ip: string
  os: string
  description: string
  last_seen: string
  status: "online" | "offline"
  created_at: string
}

export function Logs() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [logs, setLogs] = useState<LogEntry[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [devicesLoading, setDevicesLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchTerm, setSearchTerm] = useState("")
  const [selectedSeverity, setSelectedSeverity] = useState<string>("all")
  const [selectedDevice, setSelectedDevice] = useState<string>("all")
  const [currentPage, setCurrentPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [totalLogs, setTotalLogs] = useState(0)
  const [selectedLog, setSelectedLog] = useState<LogEntry | null>(null)
  const [showModal, setShowModal] = useState(false)
  const limit = 20

  // Check if user is admin
  useEffect(() => {
    if (user && user.role !== "admin") {
      navigate("/")
    }
  }, [user, navigate])

  const fetchDevices = async () => {
    setDevicesLoading(true)
    try {
      const token = localStorage.getItem('session_id')
      const response = await fetch('http://localhost:5000/api/devices/list', {
        headers: {
          'Authorization': `Bearer ${token}`,
        }
      })
      if (response.ok) {
        const data = await response.json()
        setDevices(data.devices || [])
      } else {
        console.error('Failed to fetch devices:', response.status, response.statusText)
      }
    } catch (error) {
      console.error('Error fetching devices:', error)
    } finally {
      setDevicesLoading(false)
    }
  }

  const fetchLogs = async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams({
        page: currentPage.toString(),
        limit: limit.toString()
      })

      if (searchTerm) params.append("search", searchTerm)
      if (selectedSeverity !== "all") params.append("severity", selectedSeverity)
      if (selectedDevice !== "all") params.append("device", selectedDevice)

      const response = await fetch(`http://localhost:5000/api/logs?${params}`, {
        headers: {
          "Authorization": `Bearer ${localStorage.getItem("session_id")}`
        }
      })

      if (response.ok) {
        const data: LogsResponse = await response.json()
        console.log('Logs API Response:', data)
        setLogs(data.logs || [])
        setTotalLogs(data.total || 0)
        setTotalPages(Math.ceil((data.total || 0) / limit))
      } else {
        console.error('Failed to fetch logs:', response.status, response.statusText)
        setError("Failed to fetch logs")
      }
    } catch (err) {
      console.error('Network error:', err)
      setError("Network error")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDevices()
  }, [])

  useEffect(() => {
    fetchLogs()
  }, [currentPage, searchTerm, selectedSeverity, selectedDevice])

  // Reset to page 1 when filters change
  useEffect(() => {
    setCurrentPage(1)
  }, [searchTerm, selectedSeverity, selectedDevice])

  const handleRefresh = () => {
    fetchLogs()
  }

  const handleLogClick = (log: LogEntry) => {
    console.log('Selected log data:', log)
    setSelectedLog(log)
    setShowModal(true)
  }

  const closeModal = () => {
    setShowModal(false)
    setSelectedLog(null)
  }

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case "high":
        return <AlertTriangle className="h-4 w-4 text-red-500" />
      case "medium":
        return <Shield className="h-4 w-4 text-yellow-500" />
      default:
        return <Eye className="h-4 w-4 text-green-500" />
    }
  }

  const getSeverityVariant = (severity: string) => {
    switch (severity) {
      case "high":
        return "destructive" as const
      case "medium":
        return "warning" as const
      default:
        return "success" as const
    }
  }

  const getStatusVariant = (status: string) => {
    switch (status) {
      case "blocked":
        return "destructive" as const
      case "allowed":
        return "success" as const
      default:
        return "secondary" as const
    }
  }

  if (loading && logs.length === 0) {
    return (
      <div className="max-w-[1200px] mx-auto px-6 flex items-center justify-center min-h-[400px]">
        <div className="flex items-center space-x-2">
          <Loader2 className="h-6 w-6 animate-spin" />
          <span>Loading logs...</span>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-[1200px] mx-auto px-6 flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <AlertTriangle className="h-12 w-12 text-destructive mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Failed to load logs</h3>
          <p className="text-muted-foreground mb-4">{error}</p>
          <Button onClick={handleRefresh}>
            <RefreshCw className="h-4 w-4 mr-2" />
            Retry
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full p-4 space-y-4 overflow-auto">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl lg:text-3xl font-bold tracking-tight">Activity Logs</h1>
            <p className="text-sm text-muted-foreground">
              Complete log history with advanced filtering and search.
            </p>
          </div>
          <div className="flex items-center space-x-2">
            <Button variant="outline" size="sm" onClick={handleRefresh}>
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh
            </Button>
            <Button variant="outline" size="sm">
              <Download className="h-4 w-4 mr-2" />
              Export
            </Button>
          </div>
        </div>
      </motion.div>

      {/* Filters */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
      >
        <Card>
          <CardContent className="pt-6">
            <div className="space-y-4">
              {/* Search Bar */}
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Search logs..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-9"
                />
              </div>

              {/* Severity Filter */}
              <div className="flex flex-wrap gap-2">
                <span className="text-sm font-medium text-muted-foreground self-center">Severity:</span>
                <Button
                  variant={selectedSeverity === "all" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedSeverity("all")}
                >
                  All
                </Button>
                <Button
                  variant={selectedSeverity === "high" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedSeverity("high")}
                >
                  High
                </Button>
                <Button
                  variant={selectedSeverity === "medium" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedSeverity("medium")}
                >
                  Medium
                </Button>
                <Button
                  variant={selectedSeverity === "low" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedSeverity("low")}
                >
                  Low
                </Button>
              </div>

              {/* Device Filter */}
              <div className="flex flex-wrap gap-2">
                <span className="text-sm font-medium text-muted-foreground self-center">Device:</span>
                <Button
                  variant={selectedDevice === "all" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedDevice("all")}
                >
                  <Monitor className="h-3 w-3 mr-1" />
                  All Devices
                </Button>
                {devicesLoading ? (
                  <Button variant="outline" size="sm" disabled>
                    <Loader2 className="h-3 w-3 mr-1 animate-spin" />
                    Loading...
                  </Button>
                ) : (
                  devices.map((device) => (
                    <Button
                      key={device._id}
                      variant={selectedDevice === device.name ? "default" : "outline"}
                      size="sm"
                      onClick={() => setSelectedDevice(device.name)}
                    >
                      <Monitor className="h-3 w-3 mr-1" />
                      {device.name}
                    </Button>
                  ))
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Logs Table */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
      >
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Logs ({totalLogs.toLocaleString()})</CardTitle>
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
            </div>
          </CardHeader>
          <CardContent>
            {logs.length === 0 && !loading ? (
              <div className="text-center py-12">
                <FileText className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
                <h3 className="text-lg font-semibold mb-2">No logs found</h3>
                <p className="text-muted-foreground mb-4">
                  {selectedDevice !== "all"
                    ? `No logs found for device "${selectedDevice}". Try selecting a different device or viewing all devices.`
                    : "No logs match your current filters. Try adjusting your search criteria."}
                </p>
                {selectedDevice !== "all" && (
                  <Button
                    variant="outline"
                    onClick={() => setSelectedDevice("all")}
                  >
                    <Monitor className="h-4 w-4 mr-2" />
                    View All Devices
                  </Button>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                {logs.map((log, index) => (
                  <motion.div
                    key={log._id}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.3, delay: index * 0.05 }}
                    className="flex items-center space-x-4 p-4 rounded-lg border border-border hover:bg-muted/50 transition-colors cursor-pointer"
                    onClick={() => handleLogClick(log)}
                  >
                    <div className="flex-shrink-0">
                      {getSeverityIcon(log.severity)}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-2 mb-1">
                        <Badge variant={getSeverityVariant(log.severity)} className="text-xs">
                          {log.severity}
                        </Badge>
                        <Badge variant={getStatusVariant(log.status)} className="text-xs">
                          {log.status}
                        </Badge>
                        <div className="flex items-center space-x-1 text-xs text-muted-foreground">
                          <Clock className="h-3 w-3" />
                          <span>{log.readable_time || formatDateTime(log.timestamp)}</span>
                        </div>
                      </div>

                      {/* Display summary if available, otherwise fallback to activity */}
                      {log.summary ? (
                        <p className="text-sm font-medium mb-1">
                          {log.summary}
                        </p>
                      ) : (
                        <>
                          <div className="flex items-center space-x-2 mb-1">
                            <div className="flex items-center space-x-1">
                              <User className="h-3 w-3 text-muted-foreground" />
                              <p className="text-sm font-medium truncate">
                                {log.user}
                              </p>
                            </div>
                          </div>
                          <div className="flex items-center space-x-4 text-sm text-muted-foreground">
                            <div className="flex items-center space-x-1">
                              <FileText className="h-3 w-3" />
                              <span>{log.activity}</span>
                            </div>
                          </div>
                          <p className="text-sm text-muted-foreground mt-1">
                            Resource: {log.resource}
                          </p>
                        </>
                      )}
                    </div>

                    <Button variant="ghost" size="icon" className="h-8 w-8">
                      <MoreHorizontal className="h-4 w-4" />
                    </Button>
                  </motion.div>
                ))}
              </div>
            )}

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-between mt-6">
                <div className="text-sm text-muted-foreground">
                  Showing {((currentPage - 1) * limit) + 1} to {Math.min(currentPage * limit, totalLogs)} of {totalLogs} logs
                </div>
                <div className="flex items-center space-x-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                    disabled={currentPage === 1}
                  >
                    <ChevronLeft className="h-4 w-4" />
                    Previous
                  </Button>
                  <span className="text-sm">
                    Page {currentPage} of {totalPages}
                  </span>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
                    disabled={currentPage === totalPages}
                  >
                    Next
                    <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </motion.div>

      {/* Log Details Modal */}
      {showModal && selectedLog && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className="bg-background rounded-lg shadow-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto"
          >
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-semibold">Log Details</h2>
                <Button variant="ghost" size="icon" onClick={closeModal}>
                  <X className="h-4 w-4" />
                </Button>
              </div>

              <div className="space-y-6">
                {/* Summary Section */}
                {selectedLog.summary && (
                  <div className="p-4 bg-primary/5 border border-primary/20 rounded-lg">
                    <div className="flex items-start space-x-2">
                      <FileText className="h-5 w-5 text-primary mt-0.5" />
                      <div className="flex-1">
                        <p className="text-sm font-medium text-primary mb-1">Summary</p>
                        <p className="text-sm leading-relaxed">{selectedLog.summary}</p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Basic Info */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <User className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm font-medium">User</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{selectedLog.user || 'Unknown'}</p>
                  </div>
                  
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <Clock className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm font-medium">Timestamp</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{formatDateTime(selectedLog.timestamp)}</p>
                  </div>
                  
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <FileText className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm font-medium">Activity</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{selectedLog.activity || 'Unknown Activity'}</p>
                  </div>
                  
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <HardDrive className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm font-medium">Resource</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{selectedLog.resource || 'Unknown Resource'}</p>
                  </div>
                </div>

                {/* Status Badges */}
                <div className="flex items-center space-x-4">
                  <div className="flex items-center space-x-2">
                    <span className="text-sm font-medium">Severity:</span>
                    <Badge variant={getSeverityVariant(selectedLog.severity)}>
                      {selectedLog.severity}
                    </Badge>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className="text-sm font-medium">Status:</span>
                    <Badge variant={getStatusVariant(selectedLog.status)}>
                      {selectedLog.status}
                    </Badge>
                  </div>
                </div>

                {/* Additional Details */}
                {selectedLog.website && (
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <Globe className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm font-medium">Website</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{selectedLog.website}</p>
                  </div>
                )}

                {selectedLog.window_title && (
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <Monitor className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm font-medium">Window Title</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{selectedLog.window_title}</p>
                  </div>
                )}

                {selectedLog.files && selectedLog.files.length > 0 && (
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <FileText className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm font-medium">Files</span>
                    </div>
                    <div className="space-y-1">
                      {selectedLog.files.map((file, index) => (
                        <p key={index} className="text-sm text-muted-foreground">{file}</p>
                      ))}
                    </div>
                  </div>
                )}

                {/* Raw Details */}
                {selectedLog.raw && (
                  <div className="space-y-2">
                    <span className="text-sm font-medium">Raw Details</span>
                    <div className="bg-muted p-3 rounded-lg">
                      <pre className="text-xs text-muted-foreground whitespace-pre-wrap">
                        {typeof selectedLog.raw === 'string' ? selectedLog.raw : JSON.stringify(selectedLog.raw, null, 2)}
                      </pre>
                    </div>
                  </div>
                )}

                {/* Debug Info */}
                <div className="space-y-2">
                  <span className="text-sm font-medium">Debug Info</span>
                  <div className="bg-muted p-3 rounded-lg">
                    <pre className="text-xs text-muted-foreground whitespace-pre-wrap">
                      {JSON.stringify(selectedLog, null, 2)}
                    </pre>
                  </div>
                </div>
              </div>

              <div className="flex justify-end mt-6">
                <Button onClick={closeModal}>Close</Button>
              </div>
            </div>
          </motion.div>
        </div>
      )}
    </div>
  )
}
