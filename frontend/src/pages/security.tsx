import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Checkbox } from "@/components/ui/checkbox"
import { Progress } from "@/components/ui/progress"
import { 
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { 
  Shield, 
  AlertTriangle, 
  CheckCircle, 
  XCircle,
  Search,
  Filter,
  Download,
  RefreshCw,
  Lock,
  Eye,
  EyeOff,
  Key,
  UserCheck,
  Clock,
  Loader2,
  X,
  FileText,
  Calendar,
  User,
  Activity,
  Server,
  Monitor,
  Wifi,
  WifiOff,
  Play
} from "lucide-react"
import { useLogs } from "@/hooks/use-api"
import { useToast } from "@/hooks/use-toast"
import type { LogEntry } from "@/lib/api"

interface Device {
  _id: string
  name: string
  ip: string
  os: string
  status: "online" | "offline"
}

export function Security() {
  const [searchTerm, setSearchTerm] = useState("")
  const [selectedThreat, setSelectedThreat] = useState<string>("all")
  const [selectedLog, setSelectedLog] = useState<LogEntry | null>(null)
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [isScanModalOpen, setIsScanModalOpen] = useState(false)
  const [devices, setDevices] = useState<Device[]>([])
  const [selectedDevices, setSelectedDevices] = useState<string[]>([])
  const [isScanning, setIsScanning] = useState(false)
  const [scanProgress, setScanProgress] = useState(0)
  const [scanStatus, setScanStatus] = useState<any>(null)
  const { logs, loading, error, refetch } = useLogs()
  const { toast } = useToast()

  // Filter logs for security-related events
  const securityLogs = logs.filter(log => 
    log.severity === 'high' || 
    log.status === 'blocked' ||
    log.activity.toLowerCase().includes('security') ||
    log.activity.toLowerCase().includes('threat') ||
    log.activity.toLowerCase().includes('attack')
  )

  const filteredLogs = securityLogs.filter(log => {
    const matchesSearch = log.user.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         log.activity.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         log.resource.toLowerCase().includes(searchTerm.toLowerCase())
    
    const matchesThreat = selectedThreat === "all" || log.severity === selectedThreat
    
    return matchesSearch && matchesThreat
  })

  const getThreatIcon = (severity: string) => {
    switch (severity) {
      case "high":
        return <AlertTriangle className="h-4 w-4 text-red-500" />
      case "medium":
        return <Shield className="h-4 w-4 text-yellow-500" />
      default:
        return <CheckCircle className="h-4 w-4 text-green-500" />
    }
  }

  const getThreatVariant = (severity: string) => {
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

  const handleLogClick = (log: LogEntry) => {
    setSelectedLog(log)
    setIsDialogOpen(true)
  }

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      timeZoneName: 'short'
    })
  }

  const fetchDevices = async () => {
    try {
      const response = await fetch('/api/devices/list')
      if (response.ok) {
        const data = await response.json()
        setDevices(data.devices)
      }
    } catch (error) {
      console.error('Error fetching devices:', error)
    }
  }

  const startScan = async () => {
    if (selectedDevices.length === 0) {
      toast({
        title: "Error",
        description: "Please select at least one device to scan",
        variant: "destructive"
      })
      return
    }

    try {
      setIsScanning(true)
      setIsScanModalOpen(false)
      
      const response = await fetch('/api/scan/run', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ devices: selectedDevices }),
      })

      if (response.ok) {
        toast({
          title: "Scan Started",
          description: "Security scan is now running on selected devices",
          variant: "success"
        })
        
        // Start polling for scan status
        pollScanStatus()
      } else {
        const error = await response.json()
        throw new Error(error.error || 'Failed to start scan')
      }
    } catch (error) {
      console.error('Error starting scan:', error)
      toast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to start scan",
        variant: "destructive"
      })
      setIsScanning(false)
    }
  }

  const pollScanStatus = () => {
    const interval = setInterval(async () => {
      try {
        const response = await fetch('/api/scan/status')
        if (response.ok) {
          const status = await response.json()
          setScanStatus(status)
          setScanProgress(status.progress || 0)
          
          if (!status.is_running) {
            clearInterval(interval)
            setIsScanning(false)
            
            if (status.results) {
              if (status.results.status === 'success') {
                toast({
                  title: "Scan Complete",
                  description: "Security scan completed successfully - results updated",
                  variant: "success"
                })
                // Refresh the dashboard data
                refetch()
              } else {
                toast({
                  title: "Scan Failed",
                  description: status.results.message || "Scan completed with errors",
                  variant: "destructive"
                })
              }
            }
          }
        }
      } catch (error) {
        console.error('Error polling scan status:', error)
        clearInterval(interval)
        setIsScanning(false)
      }
    }, 1000)
  }

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      setSelectedDevices(devices.map(device => device._id))
    } else {
      setSelectedDevices([])
    }
  }

  const handleDeviceSelect = (deviceId: string, checked: boolean) => {
    if (checked) {
      setSelectedDevices([...selectedDevices, deviceId])
    } else {
      setSelectedDevices(selectedDevices.filter(id => id !== deviceId))
    }
  }

  useEffect(() => {
    if (isScanModalOpen) {
      fetchDevices()
    }
  }, [isScanModalOpen])

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="flex items-center space-x-2">
          <Loader2 className="h-6 w-6 animate-spin" />
          <span>Loading security data...</span>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <AlertTriangle className="h-12 w-12 text-destructive mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Failed to load security data</h3>
          <p className="text-muted-foreground mb-4">{error}</p>
          <button 
            onClick={() => window.location.reload()} 
            className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
          >
            Retry
          </button>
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
            <h1 className="text-2xl lg:text-3xl font-bold tracking-tight">Security Center</h1>
            <p className="text-sm text-muted-foreground">
              Monitor and manage security threats and incidents.
            </p>
          </div>
          <div className="flex items-center space-x-2">
            <Button variant="outline" size="sm">
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh
            </Button>
            <Button variant="outline" size="sm">
              <Download className="h-4 w-4 mr-2" />
              Export
            </Button>
            <Dialog open={isScanModalOpen} onOpenChange={setIsScanModalOpen}>
              <DialogTrigger asChild>
                <Button size="sm" disabled={isScanning}>
                  {isScanning ? (
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  ) : (
                    <Shield className="h-4 w-4 mr-2" />
                  )}
                  {isScanning ? "Scanning..." : "Run Scan"}
                </Button>
              </DialogTrigger>
              <DialogContent className="sm:max-w-[600px]">
                <DialogHeader>
                  <DialogTitle className="flex items-center space-x-2">
                    <Shield className="h-5 w-5" />
                    <span>Select Devices to Scan</span>
                  </DialogTitle>
                </DialogHeader>
                <div className="space-y-4 py-4">
                  {devices.length === 0 ? (
                    <div className="text-center py-8">
                      <Monitor className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
                      <h3 className="text-lg font-semibold mb-2">No devices available</h3>
                      <p className="text-muted-foreground mb-4">
                        Please add devices in Device Management before running a scan.
                      </p>
                    </div>
                  ) : (
                    <>
                      <div className="flex items-center space-x-2">
                        <Checkbox
                          id="select-all"
                          checked={selectedDevices.length === devices.length}
                          onCheckedChange={handleSelectAll}
                        />
                        <label htmlFor="select-all" className="text-sm font-medium">
                          Select All Devices
                        </label>
                      </div>
                      <div className="space-y-2 max-h-64 overflow-y-auto">
                        {devices.map((device) => (
                          <div
                            key={device._id}
                            className="flex items-center space-x-3 p-3 rounded-lg border border-border hover:bg-muted/50"
                          >
                            <Checkbox
                              id={device._id}
                              checked={selectedDevices.includes(device._id)}
                              onCheckedChange={(checked) => handleDeviceSelect(device._id, checked as boolean)}
                            />
                            <div className="flex-1 min-w-0">
                              <div className="flex items-center space-x-2">
                                <span className="text-sm font-medium">{device.name}</span>
                                {device.status === "online" ? (
                                  <Wifi className="h-4 w-4 text-green-500" />
                                ) : (
                                  <WifiOff className="h-4 w-4 text-gray-400" />
                                )}
                                <Badge variant={device.status === "online" ? "default" : "secondary"}>
                                  {device.status}
                                </Badge>
                              </div>
                              <div className="text-sm text-muted-foreground">
                                {device.ip} • {device.os}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </>
                  )}
                </div>
                <div className="flex justify-end space-x-2">
                  <Button variant="outline" onClick={() => setIsScanModalOpen(false)}>
                    Cancel
                  </Button>
                  <Button 
                    onClick={startScan} 
                    disabled={selectedDevices.length === 0 || devices.length === 0}
                  >
                    <Play className="h-4 w-4 mr-2" />
                    Start Scan ({selectedDevices.length} devices)
                  </Button>
                </div>
              </DialogContent>
            </Dialog>
          </div>
        </div>
      </motion.div>

      {/* Scan Progress */}
      {isScanning && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <Card className="border-blue-200 bg-blue-50">
            <CardContent className="pt-6">
              <div className="flex items-center space-x-4">
                <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
                <div className="flex-1">
                  <h3 className="text-sm font-medium text-blue-900">Scanning in Progress</h3>
                  <p className="text-sm text-blue-700">
                    {scanStatus?.current_device ? `Scanning ${scanStatus.current_device}...` : "Initializing scan..."}
                  </p>
                  <div className="mt-2">
                    <Progress value={scanProgress} className="h-2" />
                    <p className="text-xs text-blue-600 mt-1">
                      {scanStatus?.devices_scanned || 0} of {scanStatus?.total_devices || 0} devices completed ({scanProgress}%)
                    </p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Security Stats */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
        className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6"
      >
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <AlertTriangle className="h-4 w-4 text-red-500" />
              <div>
                <p className="text-2xl font-bold">{securityLogs.filter(l => l.severity === 'high').length}</p>
                <p className="text-xs text-muted-foreground">High Threats</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <Shield className="h-4 w-4 text-yellow-500" />
              <div>
                <p className="text-2xl font-bold">{securityLogs.filter(l => l.severity === 'medium').length}</p>
                <p className="text-xs text-muted-foreground">Medium Threats</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <XCircle className="h-4 w-4 text-red-500" />
              <div>
                <p className="text-2xl font-bold">{securityLogs.filter(l => l.status === 'blocked').length}</p>
                <p className="text-xs text-muted-foreground">Blocked</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <CheckCircle className="h-4 w-4 text-green-500" />
              <div>
                <p className="text-2xl font-bold">{securityLogs.filter(l => l.status === 'allowed').length}</p>
                <p className="text-xs text-muted-foreground">Allowed</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Filters */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
      >
        <Card>
          <CardContent className="pt-6">
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Search security events..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-9"
                />
              </div>
              <div className="flex gap-2">
                <Button
                  variant={selectedThreat === "all" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedThreat("all")}
                >
                  All Threats
                </Button>
                <Button
                  variant={selectedThreat === "high" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedThreat("high")}
                >
                  High
                </Button>
                <Button
                  variant={selectedThreat === "medium" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedThreat("medium")}
                >
                  Medium
                </Button>
                <Button
                  variant={selectedThreat === "low" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedThreat("low")}
                >
                  Low
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Security Events */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.3 }}
        className="flex-1 min-h-0"
      >
        <Card className="h-full flex flex-col">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center space-x-2 text-base">
              <Shield className="h-4 w-4" />
              <span>Security Events</span>
            </CardTitle>
          </CardHeader>
          <CardContent className="flex-1 pt-0 overflow-auto">
            <div className="space-y-3">
              {filteredLogs.map((log, index) => (
                <motion.div
                  key={log._id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.3, delay: index * 0.05 }}
                  className="flex items-center space-x-4 p-4 rounded-lg border border-border hover:bg-muted/50 transition-colors cursor-pointer"
                  onClick={() => handleLogClick(log)}
                >
                  <div className="flex-shrink-0">
                    {getThreatIcon(log.severity)}
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center space-x-2 mb-1">
                      <div className="flex items-center space-x-1">
                        <UserCheck className="h-3 w-3 text-muted-foreground" />
                        <p className="text-sm font-medium truncate">
                          {log.user}
                        </p>
                      </div>
                      <Badge variant={getThreatVariant(log.severity)} className="text-xs">
                        {log.severity}
                      </Badge>
                      <Badge variant={getStatusVariant(log.status)} className="text-xs">
                        {log.status}
                      </Badge>
                    </div>
                    <div className="flex items-center space-x-4 text-sm text-muted-foreground">
                      <div className="flex items-center space-x-1">
                        <Key className="h-3 w-3" />
                        <span>{log.activity}</span>
                      </div>
                      <div className="flex items-center space-x-1">
                        <Clock className="h-3 w-3" />
                        <span>{new Date(log.timestamp).toLocaleString()}</span>
                      </div>
                    </div>
                    <p className="text-sm text-muted-foreground mt-1">
                      Resource: {log.resource}
                    </p>
                  </div>
                  
                  <div className="flex items-center space-x-2">
                    <Button 
                      variant="ghost" 
                      size="sm"
                      onClick={(e) => {
                        e.stopPropagation()
                        handleLogClick(log)
                      }}
                    >
                      <Eye className="h-4 w-4" />
                    </Button>
                    <Button variant="ghost" size="sm">
                      <Lock className="h-4 w-4" />
                    </Button>
                  </div>
                </motion.div>
              ))}
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Log Details Dialog */}
      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="max-w-4xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center space-x-2">
              <Shield className="h-5 w-5" />
              <span>Security Event Details</span>
            </DialogTitle>
          </DialogHeader>
          
          {selectedLog && (
            <div className="space-y-6">
              {/* Header Info */}
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  {getThreatIcon(selectedLog.severity)}
                  <div>
                    <h3 className="text-lg font-semibold">{selectedLog.activity}</h3>
                    <p className="text-sm text-muted-foreground">Event ID: {selectedLog._id}</p>
                  </div>
                </div>
                <div className="flex space-x-2">
                  <Badge variant={getThreatVariant(selectedLog.severity)} className="text-sm">
                    {selectedLog.severity.toUpperCase()}
                  </Badge>
                  <Badge variant={getStatusVariant(selectedLog.status)} className="text-sm">
                    {selectedLog.status.toUpperCase()}
                  </Badge>
                </div>
              </div>

              {/* Basic Information */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-medium flex items-center space-x-2">
                      <User className="h-4 w-4" />
                      <span>User Information</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="flex items-center space-x-2">
                      <User className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">User</p>
                        <p className="text-sm text-muted-foreground">{selectedLog.user}</p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Activity className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Activity</p>
                        <p className="text-sm text-muted-foreground">{selectedLog.activity}</p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Server className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Source</p>
                        <p className="text-sm text-muted-foreground">{selectedLog.feed}</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-medium flex items-center space-x-2">
                      <Calendar className="h-4 w-4" />
                      <span>Event Details</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="flex items-center space-x-2">
                      <Clock className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Timestamp</p>
                        <p className="text-sm text-muted-foreground">{formatTimestamp(selectedLog.timestamp)}</p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Shield className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Severity</p>
                        <p className="text-sm text-muted-foreground capitalize">{selectedLog.severity}</p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      <CheckCircle className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Status</p>
                        <p className="text-sm text-muted-foreground capitalize">{selectedLog.status}</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>

              {/* Resource Information */}
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium flex items-center space-x-2">
                    <FileText className="h-4 w-4" />
                    <span>Resource Details</span>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="bg-muted/50 rounded-lg p-4">
                    <pre className="text-sm text-muted-foreground whitespace-pre-wrap break-words">
                      {selectedLog.resource}
                    </pre>
                  </div>
                </CardContent>
              </Card>

              {/* Raw Data (if available) */}
              {selectedLog.raw && (
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-medium flex items-center space-x-2">
                      <FileText className="h-4 w-4" />
                      <span>Raw Event Data</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="bg-muted/50 rounded-lg p-4">
                      <pre className="text-sm text-muted-foreground whitespace-pre-wrap break-words">
                        {typeof selectedLog.raw === 'string' ? selectedLog.raw : JSON.stringify(selectedLog.raw, null, 2)}
                      </pre>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Additional Fields */}
              {(selectedLog.website || selectedLog.window_title || selectedLog.files?.length) && (
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-medium flex items-center space-x-2">
                      <Activity className="h-4 w-4" />
                      <span>Additional Information</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {selectedLog.website && (
                      <div>
                        <p className="text-sm font-medium">Website</p>
                        <p className="text-sm text-muted-foreground">{selectedLog.website}</p>
                      </div>
                    )}
                    {selectedLog.window_title && (
                      <div>
                        <p className="text-sm font-medium">Window Title</p>
                        <p className="text-sm text-muted-foreground">{selectedLog.window_title}</p>
                      </div>
                    )}
                    {selectedLog.files && selectedLog.files.length > 0 && (
                      <div>
                        <p className="text-sm font-medium">Files</p>
                        <div className="space-y-1">
                          {selectedLog.files.map((file, index) => (
                            <p key={index} className="text-sm text-muted-foreground">{file}</p>
                          ))}
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              )}

              {/* Action Buttons */}
              <div className="flex justify-end space-x-2 pt-4 border-t">
                <Button variant="outline" onClick={() => setIsDialogOpen(false)}>
                  <X className="h-4 w-4 mr-2" />
                  Close
                </Button>
                <Button variant="outline">
                  <Lock className="h-4 w-4 mr-2" />
                  Mark as Resolved
                </Button>
                <Button>
                  <Download className="h-4 w-4 mr-2" />
                  Export Details
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}
