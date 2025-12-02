import { useState } from "react"
import { motion } from "framer-motion"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { 
  Settings as SettingsIcon,
  Shield,
  Bell,
  Palette,
  Database,
  Key,
  Globe,
  Save,
  RefreshCw
} from "lucide-react"

export function Settings() {
  const [settings, setSettings] = useState({
    notifications: {
      email: true,
      push: false,
      sms: false,
    },
    security: {
      twoFactor: true,
      sessionTimeout: 30,
      passwordPolicy: "strong",
    },
    appearance: {
      theme: "system",
      language: "en",
    },
    system: {
      autoBackup: true,
      logRetention: 90,
      apiRateLimit: 1000,
    }
  })

  const handleSave = () => {
    // Simulate save
    console.log("Settings saved:", settings)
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
            <h1 className="text-2xl lg:text-3xl font-bold tracking-tight">Settings</h1>
            <p className="text-sm text-muted-foreground">
              Manage your application preferences and system configuration.
            </p>
          </div>
          <div className="flex items-center space-x-2">
            <Button variant="outline" size="sm">
              <RefreshCw className="h-4 w-4 mr-2" />
              Reset
            </Button>
            <Button onClick={handleSave} size="sm">
              <Save className="h-4 w-4 mr-2" />
              Save Changes
            </Button>
          </div>
        </div>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Notifications */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.1 }}
        >
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Bell className="h-5 w-5" />
                <span>Notifications</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium">Email Notifications</p>
                  <p className="text-xs text-muted-foreground">Receive alerts via email</p>
                </div>
                <Badge variant={settings.notifications.email ? "success" : "secondary"}>
                  {settings.notifications.email ? "Enabled" : "Disabled"}
                </Badge>
              </div>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium">Push Notifications</p>
                  <p className="text-xs text-muted-foreground">Browser push notifications</p>
                </div>
                <Badge variant={settings.notifications.push ? "success" : "secondary"}>
                  {settings.notifications.push ? "Enabled" : "Disabled"}
                </Badge>
              </div>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium">SMS Notifications</p>
                  <p className="text-xs text-muted-foreground">Critical alerts via SMS</p>
                </div>
                <Badge variant={settings.notifications.sms ? "success" : "secondary"}>
                  {settings.notifications.sms ? "Enabled" : "Disabled"}
                </Badge>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Security */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
        >
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Shield className="h-5 w-5" />
                <span>Security</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium">Two-Factor Authentication</p>
                  <p className="text-xs text-muted-foreground">Add extra security to your account</p>
                </div>
                <Badge variant={settings.security.twoFactor ? "success" : "secondary"}>
                  {settings.security.twoFactor ? "Enabled" : "Disabled"}
                </Badge>
              </div>
              <div>
                <label className="text-sm font-medium">Session Timeout (minutes)</label>
                <Input
                  type="number"
                  value={settings.security.sessionTimeout}
                  onChange={(e) => setSettings({
                    ...settings,
                    security: {
                      ...settings.security,
                      sessionTimeout: parseInt(e.target.value)
                    }
                  })}
                  className="mt-1"
                />
              </div>
              <div>
                <label className="text-sm font-medium">Password Policy</label>
                <div className="mt-1">
                  <Badge variant="info">{settings.security.passwordPolicy}</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Appearance */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.3 }}
        >
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Palette className="h-5 w-5" />
                <span>Appearance</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm font-medium">Theme</label>
                <div className="mt-1 flex space-x-2">
                  <Button
                    variant={settings.appearance.theme === "light" ? "default" : "outline"}
                    size="sm"
                    onClick={() => setSettings({
                      ...settings,
                      appearance: { ...settings.appearance, theme: "light" }
                    })}
                  >
                    Light
                  </Button>
                  <Button
                    variant={settings.appearance.theme === "dark" ? "default" : "outline"}
                    size="sm"
                    onClick={() => setSettings({
                      ...settings,
                      appearance: { ...settings.appearance, theme: "dark" }
                    })}
                  >
                    Dark
                  </Button>
                  <Button
                    variant={settings.appearance.theme === "system" ? "default" : "outline"}
                    size="sm"
                    onClick={() => setSettings({
                      ...settings,
                      appearance: { ...settings.appearance, theme: "system" }
                    })}
                  >
                    System
                  </Button>
                </div>
              </div>
              <div>
                <label className="text-sm font-medium">Language</label>
                <div className="mt-1">
                  <Badge variant="info">{settings.appearance.language.toUpperCase()}</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* System */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.4 }}
        >
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Database className="h-5 w-5" />
                <span>System</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium">Auto Backup</p>
                  <p className="text-xs text-muted-foreground">Automatically backup data</p>
                </div>
                <Badge variant={settings.system.autoBackup ? "success" : "secondary"}>
                  {settings.system.autoBackup ? "Enabled" : "Disabled"}
                </Badge>
              </div>
              <div>
                <label className="text-sm font-medium">Log Retention (days)</label>
                <Input
                  type="number"
                  value={settings.system.logRetention}
                  onChange={(e) => setSettings({
                    ...settings,
                    system: {
                      ...settings.system,
                      logRetention: parseInt(e.target.value)
                    }
                  })}
                  className="mt-1"
                />
              </div>
              <div>
                <label className="text-sm font-medium">API Rate Limit (requests/hour)</label>
                <Input
                  type="number"
                  value={settings.system.apiRateLimit}
                  onChange={(e) => setSettings({
                    ...settings,
                    system: {
                      ...settings.system,
                      apiRateLimit: parseInt(e.target.value)
                    }
                  })}
                  className="mt-1"
                />
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </div>
  )
}
