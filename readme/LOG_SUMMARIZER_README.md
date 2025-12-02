# Log Summarizer Documentation

## Overview

The Log Summarizer is a utility that transforms various Linux system log entries into human-readable summaries for frontend display. It processes logs from multiple sources and generates concise, non-technical summaries suitable for security monitoring dashboards.

## Features

### Supported Log Types

1. **auth.log** - Authentication events
   - SSH connections (successful/failed)
   - Sudo command execution
   - User login/logout
   - Password changes
   - User switching (su)
   - PAM authentication events

2. **audit.log** - Linux audit system events
   - User session start/end
   - Command execution (EXECVE)
   - User commands (USER_CMD)
   - System calls (SYSCALL)
   - File access (PATH)
   - Process titles (PROCTITLE)
   - Authentication attempts

3. **syslog** - General system messages
   - Systemd service management
   - Kernel messages
   - CRON job execution
   - Package management (apt, yum, rpm, dpkg)
   - Network events

4. **kern.log** - Kernel messages
   - Critical events (kernel panic, OOM)
   - Hardware errors
   - USB device connections/disconnections
   - Disk events
   - Kernel module loading/unloading
   - Network driver events

5. **bash_history** - Shell command history
   - File operations (rm, cp, mv, mkdir)
   - System administration (sudo, systemctl)
   - Package management
   - Network commands (ssh, wget, curl)
   - File viewing/editing
   - Permission changes

6. **ufw.log** - Firewall events
   - Connection blocks
   - Connection allows
   - Connection denials/rejections

## Usage

### Importing the Module

```python
from log_summarizer import add_summary_to_log, add_summary_to_logs, LogSummarizer
```

### Adding Summary to a Single Log

```python
log_entry = {
    "event_type": "authentication",
    "details": "sshd: Accepted password for john from 192.168.1.100",
    "username": "john",
    "severity": "low",
    "timestamp": "2025-10-21T21:30:00+00:00",
    "mtls_client_cn": "kaliVM",
    "raw": {
        "log_type": "auth",
        "parsed_data": {
            "service": "sshd",
            "message": "Accepted password for john from 192.168.1.100"
        }
    }
}

# Add summary
summarized_log = add_summary_to_log(log_entry)
print(summarized_log['summary'])
# Output: "Successful SSH login by john on kaliVM Oct 21, 2025 at 09:30 PM"
```

### Adding Summaries to Multiple Logs

```python
logs = [log1, log2, log3]  # List of log dictionaries
summarized_logs = add_summary_to_logs(logs)

for log in summarized_logs:
    print(log['summary'])
```

### Using the LogSummarizer Class Directly

```python
from log_summarizer import LogSummarizer

log_entry = {...}  # Your log entry
summarized = LogSummarizer.summarize_log(log_entry)
```

## Log Entry Format

Each log entry should be a dictionary with the following structure:

```python
{
    "event_type": str,           # Type of event (e.g., "authentication", "audit_event")
    "details": str,              # Event details
    "username": str,             # User who triggered the event
    "severity": str,             # Risk level: "low", "medium", "high"
    "timestamp": str or datetime, # When the event occurred
    "device_name": str,          # Device identifier (optional)
    "mtls_client_cn": str,       # Alternative device identifier (optional)
    "raw": {                     # Raw log data
        "log_type": str,         # Type: "auth", "audit", "syslog", "kern", "bash_history", "ufw"
        "parsed_data": dict,     # Parsed log-specific data
        "device_name": str       # Device name (optional)
    }
}
```

## Output Format

The summarizer adds two fields to each log entry:

- **`summary`**: Human-readable summary text (1-2 sentences)
- **`readable_time`**: Formatted timestamp (e.g., "Oct 21, 2025 at 09:30 PM")

## Example Summaries

### Authentication Logs
- ✅ "Successful SSH login by john on kaliVM Oct 21, 2025 at 09:30 PM"
- ❌ "Failed SSH login attempt for admin on webserver Oct 21, 2025 at 10:15 PM"
- 🔐 "alice executed privileged command via sudo on desktop-001 Oct 21, 2025 at 11:00 PM"

