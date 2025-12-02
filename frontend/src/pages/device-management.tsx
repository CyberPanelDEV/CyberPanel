import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { 
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { 
  Plus, 
  Edit, 
  Trash2, 
  Monitor, 
  Wifi, 
  WifiOff,
  Loader2,
  AlertTriangle,
  CheckCircle,
  XCircle
} from "lucide-react"
import { useToast } from "@/hooks/use-toast"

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

export function DeviceManagement() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [editingDevice, setEditingDevice] = useState<Device | null>(null)
  const [newDevice, setNewDevice] = useState({
    name: "",
    ip: "",
    os: "",
    description: ""
  })
  const { toast } = useToast()

  const fetchDevices = async (showErrorToast = true) => {
    try {
      const token = localStorage.getItem('session_id')
      const response = await fetch('/api/devices/list', {
        headers: {
          'Authorization': `Bearer ${token}`,
        }
      })
      if (response.ok) {
        const data = await response.json()
        setDevices(data.devices || [])
        return true
      } else {
        throw new Error('Failed to fetch devices')
      }
    } catch (error) {
      console.error('Error fetching devices:', error)
      if (showErrorToast) {
        toast({
          title: "Error",
          description: "Failed to fetch devices",
          variant: "destructive"
        })
      }
      return false
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDevices()
  }, [])

  const handleAddDevice = async () => {
    if (!newDevice.name || !newDevice.ip) {
      toast({
        title: "Error",
        description: "Name and IP are required",
        variant: "destructive"
      })
      return
    }

    try {
      const token = localStorage.getItem('session_id')
      const response = await fetch('/api/devices/register', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify(newDevice),
      })

      if (response.ok) {
        const data = await response.json()

        // Show success message with certificate info
        const certificate = data.certificate
        let description = "Device registered successfully with certificate"

        if (certificate && certificate.serial_number) {
          const serialNumber = String(certificate.serial_number)
          const serialPreview = serialNumber.length > 16
            ? serialNumber.substring(0, 16) + '...'
            : serialNumber
          description = `Device registered with certificate (Serial: ${serialPreview})`
        }

        toast({
          title: "Success",
          description: description,
        })

        // Log certificate paths for admin reference
        if (certificate?.paths) {
          console.log('Certificate files generated:')
          console.log('  Certificate:', certificate.paths.cert)
          console.log('  Private Key:', certificate.paths.key)
          console.log('  Bundle:', certificate.paths.bundle)
          console.log('  Valid Until:', certificate.valid_until)
        }

        // Reset form and close modal
        setNewDevice({ name: "", ip: "", os: "", description: "" })
        setIsAddModalOpen(false)

        // Refresh device list (suppress error toast since we already succeeded)
        await fetchDevices(false)
      } else {
        const error = await response.json()
        throw new Error(error.error || 'Failed to add device')
      }
    } catch (error) {
      console.error('Error adding device:', error)
      toast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to add device",
        variant: "destructive"
      })
    }
  }

  const handleDeleteDevice = async (deviceId: string, deviceName: string) => {
    if (!confirm(`Are you sure you want to delete device "${deviceName}"?`)) {
      return
    }

    try {
      const token = localStorage.getItem('session_id')
      const response = await fetch(`/api/devices/${deviceId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`,
        }
      })

      if (response.ok) {
        const data = await response.json()
        const message = data.message || "Device deleted successfully"

        toast({
          title: "Success",
          description: message,
        })

        // Refresh device list
        await fetchDevices(false)
      } else {
        const error = await response.json()
        throw new Error(error.error || 'Failed to delete device')
      }
    } catch (error) {
      console.error('Error deleting device:', error)
      toast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to delete device",
        variant: "destructive"
      })
    }
  }

  const getStatusIcon = (status: string) => {
    return status === "online" ? (
      <Wifi className="h-4 w-4 text-green-500" />
    ) : (
      <WifiOff className="h-4 w-4 text-gray-400" />
    )
  }

  const getStatusBadge = (status: string) => {
    return status === "online" ? (
      <Badge variant="default" className="bg-green-100 text-green-800">
        Online
      </Badge>
    ) : (
      <Badge variant="secondary">
        Offline
      </Badge>
    )
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="flex items-center space-x-2">
          <Loader2 className="h-6 w-6 animate-spin" />
          <span>Loading devices...</span>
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
            <h1 className="text-2xl lg:text-3xl font-bold tracking-tight">Device Management</h1>
            <p className="text-sm text-muted-foreground">
              Manage and monitor registered devices in your network.
            </p>
          </div>
          <Dialog open={isAddModalOpen} onOpenChange={setIsAddModalOpen}>
            <DialogTrigger asChild>
              <Button>
                <Plus className="h-4 w-4 mr-2" />
                Add Device
              </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-[425px]">
              <DialogHeader>
                <DialogTitle>Add New Device</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 py-4">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Device Name *</label>
                  <Input
                    placeholder="Enter device name"
                    value={newDevice.name}
                    onChange={(e) => setNewDevice({ ...newDevice, name: e.target.value })}
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">IP Address *</label>
                  <Input
                    placeholder="Enter IP address"
                    value={newDevice.ip}
                    onChange={(e) => setNewDevice({ ...newDevice, ip: e.target.value })}
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Operating System</label>
                  <Input
                    placeholder="Enter OS (optional)"
                    value={newDevice.os}
                    onChange={(e) => setNewDevice({ ...newDevice, os: e.target.value })}
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Description</label>
                  <Input
                    placeholder="Enter description (optional)"
                    value={newDevice.description}
                    onChange={(e) => setNewDevice({ ...newDevice, description: e.target.value })}
                  />
                </div>
              </div>
              <div className="flex justify-end space-x-2">
                <Button variant="outline" onClick={() => setIsAddModalOpen(false)}>
                  Cancel
                </Button>
                <Button onClick={handleAddDevice}>
                  Add Device
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        </div>
      </motion.div>

      {/* Devices Table */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
      >
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <Monitor className="h-5 w-5" />
              <span>Registered Devices ({devices.length})</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {devices.length === 0 ? (
              <div className="text-center py-8">
                <Monitor className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
                <h3 className="text-lg font-semibold mb-2">No devices registered</h3>
                <p className="text-muted-foreground mb-4">
                  Add your first device to start monitoring your network.
                </p>
                <Button onClick={() => setIsAddModalOpen(true)}>
                  <Plus className="h-4 w-4 mr-2" />
                  Add Device
                </Button>
              </div>
            ) : (
              <div className="space-y-4">
                {devices.map((device, index) => (
                  <motion.div
                    key={device._id}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.3, delay: index * 0.05 }}
                    className="flex items-center space-x-4 p-4 rounded-lg border border-border hover:bg-muted/50 transition-colors"
                  >
                    <div className="flex-shrink-0">
                      {getStatusIcon(device.status)}
                    </div>
                    
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-2 mb-1">
                        <h3 className="text-sm font-medium truncate">{device.name}</h3>
                        {getStatusBadge(device.status)}
                      </div>
                      <div className="flex items-center space-x-4 text-sm text-muted-foreground">
                        <div className="flex items-center space-x-1">
                          <span className="font-medium">IP:</span>
                          <span>{device.ip}</span>
                        </div>
                        <div className="flex items-center space-x-1">
                          <span className="font-medium">OS:</span>
                          <span>{device.os || "Unknown"}</span>
                        </div>
                        <div className="flex items-center space-x-1">
                          <span className="font-medium">Last Seen:</span>
                          <span>{new Date(device.last_seen).toLocaleString()}</span>
                        </div>
                      </div>
                      {device.description && (
                        <p className="text-sm text-muted-foreground mt-1">
                          {device.description}
                        </p>
                      )}
                    </div>
                    
                    <div className="flex items-center space-x-2">
                      <Button 
                        variant="ghost" 
                        size="sm"
                        onClick={() => {
                          setEditingDevice(device)
                          setIsEditModalOpen(true)
                        }}
                      >
                        <Edit className="h-4 w-4" />
                      </Button>
                      <Button 
                        variant="ghost" 
                        size="sm"
                        onClick={() => handleDeleteDevice(device._id, device.name)}
                        className="text-red-600 hover:text-red-700 hover:bg-red-50"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </motion.div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </motion.div>
    </div>
  )
}
