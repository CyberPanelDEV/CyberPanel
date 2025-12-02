import { useState } from "react"
import { motion } from "framer-motion"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { 
  Search, 
  Filter, 
  Download, 
  MoreHorizontal,
  Eye,
  Shield,
  AlertTriangle,
  Clock,
  User,
  FileText,
  Loader2
} from "lucide-react"
import { formatDateTime } from "@/lib/utils"
import { useLogs } from "@/hooks/use-api"
import type { LogEntry } from "@/lib/api"

export function Activity() {
  const [searchTerm, setSearchTerm] = useState("")
  const [selectedSeverity, setSelectedSeverity] = useState<string>("all")
  const { logs, loading, error } = useLogs()

  const filteredActivities = logs.filter(activity => {
    const matchesSearch = activity.user.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         activity.activity.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         activity.resource.toLowerCase().includes(searchTerm.toLowerCase())
    
    const matchesSeverity = selectedSeverity === "all" || activity.severity === selectedSeverity
    
    return matchesSearch && matchesSeverity
  })

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="flex items-center space-x-2">
          <Loader2 className="h-6 w-6 animate-spin" />
          <span>Loading activity logs...</span>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <AlertTriangle className="h-12 w-12 text-destructive mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Failed to load activity logs</h3>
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

  const getSeverityCardColor = (severity: string) => {
    switch (severity) {
      case "high":
        return "border-red-200 bg-red-50/50 hover:bg-red-50"
      case "medium":
        return "border-orange-200 bg-orange-50/50 hover:bg-orange-50"
      default:
        return "border-green-200 bg-green-50/50 hover:bg-green-50"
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
              Monitor and analyze user activities across your organization.
            </p>
          </div>
          <div className="flex items-center space-x-2">
            <Button variant="outline" size="sm">
              <Download className="h-4 w-4 mr-2" />
              Export
            </Button>
            <Button size="sm">
              <Filter className="h-4 w-4 mr-2" />
              Filter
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
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Search activities..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-9"
                />
              </div>
              <div className="flex gap-2">
                <Button
                  variant={selectedSeverity === "all" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedSeverity("all")}
                >
                  All Severity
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
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Activity Table */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
      >
        <Card>
          <CardHeader>
            <CardTitle>Activity Logs</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {filteredActivities.map((activity, index) => (
                <motion.div
                  key={activity._id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.3, delay: index * 0.05 }}
                  className={`flex items-center space-x-4 p-4 rounded-lg border transition-colors ${getSeverityCardColor(activity.severity)}`}
                >
                  <div className="flex-shrink-0">
                    {getSeverityIcon(activity.severity)}
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center space-x-2 mb-1">
                      <Badge variant={getSeverityVariant(activity.severity)} className="text-xs">
                        {activity.severity}
                      </Badge>
                      <Badge variant={getStatusVariant(activity.status)} className="text-xs">
                        {activity.status}
                      </Badge>
                      <div className="flex items-center space-x-1 text-xs text-muted-foreground">
                        <Clock className="h-3 w-3" />
                        <span>{activity.readable_time || formatDateTime(activity.timestamp)}</span>
                      </div>
                    </div>

                    {/* Display summary if available, otherwise fallback to activity */}
                    {activity.summary ? (
                      <p className="text-sm font-medium">
                        {activity.summary}
                      </p>
                    ) : (
                      <>
                        <div className="flex items-center space-x-2 mb-1">
                          <div className="flex items-center space-x-1">
                            <User className="h-3 w-3 text-muted-foreground" />
                            <p className="text-sm font-medium truncate">
                              {activity.user}
                            </p>
                          </div>
                        </div>
                        <div className="flex items-center space-x-4 text-sm text-muted-foreground">
                          <div className="flex items-center space-x-1">
                            <FileText className="h-3 w-3" />
                            <span>{activity.activity}</span>
                          </div>
                        </div>
                        <p className="text-sm text-muted-foreground mt-1">
                          Resource: {activity.resource}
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
          </CardContent>
        </Card>
      </motion.div>
    </div>
  )
}
