import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Filter,
  Info,
  User,
  XCircle,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { format, formatDistanceToNow } from 'date-fns'

export interface ActivityItem {
  id: string
  type: 'info' | 'success' | 'warning' | 'error'
  title: string
  description: string
  timestamp: Date | string
  user?: string
  metadata?: Record<string, any>
  action?: {
    label: string
    onClick: () => void
  }
}

interface ActivityFeedProps {
  items: ActivityItem[]
  maxHeight?: string
  showFilters?: boolean
  onItemClick?: (item: ActivityItem) => void
  enableRealtime?: boolean
}

const iconMap = {
  info: Info,
  success: CheckCircle2,
  warning: AlertTriangle,
  error: XCircle,
}

const colorMap = {
  info: {
    bg: 'bg-blue-50 dark:bg-blue-950',
    text: 'text-blue-600 dark:text-blue-400',
    border: 'border-blue-200 dark:border-blue-800',
    badge: 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300',
  },
  success: {
    bg: 'bg-green-50 dark:bg-green-950',
    text: 'text-green-600 dark:text-green-400',
    border: 'border-green-200 dark:border-green-800',
    badge: 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300',
  },
  warning: {
    bg: 'bg-yellow-50 dark:bg-yellow-950',
    text: 'text-yellow-600 dark:text-yellow-400',
    border: 'border-yellow-200 dark:border-yellow-800',
    badge: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300',
  },
  error: {
    bg: 'bg-red-50 dark:bg-red-950',
    text: 'text-red-600 dark:text-red-400',
    border: 'border-red-200 dark:border-red-800',
    badge: 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300',
  },
}

