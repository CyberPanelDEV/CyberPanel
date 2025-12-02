import { motion } from "framer-motion"
import { NavLink } from "react-router-dom"
import { LucideIcon, LayoutDashboard, Activity, FileText, Users, User, Shield, Monitor } from "lucide-react"
import { cn } from "@/lib/utils"
import { NAVIGATION_ITEMS } from "@/lib/constants"
import { useAuth } from "@/contexts/auth-context"

// Icon mapping
const iconMap: Record<string, LucideIcon> = {
  LayoutDashboard,
  Activity,
  FileText,
  Users,
  User,
  Shield,
  Monitor
}

interface SidebarProps {
  isOpen: boolean
  onClose: () => void
}

export function Sidebar({ isOpen, onClose }: SidebarProps) {
  const { user } = useAuth()
  
  // Filter navigation items based on user role
  const filteredNavigationItems = NAVIGATION_ITEMS.filter(item => {
    // For testing, show all items to all users
    return true
  })

  return (
    <>
      {/* Overlay */}
      {isOpen && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar */}
      <motion.aside
        initial={{ x: -280 }}
        animate={{ x: isOpen ? 0 : -280 }}
        transition={{ type: "spring", damping: 25, stiffness: 200 }}
        className={cn(
          "fixed left-0 top-0 z-50 h-full w-70 bg-card border-r border-border shadow-lg lg:relative lg:z-auto lg:translate-x-0",
          "lg:block lg:w-64"
        )}
      >
        <div className="flex h-full flex-col">
          {/* Header */}
          <div className="flex h-16 items-center border-b border-border px-6">
            <div className="flex items-center space-x-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
                <span className="text-sm font-bold text-primary-foreground">C</span>
              </div>
              <span className="text-lg font-semibold">CyberPanel</span>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 space-y-1 p-4">
            {filteredNavigationItems.map((item) => (
              <NavLink
                key={item.href}
                to={item.href}
                className={({ isActive }) =>
                  cn(
                    "group flex items-center rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                    "hover:bg-accent hover:text-accent-foreground",
                    isActive
                      ? "bg-accent text-accent-foreground"
                      : "text-muted-foreground"
                  )
                }
                onClick={() => {
                  // Close sidebar on mobile when navigating
                  if (window.innerWidth < 1024) {
                    onClose()
                  }
                }}
              >
                {({ isActive }) => {
                  const IconComponent = iconMap[item.icon] || LayoutDashboard
                  return (
                    <>
                      <IconComponent
                        className={cn(
                          "mr-3 h-5 w-5 transition-colors",
                          isActive ? "text-accent-foreground" : "text-muted-foreground group-hover:text-accent-foreground"
                        )}
                      />
                      <div className="flex-1">
                        <div>{item.title}</div>
                        <div className="text-xs text-muted-foreground/70">
                          {item.description}
                        </div>
                      </div>
                    </>
                  )
                }}
              </NavLink>
            ))}
          </nav>

          {/* Footer */}
          <div className="border-t border-border p-4">
            <div className="rounded-lg bg-muted/50 p-3">
              <div className="flex items-center space-x-2">
                <div className="h-2 w-2 rounded-full bg-green-500" />
                <span className="text-xs text-muted-foreground">System Online</span>
              </div>
              <div className="mt-1 text-xs text-muted-foreground">
                Last updated: {new Date().toLocaleTimeString()}
              </div>
            </div>
          </div>
        </div>
      </motion.aside>
    </>
  )
}
