# Understanding Log Severity and Status

## Why All Logs Show "Low" Severity

### How Severity is Determined

The Insider Threat Detection Agent uses a **rule-based detection engine** that follows this logic:

1. **All events start at "low" severity** (default)
2. Severity is **escalated** only when specific security patterns are detected
3. Normal system operations remain "low"

### Detection Rules

The agent checks for these patterns to escalate severity:

#### High Severity Triggers:
- **Privilege escalation** (e.g., `sudo` usage, su commands)
- **Root account login** (direct root access)
- **Security tool tampering** (modifying security tools)
- **Critical file modification** (system configuration files)
- **Rapid file operations** (potential ransomware indicator)

#### Medium Severity Triggers:
- **Multiple failed authentication attempts** (threshold-based)
- **Dangerous command patterns** (e.g., `rm -rf /`, suspicious bash commands)
- **Suspicious network activity** (connections to known bad IPs)

#### Low Severity (Default):
- Normal network connections
- Routine file creation/modification
- Standard system operations
- User activity that doesn't match threat patterns

### Why Your Events Are "Low"

Looking at your logs:
- `network_connection` - Normal system activity, not suspicious
- `file_create` - Routine file operations, not rapid or on critical paths

**This is correct behavior!** The agent is designed to:
- Monitor everything (low severity)
- Alert only on actual threats (medium/high severity)

### How to Generate Higher Severity Events

To test the detection system, you can generate events that trigger higher severity:

```bash
# Generate HIGH severity: Root login
sudo su - root
exit

# Generate HIGH severity: Privilege escalation
sudo whoami

# Generate MEDIUM severity: Failed authentication attempts
# Try logging in with wrong password multiple times
ssh localhost  # Enter wrong password 5+ times

# Generate MEDIUM severity: Dangerous command
echo "rm -rf /tmp/test" >> ~/.bash_history

# Generate HIGH severity: Critical file modification
sudo touch /etc/passwd  # (monitored file)
```

## Why All Logs Show "Pending" Status

### How Status is Determined

The status field indicates the **outcome** of an action:

- **"blocked"**: Action was denied/prevented
- **"allowed"**: Action was successful/permitted
- **"pending"**: Status is unclear or monitoring-only (default)

### Status Inference Logic

The server infers status from keywords in the event:

```python
# Blocked keywords: "blocked", "denied"
# Allowed keywords: "allowed", "success", "approved"
# Default: "pending"
```

### Why Your Events Are "Pending"

Your events look like:
- `"performed network_connection on YOUSSEF"`
- `"performed file_create on YOUSSEF"`

These are **monitoring events**, not access control decisions. They don't contain:
- "blocked" or "denied" → would be "blocked"
- "allowed" or "success" → would be "allowed"

So they default to **"pending"** - meaning "we're monitoring this, but it's not an access control decision."

### This is Expected Behavior

"Pending" status is appropriate for:
- Network connection monitoring
- File system activity tracking
- General system activity logs
- Events where access control isn't the focus

## Understanding the Dashboard

### Severity Colors
- 🔴 **High**: Critical security threats requiring immediate attention
- 🟡 **Medium**: Suspicious activity that should be investigated
- 🟢 **Low**: Normal system activity (most events)

### Status Colors
- 🔴 **Blocked**: Action was prevented (security control worked)
- 🟢 **Allowed**: Action was permitted (normal operation)
- ⚪ **Pending**: Monitoring event (no access control decision)

## Filtering and Searching

### Filter by Severity
- Click "High" to see only critical threats
- Click "Medium" to see suspicious activity
- Click "Low" to see all normal activity (default)

### Filter by Device
- Select specific devices to see events from that device only

### Search
- Use the search bar to find specific events, users, or keywords

## Best Practices

1. **Focus on High/Medium severity** for security monitoring
2. **Use "Low" severity** to understand normal system behavior
3. **"Pending" status is normal** for monitoring events
4. **Set up alerts** for High severity events (agent does this automatically)

## Summary

- ✅ **"Low" severity is correct** for normal operations
- ✅ **"Pending" status is correct** for monitoring events
- ✅ The system is working as designed
- ✅ Higher severity events will appear when actual threats are detected

The agent is successfully monitoring your system. When real threats occur, they will be flagged with appropriate severity levels.

