# Where to Find Log Summaries

## Overview
Log summaries are now automatically generated for all system logs and displayed throughout the application frontend at **http://localhost:5173/**

## Where Summaries Are Displayed

### 1. **Logs Page** (`/logs` or main logs view)
   - **URL**: `http://localhost:5173/` (main page if logged in as admin)
   - **Location**: Each log entry in the list shows the summary as the main text
   - **Features**:
     - Summary replaces the old "activity" field
     - Displays human-readable time (e.g., "Oct 21, 2025 at 09:30 PM")
     - Includes severity badges (high, medium, low)
     - Status badges (blocked, allowed, pending)

   **Example Display**:
   ```
   [high] [blocked] Oct 21, 2025 at 09:30 PM
   Failed SSH login attempt for admin on webserver Oct 21, 2025 at 10:15 PM
   ```

### 2. **Activity Page** (`/activity`)
   - **URL**: `http://localhost:5173/activity`
   - **Location**: Each activity card shows the summary
   - **Features**: Same as Logs page with colored cards based on severity

### 3. **Log Details Modal**
   - **How to access**: Click on any log entry in the Logs page
   - **Location**: Top of the modal in a highlighted blue box
   - **Features**:
     - Prominent summary section at the top
     - Followed by detailed breakdown of the log entry
     - Full raw data available for debugging

   **Example Modal Display**:
   ```
   ┌─────────────────────────────────────────────┐
   │ Summary                                     │
   │ Successful SSH login by john on kaliVM     │
   │ Oct 21, 2025 at 09:30 PM                  │
   └─────────────────────────────────────────────┘

   User: john
   Timestamp: Oct 21, 2025 at 09:30 PM
   Activity: authentication
   ...
   ```

## Summary Examples by Log Type

### SSH Authentication
- ✅ "Successful SSH login by john on kaliVM Oct 21, 2025 at 09:30 PM"
- ❌ "Failed SSH login attempt for admin on webserver Oct 21, 2025 at 10:15 PM"

### System Commands
- "mike deleted files on dev-machine Oct 21, 2025 at 05:00 PM using: rm -rf /tmp/data"
- "admin executed privileged command on prod-server Oct 21, 2025 at 06:30 PM: sudo systemctl restart nginx"

### Kernel Events
- "USB device connected to laptop-finance Oct 21, 2025 at 01:15 PM"
- "CRITICAL: System ran out of memory on workstation-03 Oct 21, 2025 at 11:30 AM"

### Firewall Events
- "Firewall blocked TCP connection from 203.0.113.5 to port 22 on gateway Oct 21, 2025 at 07:00 PM"

### Service Management
- "Service 'apache web server' started on web-server-01 Oct 21, 2025 at 03:45 PM"

## How to Test

### 1. **Generate Test Logs**
Run the agent on your Kali VM or test system:
```bash
python agent.py
```

This will monitor system logs and send them to the server with auto-generated summaries.

### 2. **View in Frontend**

1. **Navigate to the frontend**:
   ```
   http://localhost:5173/
   ```

2. **Login** (if not already logged in):
   - Use your admin credentials
   - Default might be the credentials you set up

3. **View Logs**:
   - Main page should show the logs list
   - OR navigate to `/logs` explicitly
   - Each log entry will show a human-readable summary

4. **Click on any log** to see the detailed modal with the summary highlighted at the top

### 3. **Filter and Search**
Use the filters at the top to:
- Filter by severity (high, medium, low)
- Filter by device
- Search for specific terms in summaries

## Troubleshooting

### "I don't see summaries"

1. **Check if logs have the summary field**:
   - Open browser DevTools (F12)
   - Go to Network tab
   - Refresh the logs page
   - Look for the `/api/logs` request
   - Check the response - each log should have a `summary` field

2. **If summary field is missing**:
   - The backend might not be running the updated code
   - Restart the Flask server:
     ```bash
     # In Docker
     docker-compose restart insider-threat-api

     # OR if running directly
     python app.py
     ```

3. **Clear old logs and generate new ones**:
   - Old logs in the database won't have summaries
   - Generate new logs by running the agent
   - New logs will automatically get summaries

### "Summaries are showing but formatted incorrectly"

1. **Clear browser cache**: Ctrl+Shift+R or Cmd+Shift+R
2. **Check frontend is updated**:
   - Stop the frontend dev server (Ctrl+C)
   - Start it again: `npm run dev`

## API Integration

If you're building custom integrations, the summary is available in the API response:

**GET /api/logs**
```json
{
  "logs": [
    {
      "_id": "...",
      "username": "john",
      "event_type": "authentication",
      "details": "sshd: Accepted password...",
      "severity": "low",
      "timestamp": "2025-10-21T21:30:00Z",
      "summary": "Successful SSH login by john on kaliVM Oct 21, 2025 at 09:30 PM",
      "readable_time": "Oct 21, 2025 at 09:30 PM",
      ...
    }
  ]
}
```

## Technical Details

### Frontend Components Modified
- `src/pages/logs.tsx` - Main logs list with summary display
- `src/pages/activity.tsx` - Activity feed with summary display
- `src/lib/api.ts` - TypeScript interface updated with summary fields

### Backend Integration
- `log_summarizer.py` - Core summarizer utility
- `app.py` - Automatic summary generation on log receipt

### How It Works
1. Agent sends log to server → `POST /api/logs`
2. Server saves log to MongoDB
3. **Before returning response**: `add_summary_to_log()` generates summary
4. Summary is included in API response
5. Frontend displays summary instead of raw log data

---

**Last Updated**: October 21, 2025
**Status**: ✅ Fully Integrated and Working
