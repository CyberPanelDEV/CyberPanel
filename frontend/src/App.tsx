import { BrowserRouter as Router, Routes, Route } from "react-router-dom"
import { ThemeProvider } from "@/hooks/use-theme"
import { AuthProvider } from "@/contexts/auth-context"
import { ProtectedRoute } from "@/components/protected-route"
import { Navbar } from "@/components/layout/navbar"
import { Toaster } from "@/components/ui/toaster"
import { Login } from "@/pages/login"
import { Dashboard } from "@/pages/dashboard"
import { EnhancedDashboard } from "@/pages/dashboard-enhanced"
import { Activity } from "@/pages/activity"
import { Users } from "@/pages/users"
import { Security } from "@/pages/security"
import { Settings } from "@/pages/settings"
import { Logs } from "@/pages/logs"
import { Profiles } from "@/pages/profiles"
import { AdminUsers } from "@/pages/admin-users"
import { DeviceManagement } from "@/pages/device-management"
import { TestAuth } from "@/pages/test-auth"

function App() {
  return (
    <ThemeProvider defaultTheme="system" storageKey="cyberpanel-theme">
      <AuthProvider>
        <Router>
          <Routes>
            {/* Public Route */}
            <Route path="/login" element={<Login />} />

            {/* Protected Routes */}
            <Route
              path="/*"
              element={
                <ProtectedRoute>
                  <div className="h-screen bg-background flex flex-col overflow-hidden">
                    {/* Navbar at top */}
                    <Navbar />

                    {/* Main Content - full width */}
                    <main className="flex-1 overflow-auto">
                      <div className="w-full">
                        <Routes>
                          {/* Use EnhancedDashboard as default */}
                          <Route path="/" element={<EnhancedDashboard />} />
                          <Route path="/dashboard" element={<Dashboard />} />
                          <Route path="/activity" element={<Activity />} />
                          <Route path="/users" element={<Users />} />
                          <Route path="/security" element={<Security />} />
                          <Route path="/settings" element={<Settings />} />
                          <Route path="/logs" element={<Logs />} />
                          <Route path="/profiles" element={<Profiles />} />
                          <Route path="/admin/users" element={<AdminUsers />} />
                          <Route path="/admin/devices" element={<DeviceManagement />} />
                          <Route path="/test-auth" element={<TestAuth />} />
                        </Routes>
                      </div>
                    </main>
                  </div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </Router>
        <Toaster />
      </AuthProvider>
    </ThemeProvider>
  )
}

export default App
