# Enhanced Insider Threat Monitoring Agent

## Overview

The enhanced agent provides real-time monitoring and analysis of Kali Linux system logs with automatic severity classification. It continuously watches critical log files and sends analyzed events to the monitoring server via mTLS-authenticated connections.

## Features

### 1. Real-Time Log Monitoring
The agent monitors the following log files:
- `/var/log/auth.log` - Authentication events (logins, sudo, su, SSH)
- `/var/log/audit/audit.log` - Kernel audit events
- `/var/log/syslog` - General system messages
- `~/.bash_history` - Command history
- `/var/log/ufw.log` - Firewall events

### 2. Intelligent Severity Classification

**HIGH Severity:**
- Failed login attempts
- Privilege escalation attempts (sudo/su failures)
- Root account activity
- Multiple authentication failures
- Security process tampering
- Destructive commands (rm -rf, mkfs, dd)

**MEDIUM Severity:**
- Software installation (apt-get, dpkg, yum, rpm)
- Script execution (bash, Python, Perl, PowerShell)
- File access outside home directory (/etc/passwd, /etc/shadow, /root, /var/log)
- New USB or network connections
- User/group management commands

**LOW Severity:**
- Normal system events
- Successful logins
- Info/debug messages
- Service start/stop events

### 3. Robust Error Handling
- Continues running if log files are missing
- Handles file permission errors gracefully
- Supports log rotation (uses `tail -F`)
- Thread-safe log queuing
- Automatic retry on send failures

## Installation

### Prerequisites
```bash
# Required packages
sudo apt-get install python3 python3-pip

# Python dependencies
pip3 install requests psutil urllib3
```

### Certificate Setup
Ensure you have valid mTLS certificates:
```
certs/
├── ca.crt                    # CA certificate
└── clients/
    └── kaliVM/
        ├── client.crt        # Device certificate
        └── client.key        # Device private key
```

## Configuration

Edit `agent.py` to configure:

```python
# Server URL (change to your server IP)
SERVER_URL = "https://192.168.1.8"

# Certificate paths
CA_CERT_PATH = "certs/ca.crt"
CLIENT_CERT_PATH = "certs/clients/kaliVM/client.crt"
CLIENT_KEY_PATH = "certs/clients/kaliVM/client.key"

# Log files to monitor
LOG_FILES = {
    'auth': '/var/log/auth.log',
    'audit': '/var/log/audit/audit.log',
    'syslog': '/var/log/syslog',
    'bash_history': os.path.expanduser('~/.bash_history'),
    'ufw': '/var/log/ufw.log'
}
```

## Usage

### Running the Agent

**Basic Usage:**
```bash
python3 agent.py
```

**Running with sudo (required for some log files):**
```bash
sudo python3 agent.py
```

**Running in the background:**
```bash
sudo nohup python3 agent.py > agent_output.log 2>&1 &
```

**Using systemd (recommended for production):**

Create `/etc/systemd/system/insider-threat-agent.service`:
```ini
[Unit]
Description=Insider Threat Monitoring Agent
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/path/to/insider-threat-server
ExecStart=/usr/bin/python3 /path/to/insider-threat-server/agent.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable insider-threat-agent
sudo systemctl start insider-threat-agent
sudo systemctl status insider-threat-agent
```

View logs:
```bash
sudo journalctl -u insider-threat-agent -f
```

### Stopping the Agent

**Interactive mode:**
Press `Ctrl+C` - the agent will gracefully shutdown and send remaining queued logs.

**Background/systemd:**
```bash
sudo systemctl stop insider-threat-agent
# or
sudo pkill -f agent.py
```

## Log Format

Logs sent to the server include:

```json
{
  "username": "root",
  "event_type": "authentication",
  "details": "sshd: Failed password for user from 192.168.1.100",
  "severity": "high",
  "agent": "insider-threat-agent-v1.0",
  "raw": {
    "timestamp": "2025-01-21T10:30:45.123456+00:00",
    "device_name": "kaliVM",
    "process_id": 1234,
    "working_directory": "/root",
    "log_type": "auth",
    "classification_reason": "Matched high-severity pattern: failed password",
    "parsed_data": {
      "timestamp": "Jan 21 10:30:45",
      "hostname": "kaliVM",
      "service": "sshd",
      "message": "Failed password for user from 192.168.1.100",
      "raw_line": "..."
    }
  }
}
```

## Performance

- **CPU Usage:** Minimal (<1% on average)
- **Memory:** ~50-100 MB depending on queue size
- **Network:** Batch sends every 5 seconds to reduce overhead
- **Threads:** One monitoring thread per log file + main thread

## Troubleshooting

### Permission Errors
```bash
# Grant read access to log files
sudo chmod +r /var/log/auth.log
sudo chmod +r /var/log/syslog

# Or run agent as root
sudo python3 agent.py
```

### Connection Errors
```bash
# Test server connectivity
curl -k https://192.168.1.8/health

# Verify certificates
openssl verify -CAfile certs/ca.crt certs/clients/kaliVM/client.crt
```

### Missing Log Files
The agent will log warnings but continue monitoring other files:
```
WARNING - Log file does not exist: /var/log/ufw.log
```

### High Memory Usage
If the queue grows too large (server unreachable), logs accumulate in memory:
- Monitor queue size in logs
- Ensure server is accessible
- Restart agent to clear queue

## Security Considerations

1. **Certificate Security:** Keep private keys secure (chmod 600)
2. **Log Privacy:** Logs may contain sensitive information
3. **Root Access:** Agent needs root to read system logs
4. **Network Security:** All traffic encrypted via mTLS
5. **Data Retention:** Configure server-side log retention policies

## Customization

### Adding New Log Files
Edit `LOG_FILES` dictionary and add a parser:

```python
LOG_FILES = {
    'custom': '/var/log/custom.log',
    # ...
}

def parse_custom_log(self, line: str) -> Optional[Dict]:
    # Implement your parser
    return {'message': line, 'raw_line': line}
```

### Adjusting Severity Rules
Modify `LogSeverityClassifier` patterns:

```python
class LogSeverityClassifier:
    HIGH_PATTERNS = [
        r'your-custom-pattern',
        # ...
    ]
```

### Changing Send Frequency
Edit the main loop:

```python
while True:
    time.sleep(10)  # Send every 10 seconds instead of 5
    agent.send_queued_logs()
```

## Monitoring Agent Health

Check agent.log for status:
```bash
tail -f agent.log
```

Look for:
- `Started X monitoring threads` - Confirms monitoring started
- `Sent X/Y queued logs` - Shows successful transmissions
- `ERROR` lines - Indicates problems

## Support

For issues or questions:
1. Check agent.log for detailed error messages
2. Verify network connectivity and certificates
3. Ensure server is running and accessible
4. Check file permissions on log files
