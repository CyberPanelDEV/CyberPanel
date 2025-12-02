export const NAVIGATION_ITEMS = [
  {
    title: "Dashboard",
    href: "/",
    icon: "LayoutDashboard",
    description: "Overview and analytics"
  },
  {
    title: "Activity",
    href: "/activity",
    icon: "Activity",
    description: "User activity and logs"
  },
  {
    title: "Logs",
    href: "/logs",
    icon: "FileText",
    description: "Complete log history"
  },
  {
    title: "Users",
    href: "/users",
    icon: "Users",
    description: "User management"
  },
  {
    title: "Profiles",
    href: "/profiles",
    icon: "User",
    description: "User profiles"
  },
  {
    title: "Security",
    href: "/security",
    icon: "Shield",
    description: "Security monitoring"
  },
  {
    title: "Device Management",
    href: "/admin/devices",
    icon: "Monitor",
    description: "Manage network devices"
  }
] as const

export const DASHBOARD_STATS = [
  {
    title: "Total Alerts",
    value: "1,234",
    change: "+12%",
    changeType: "positive" as const,
    icon: "AlertTriangle"
  },
  {
    title: "Active Users",
    value: "89",
    change: "+5%",
    changeType: "positive" as const,
    icon: "Users"
  },
  {
    title: "Security Score",
    value: "94%",
    change: "+2%",
    changeType: "positive" as const,
    icon: "Shield"
  },
  {
    title: "System Uptime",
    value: "99.9%",
    change: "0%",
    changeType: "neutral" as const,
    icon: "Server"
  }
] as const

export const RECENT_ACTIVITIES = [
  {
    id: "1",
    user: "john.doe@company.com",
    action: "File Upload",
    resource: "confidential_report.pdf",
    timestamp: new Date(Date.now() - 1000 * 60 * 5),
    severity: "high" as const,
    status: "blocked" as const
  },
  {
    id: "2",
    user: "sarah.wilson@company.com",
    action: "USB Copy",
    resource: "project_backup.zip",
    timestamp: new Date(Date.now() - 1000 * 60 * 15),
    severity: "medium" as const,
    status: "allowed" as const
  },
  {
    id: "3",
    user: "mike.chen@company.com",
    action: "Application Launch",
    resource: "bittorrent.exe",
    timestamp: new Date(Date.now() - 1000 * 60 * 30),
    severity: "high" as const,
    status: "blocked" as const
  },
  {
    id: "4",
    user: "lisa.brown@company.com",
    action: "Network Access",
    resource: "suspicious-site.com",
    timestamp: new Date(Date.now() - 1000 * 60 * 45),
    severity: "medium" as const,
    status: "blocked" as const
  },
  {
    id: "5",
    user: "david.smith@company.com",
    action: "File Access",
    resource: "employee_salaries.xlsx",
    timestamp: new Date(Date.now() - 1000 * 60 * 60),
    severity: "high" as const,
    status: "allowed" as const
  }
] as const

export const CHART_DATA = [
  { name: "Mon", alerts: 45, blocked: 12 },
  { name: "Tue", alerts: 67, blocked: 18 },
  { name: "Wed", alerts: 89, blocked: 25 },
  { name: "Thu", alerts: 123, blocked: 35 },
  { name: "Fri", alerts: 156, blocked: 42 },
  { name: "Sat", alerts: 98, blocked: 28 },
  { name: "Sun", alerts: 76, blocked: 22 }
] as const

export const ALERT_CATEGORIES = [
  { name: "Data Exfiltration", value: 35, color: "#ef4444" },
  { name: "Policy Violation", value: 25, color: "#f97316" },
  { name: "Network Security", value: 20, color: "#3b82f6" },
  { name: "File Access", value: 12, color: "#10b981" },
  { name: "Application Control", value: 8, color: "#6b7280" }
] as const