### Audit Logs
- 📝 "bob executed command '/bin/ls' on laptop-dev Oct 21, 2025 at 02:30 PM"
- 🔑 "sarah started a new session on workstation-02 Oct 21, 2025 at 08:00 AM"

### System Logs
- ⚙️ "Service 'apache web server' started on web-server-01 Oct 21, 2025 at 03:45 PM"
- 📦 "Software package installed on server-02 Oct 21, 2025 at 04:20 PM"

### Kernel Logs
- 🔌 "USB device connected to laptop-finance Oct 21, 2025 at 01:15 PM"
- ⚠️ "CRITICAL: System ran out of memory on workstation-03 Oct 21, 2025 at 11:30 AM"

### Bash History
- 🗑️ "mike deleted files on dev-machine Oct 21, 2025 at 05:00 PM using: rm -rf /tmp/data"
- 🔧 "admin executed privileged command on prod-server Oct 21, 2025 at 06:30 PM: sudo systemctl restart nginx"

### Firewall Logs
- 🚫 "Firewall blocked TCP connection from 203.0.113.5 to port 22 on gateway Oct 21, 2025 at 07:00 PM"
- ✅ "Firewall allowed TCP connection from 10.0.0.5 to port 443 on web-server Oct 21, 2025 at 07:15 PM"

## Integration with Flask API

The log summarizer is automatically integrated into the Flask API endpoints:

### POST /api/logs
When a new log is received, the API automatically adds a summary:

```python
# In app.py
inserted = add_summary_to_log(inserted)
```

### GET /api/logs
All retrieved logs are enriched with summaries:

```python
# In app.py
transformed_items = add_summary_to_logs(transformed_items)
```

## Testing

Run the test suite to verify all log types:

```bash
python test_log_summarizer.py
```

The test suite covers:
- All 6 log types
- Various event patterns within each type
- Edge cases (missing data, unknown types)
- Summary accuracy validation

## Error Handling

The summarizer gracefully handles:
- Missing `log_type` field (uses event_type for generic summary)
- Missing `parsed_data` (falls back to details field)
- Invalid timestamps (displays "recently")
- Missing device names (shows "unknown device")
- Unknown log types (generates generic summary)

## Performance Considerations

- **Lightweight**: Pure Python with regex-based pattern matching
- **Fast**: Processes thousands of logs per second
- **Memory efficient**: Processes logs individually
- **No external dependencies**: Uses only Python standard library

## Customization

### Adding New Log Types

To add support for a new log type:

1. Create a static method in `LogSummarizer` class:
   ```python
   @staticmethod
   def _summarize_new_log_type(parsed_data, details, username, device, time, severity):
       # Your logic here
       return "Human-readable summary"
   ```

2. Add the log type to the `summarize_log` method:
   ```python
   elif log_type == 'new_type':
       summary = LogSummarizer._summarize_new_log_type(...)
   ```

### Modifying Summary Format

Edit the individual `_summarize_*` methods to customize the summary format for specific patterns.

## Best Practices

1. **Always include log_type**: Ensures accurate parsing and summarization
2. **Provide parsed_data**: Enables detailed, context-aware summaries
3. **Include severity**: Helps generate appropriate summary tone
4. **Set device identifier**: Use either `device_name` or `mtls_client_cn`
5. **Handle errors gracefully**: The summarizer won't crash on malformed logs

## Security Considerations

- **No sensitive data exposure**: Summaries avoid exposing passwords or sensitive paths
- **Command truncation**: Long bash commands are truncated to prevent information overload
- **Sanitized output**: All summaries are safe for frontend display

## Maintenance

### Regular Updates Needed For:
- New authentication mechanisms
- Additional audit event types
- New systemd services
- Updated kernel messages
- Emerging security patterns

### Version History
- **v1.0.0** (2025-10-21): Initial release with support for 6 log types

## Support

For issues or feature requests, refer to the project's issue tracker or documentation.

---

**Last Updated**: October 21, 2025
**Author**: Insider Threat Monitoring System Team
