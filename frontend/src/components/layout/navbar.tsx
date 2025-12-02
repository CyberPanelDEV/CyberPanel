import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { useNavigate } from "react-router-dom"
import { Menu, Search, Moon, Sun, User, Shield, Home, Monitor } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { useTheme } from "@/hooks/use-theme"
import { useAuth } from "@/contexts/auth-context"
import { NotificationDropdown } from "./notification-dropdown"

interface NavbarProps {
  onMenuClick: () => void
}

export function Navbar({ onMenuClick }: NavbarProps) {
  const navigate = useNavigate()
  const [isProfileOpen, setIsProfileOpen] = useState(false)
  const { theme, toggleTheme } = useTheme()
  const { user, logout } = useAuth()

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="flex w-full items-center justify-between px-4 lg:px-6">
        {/* Left side */}
        <div className="flex items-center space-x-4">
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            onClick={onMenuClick}
          >
            <Menu className="h-5 w-5" />
          </Button>

          {/* Search */}
          <div className="hidden md:flex items-center space-x-2">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                type="text"
                placeholder="Search..."
                className="h-9 w-64 rounded-md border border-input bg-background px-3 pl-9 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2"
              />
            </div>
          </div>
        </div>

        {/* Right side */}
        <div className="flex items-center space-x-4">
          {/* Home button */}
          <Button
            variant="ghost"
            size="icon"
            onClick={() => navigate("/")}
            className="h-9 w-9"
            title="Go to Dashboard"
          >
            <Home className="h-4 w-4" />
          </Button>

          {/* Theme toggle */}
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            className="h-9 w-9"
          >
            {theme === "dark" ? (
              <Sun className="h-4 w-4" />
            ) : (
              <Moon className="h-4 w-4" />
            )}
          </Button>

          {/* Notifications */}
          <NotificationDropdown />

          {/* Profile dropdown */}
          <DropdownMenu open={isProfileOpen} onOpenChange={setIsProfileOpen}>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" className="relative h-9 w-auto px-2">
                <div className="flex items-center space-x-2">
                  <Avatar className="h-8 w-8">
                    <AvatarImage src="/api/placeholder/32/32" alt="User" />
                    <AvatarFallback>{user?.username?.substring(0, 2).toUpperCase() || 'U'}</AvatarFallback>
                  </Avatar>
                  <div className="hidden md:block text-left">
                    <div className="text-sm font-medium">{user?.username || 'User'}</div>
                    <div className="text-xs text-muted-foreground">{user?.role === 'admin' ? 'Administrator' : 'User'}</div>
                  </div>
                </div>
              </Button>
            </DropdownMenuTrigger>
            <AnimatePresence>
              {isProfileOpen && (
                <DropdownMenuContent
                  align="end"
                  className="w-64 p-0"
                  asChild
                >
                  <motion.div
                    initial={{ opacity: 0, scale: 0.95, y: -10 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.95, y: -10 }}
                    transition={{ duration: 0.15 }}
                  >
                    <div className="bg-popover border border-border rounded-lg shadow-lg">
                      {/* Profile header */}
                      <div className="p-4 border-b border-border">
                        <div className="flex items-center space-x-3">
                          <Avatar className="h-10 w-10">
                            <AvatarImage src="/api/placeholder/40/40" alt="User" />
                            <AvatarFallback>{user?.username?.substring(0, 2).toUpperCase() || 'U'}</AvatarFallback>
                          </Avatar>
                          <div className="flex-1">
                            <div className="text-sm font-medium">{user?.username || 'User'}</div>
                            <div className="text-xs text-muted-foreground">{user?.username}@company.com</div>
                          </div>
                        </div>
                        {user?.role === "admin" && (
                          <Button
                            variant="ghost"
                            size="sm"
                            className="w-full mt-3 text-blue-600 hover:text-blue-700 hover:bg-blue-50 dark:hover:bg-blue-950"
                            onClick={() => {
                              navigate("/profiles")
                              setIsProfileOpen(false)
                            }}
                          >
                            See all profiles
                          </Button>
                        )}
                      </div>

                      {/* Menu items */}
                      <div className="py-1">
                        {user?.role === "admin" && (
                          <>
                            <DropdownMenuItem
                              className="px-4 py-2"
                              onClick={() => {
                                navigate("/admin/users")
                                setIsProfileOpen(false)
                              }}
                            >
                              <div className="flex items-center space-x-3">
                                <Shield className="h-4 w-4" />
                                <span>Admin Panel</span>
                              </div>
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              className="px-4 py-2"
                              onClick={() => {
                                navigate("/admin/devices")
                                setIsProfileOpen(false)
                              }}
                            >
                              <div className="flex items-center space-x-3">
                                <Monitor className="h-4 w-4" />
                                <span>Device Management</span>
                              </div>
                            </DropdownMenuItem>
                          </>
                        )}
                        {user?.role === "admin" && (
                          <DropdownMenuItem
                            className="px-4 py-2"
                            onClick={() => {
                              navigate("/profiles")
                              setIsProfileOpen(false)
                            }}
                          >
                            <div className="flex items-center space-x-3">
                              <User className="h-4 w-4" />
                              <span>View Profiles</span>
                            </div>
                          </DropdownMenuItem>
                        )}
                      </div>

                      <DropdownMenuSeparator />

                      <div className="py-1">
                        <DropdownMenuItem 
                          className="px-4 py-2 text-red-600 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-950"
                          onClick={logout}
                        >
                          <div className="flex items-center space-x-3">
                            <div className="h-4 w-4" />
                            <span>Log out</span>
                          </div>
                        </DropdownMenuItem>
                      </div>
                    </div>
                  </motion.div>
                </DropdownMenuContent>
              )}
            </AnimatePresence>
          </DropdownMenu>
        </div>
      </div>
    </header>
  )
}
