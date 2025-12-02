import { motion } from "framer-motion"
import { useNavigate } from "react-router-dom"
import { formatRelativeTime } from "@/lib/utils"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { MoreHorizontal, Eye, Shield, AlertTriangle } from "lucide-react"

interface Activity {
  _id: string
  user: string
  activity: string
  resource: string
  timestamp: string
  severity: "high" | "medium" | "low"
  status: "blocked" | "allowed" | "pending"
}

interface ActivityTableProps {
  activities: Activity[]
}

export function ActivityTable({ activities }: ActivityTableProps) {
  const navigate = useNavigate()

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

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.3 }}
    >
      <Card className="h-full flex flex-col">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-base">Recent Activity</CardTitle>
            <Button variant="outline" size="sm" onClick={() => navigate("/logs")}>
              View All
            </Button>
          </div>
        </CardHeader>
        <CardContent className="flex-1 pt-0 overflow-auto">
          <div id="activity-table" className="space-y-3">
            {activities.map((activity, index) => (
              <motion.div
                key={activity._id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.3, delay: index * 0.1 }}
                className="flex items-center space-x-4 p-4 rounded-lg hover:bg-muted/50 transition-colors"
              >
                <div className="flex-shrink-0">
                  {getSeverityIcon(activity.severity)}
                </div>
                
                <div className="flex-1 min-w-0">
                  <div className="flex items-center space-x-2">
                    <p className="text-sm font-medium truncate">
                      {activity.user}
                    </p>
                    <Badge variant={getSeverityVariant(activity.severity)} className="text-xs">
                      {activity.severity}
                    </Badge>
                    <Badge variant={getStatusVariant(activity.status)} className="text-xs">
                      {activity.status}
                    </Badge>
                  </div>
                  <p className="text-sm text-muted-foreground">
                    {activity.activity} • {activity.resource}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {formatRelativeTime(activity.timestamp)}
                  </p>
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
  )
}
