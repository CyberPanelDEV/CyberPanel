import { motion } from 'framer-motion'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { LucideIcon } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface MetricData {
  id: string
  title: string
  value: string | number
  change?: number
  changeLabel?: string
  icon: LucideIcon
  description?: string
  trend?: 'up' | 'down' | 'neutral'
  color?: 'blue' | 'green' | 'red' | 'yellow' | 'purple' | 'gray'
  target?: number
  unit?: string
}

interface MetricsDashboardProps {
  metrics: MetricData[]
  columns?: 1 | 2 | 3 | 4
  animated?: boolean
}

const colorClasses = {
  blue: {
    bg: 'bg-blue-50 dark:bg-blue-950',
    text: 'text-blue-600 dark:text-blue-400',
    border: 'border-blue-200 dark:border-blue-800',
    ring: 'ring-blue-500/20',
  },
  green: {
    bg: 'bg-green-50 dark:bg-green-950',
    text: 'text-green-600 dark:text-green-400',
    border: 'border-green-200 dark:border-green-800',
    ring: 'ring-green-500/20',
  },
  red: {
    bg: 'bg-red-50 dark:bg-red-950',
    text: 'text-red-600 dark:text-red-400',
    border: 'border-red-200 dark:border-red-800',
    ring: 'ring-red-500/20',
  },
  yellow: {
    bg: 'bg-yellow-50 dark:bg-yellow-950',
    text: 'text-yellow-600 dark:text-yellow-400',
    border: 'border-yellow-200 dark:border-yellow-800',
    ring: 'ring-yellow-500/20',
  },
  purple: {
    bg: 'bg-purple-50 dark:bg-purple-950',
    text: 'text-purple-600 dark:text-purple-400',
    border: 'border-purple-200 dark:border-purple-800',
    ring: 'ring-purple-500/20',
  },
  gray: {
    bg: 'bg-gray-50 dark:bg-gray-950',
    text: 'text-gray-600 dark:text-gray-400',
    border: 'border-gray-200 dark:border-gray-800',
    ring: 'ring-gray-500/20',
  },
}

export function MetricsDashboard({
  metrics,
  columns = 4,
  animated = true,
}: MetricsDashboardProps) {
  const gridCols = {
    1: 'grid-cols-1',
    2: 'grid-cols-1 md:grid-cols-2',
    3: 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3',
    4: 'grid-cols-1 md:grid-cols-2 lg:grid-cols-4',
  }

  return (
    <div className={cn('grid gap-4', gridCols[columns])}>
      {metrics.map((metric, index) => {
        const colors = colorClasses[metric.color || 'blue']
        const Icon = metric.icon

        const content = (
          <Card
            className={cn(
              'relative overflow-hidden border-2 transition-all duration-300',
              'hover:shadow-lg hover:scale-[1.02]',
              colors.border,
              'ring-2 ring-offset-2',
              colors.ring
            )}
          >
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    {metric.title}
                  </CardTitle>
                  {metric.description && (
                    <CardDescription className="mt-1 text-xs">
                      {metric.description}
                    </CardDescription>
                  )}
                </div>
                <div
                  className={cn(
                    'flex h-12 w-12 items-center justify-center rounded-xl',
                    colors.bg,
                    'shadow-sm'
                  )}
                >
                  <Icon className={cn('h-6 w-6', colors.text)} />
                </div>
              </div>
            </CardHeader>

            <CardContent>
              <div className="flex items-baseline gap-2">
                <div className="text-3xl font-bold tracking-tight">
                  {metric.value}
                </div>
                {metric.unit && (
                  <div className="text-sm text-muted-foreground">
                    {metric.unit}
                  </div>
                )}
              </div>

              {(metric.change !== undefined || metric.changeLabel) && (
                <div className="mt-2 flex items-center gap-2 text-sm">
                  {metric.change !== undefined && (
                    <div
                      className={cn(
                        'flex items-center gap-1 rounded-full px-2 py-0.5 font-medium',
                        metric.trend === 'up'
                          ? 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300'
                          : metric.trend === 'down'
                          ? 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300'
                          : 'bg-gray-100 text-gray-700 dark:bg-gray-900 dark:text-gray-300'
                      )}
                    >
                      <span>{metric.change > 0 ? '+' : ''}{metric.change}%</span>
                    </div>
                  )}
                  {metric.changeLabel && (
                    <span className="text-muted-foreground">
                      {metric.changeLabel}
                    </span>
                  )}
                </div>
              )}

              {metric.target !== undefined && (
                <div className="mt-3">
                  <div className="flex items-center justify-between text-xs text-muted-foreground mb-1">
                    <span>Target</span>
                    <span>{metric.target}%</span>
                  </div>
                  <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                    <div
                      className={cn(
                        'h-full rounded-full transition-all duration-500',
                        colors.text.replace('text-', 'bg-')
                      )}
                      style={{
                        width: `${Math.min(
                          (Number(metric.value) / metric.target) * 100,
                          100
                        )}%`,
                      }}
                    />
                  </div>
                </div>
              )}
            </CardContent>

            {/* Decorative gradient */}
            <div
              className={cn(
                'absolute -right-6 -top-6 h-24 w-24 rounded-full opacity-10',
                colors.bg
              )}
            />
          </Card>
        )

        if (!animated) {
          return <div key={metric.id}>{content}</div>
        }

        return (
          <motion.div
            key={metric.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{
              duration: 0.4,
              delay: index * 0.1,
              ease: 'easeOut',
            }}
          >
            {content}
          </motion.div>
        )
      })}
    </div>
  )
}

// Compact metric card for sidebars or smaller spaces
export function MetricCard({ metric }: { metric: MetricData }) {
  const colors = colorClasses[metric.color || 'blue']
  const Icon = metric.icon

  return (
    <div
      className={cn(
        'flex items-center gap-3 rounded-lg border p-4',
        'hover:shadow-md transition-all duration-200',
        colors.border
      )}
    >
      <div className={cn('rounded-lg p-3', colors.bg)}>
        <Icon className={cn('h-5 w-5', colors.text)} />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-muted-foreground truncate">
          {metric.title}
        </p>
        <p className="text-2xl font-bold tracking-tight">{metric.value}</p>
        {metric.change !== undefined && (
          <p
            className={cn(
              'text-xs font-medium',
              metric.trend === 'up'
                ? 'text-green-600'
                : metric.trend === 'down'
                ? 'text-red-600'
                : 'text-gray-600'
            )}
          >
            {metric.change > 0 ? '+' : ''}
            {metric.change}% {metric.changeLabel}
          </p>
        )}
      </div>
    </div>
  )
}