export function ActivityFeed({
  items,
  maxHeight = '600px',
  showFilters = true,
  onItemClick,
  enableRealtime = false,
}: ActivityFeedProps) {
  const [filterType, setFilterType] = useState<ActivityItem['type'] | 'all'>('all')

  const filteredItems = items.filter((item) =>
    filterType === 'all' ? true : item.type === filterType
  )

  const filters = [
    { type: 'all' as const, label: 'All', count: items.length },
    {
      type: 'error' as const,
      label: 'Errors',
      count: items.filter((i) => i.type === 'error').length,
    },
    {
      type: 'warning' as const,
      label: 'Warnings',
      count: items.filter((i) => i.type === 'warning').length,
    },
    {
      type: 'success' as const,
      label: 'Success',
      count: items.filter((i) => i.type === 'success').length,
    },
    {
      type: 'info' as const,
      label: 'Info',
      count: items.filter((i) => i.type === 'info').length,
    },
  ]

  return (
    <Card className="overflow-hidden">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-primary" />
            <CardTitle>Activity Feed</CardTitle>
            {enableRealtime && (
              <div className="flex items-center gap-2">
                <div className="h-2 w-2 rounded-full bg-green-500 animate-pulse" />
                <span className="text-xs text-muted-foreground">Live</span>
              </div>
            )}
          </div>
        </div>

        {showFilters && (
          <div className="flex flex-wrap gap-2 mt-4">
            {filters.map((filter) => (
              <Button
                key={filter.type}
                variant={filterType === filter.type ? 'default' : 'outline'}
                size="sm"
                onClick={() => setFilterType(filter.type)}
                className="gap-2"
              >
                <Filter className="h-3 w-3" />
                {filter.label}
                <Badge
                  variant="secondary"
                  className="ml-1 h-5 w-5 rounded-full p-0 flex items-center justify-center"
                >
                  {filter.count}
                </Badge>
              </Button>
            ))}
          </div>
        )}
      </CardHeader>

      <CardContent className="p-0">
        <ScrollArea style={{ height: maxHeight }}>
          <div className="p-6 space-y-4">
            <AnimatePresence mode="popLayout">
              {filteredItems.length > 0 ? (
                filteredItems.map((item, index) => {
                  const Icon = iconMap[item.type]
                  const colors = colorMap[item.type]

                  return (
                    <motion.div
                      key={item.id}
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, scale: 0.95 }}
                      transition={{ duration: 0.2, delay: index * 0.05 }}
                      layout
                    >
                      <div
                        className={cn(
                          'relative p-4 rounded-lg border-l-4',
                          'hover:shadow-md transition-all duration-200',
                          'bg-card',
                          colors.border,
                          onItemClick && 'cursor-pointer'
                        )}
                        onClick={() => onItemClick?.(item)}
                      >
                        <div className="flex items-start gap-3">
                          {/* Icon */}
                          <div
                            className={cn(
                              'flex-shrink-0 rounded-lg p-2',
                              colors.bg
                            )}
                          >
                            <Icon className={cn('h-4 w-4', colors.text)} />
                          </div>

                          {/* Content */}
                          <div className="flex-1 min-w-0">
                            <div className="flex items-start justify-between gap-2">
                              <div className="flex-1">
                                <h4 className="font-medium text-sm mb-1">
                                  {item.title}
                                </h4>
                                <p className="text-sm text-muted-foreground line-clamp-2">
                                  {item.description}
                                </p>
                              </div>
                              <Badge className={cn('flex-shrink-0', colors.badge)}>
                                {item.type}
                              </Badge>
                            </div>

                            {/* Metadata */}
                            <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                              <div className="flex items-center gap-1">
                                <Clock className="h-3 w-3" />
                                <span>
                                  {formatDistanceToNow(new Date(item.timestamp), {
                                    addSuffix: true,
                                  })}
                                </span>
                              </div>
                              {item.user && (
                                <div className="flex items-center gap-1">
                                  <User className="h-3 w-3" />
                                  <span>{item.user}</span>
                                </div>
                              )}
                              {item.metadata && Object.entries(item.metadata).map(([key, value]) => (
                                <div key={key} className="flex items-center gap-1">
                                  <span className="font-medium">{key}:</span>
                                  <span>{String(value)}</span>
                                </div>
                              ))}
                            </div>

                            {/* Action */}
                            {item.action && (
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={(e) => {
                                  e.stopPropagation()
                                  item.action?.onClick()
                                }}
                                className="mt-2"
                              >
                                {item.action.label}
                              </Button>
                            )}
                          </div>
                        </div>

                        {/* Timestamp tooltip on hover */}
                        <div className="sr-only">
                          {format(new Date(item.timestamp), 'PPpp')}
                        </div>
                      </div>
                    </motion.div>
                  )
                })
              ) : (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-center py-12 text-muted-foreground"
                >
                  <Activity className="h-12 w-12 mx-auto mb-3 opacity-20" />
                  <p className="font-medium">No activities found</p>
                  <p className="text-sm">
                    {filterType !== 'all'
                      ? `No ${filterType} activities to display`
                      : 'Activity feed is empty'}
                  </p>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </ScrollArea>
      </CardContent>
    </Card>
  )
}

// Compact activity feed for sidebars
export function CompactActivityFeed({
  items,
  maxItems = 5,
}: {
  items: ActivityItem[]
  maxItems?: number
}) {
  const recentItems = items.slice(0, maxItems)

  return (
    <div className="space-y-2">
      {recentItems.map((item) => {
        const Icon = iconMap[item.type]
        const colors = colorMap[item.type]

        return (
          <div
            key={item.id}
            className={cn(
              'flex items-start gap-3 p-3 rounded-lg border',
              'hover:shadow-sm transition-all duration-200',
              colors.border
            )}
          >
            <div className={cn('rounded-full p-1.5', colors.bg)}>
              <Icon className={cn('h-3 w-3', colors.text)} />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate">{item.title}</p>
              <p className="text-xs text-muted-foreground">
                {formatDistanceToNow(new Date(item.timestamp), {
                  addSuffix: true,
                })}
              </p>
            </div>
          </div>
        )
      })}
    </div>
  )
}
