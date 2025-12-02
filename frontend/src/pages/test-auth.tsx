import { useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"

export function TestAuth() {
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)

  const testAuth = async () => {
    setLoading(true)
    try {
      const token = localStorage.getItem("session_id")
      console.log("Token:", token)
      
      // First test the verify endpoint
      const verifyResponse = await fetch("http://localhost:5000/api/auth/verify", {
        headers: {
          "Authorization": `Bearer ${token}`
        }
      })
      
      console.log("Verify Response status:", verifyResponse.status)
      const verifyData = await verifyResponse.json()
      console.log("Verify Response data:", verifyData)
      
      // Then test the users endpoint
      const response = await fetch("http://localhost:5000/api/users", {
        headers: {
          "Authorization": `Bearer ${token}`
        }
      })
      
      console.log("Users Response status:", response.status)
      const data = await response.json()
      console.log("Users Response data:", data)
      setResult({ 
        verifyStatus: verifyResponse.status, 
        verifyData,
        usersStatus: response.status, 
        usersData: data 
      })
    } catch (error) {
      console.error("Error:", error)
      setResult({ error: error.message })
    } finally {
      setLoading(false)
    }
  }

  const testLogs = async () => {
    setLoading(true)
    try {
      const token = localStorage.getItem("session_id")
      console.log("Token:", token)
      
      const response = await fetch("http://localhost:5000/api/logs?limit=5", {
        headers: {
          "Authorization": `Bearer ${token}`
        }
      })
      
      console.log("Logs Response status:", response.status)
      const data = await response.json()
      console.log("Logs Response data:", data)
      setResult({ status: response.status, data })
    } catch (error) {
      console.error("Error:", error)
      setResult({ error: error.message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="p-6 space-y-4">
      <h1 className="text-2xl font-bold">Authentication Test</h1>
      
      <div className="space-x-2">
        <Button onClick={testAuth} disabled={loading}>
          Test Users API
        </Button>
        <Button onClick={testLogs} disabled={loading}>
          Test Logs API
        </Button>
      </div>

      {result && (
        <Card>
          <CardHeader>
            <CardTitle>Test Result</CardTitle>
          </CardHeader>
          <CardContent>
            <pre className="text-xs bg-muted p-3 rounded">
              {JSON.stringify(result, null, 2)}
            </pre>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
