# Agent v2.0 - Quick Reference Card

## Installation (One-Time)

```bash
# Install dependencies
sudo apt-get install -y python3 python3-pip python3-yaml
sudo pip3 install pyyaml pyinotify psutil requests urllib3

# Create directories
sudo mkdir -p /opt/insider-threat-agent
sudo mkdir -p /var/lib/insider-threat-agent
sudo mkdir -p /var/log/insider-threat-agent

# Copy files
sudo cp agent_v2.py config.yaml /opt/insider-threat-agent/
sudo chmod +x /opt/insider-threat-agent/agent_v2.py

# Install systemd service
sudo cp agent_v2.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable agent_v2
sudo systemctl start agent_v2
```

## Daily Operations

```bash
# Check status
sudo systemctl status agent_v2

# View live logs
sudo journalctl -u agent_v2 -f

# View agent log file
tail -f /var/log/insider-threat-agent/agent.log

# View HIGH severity only
tail -f /var/log/insider-threat-agent/agent.log | grep '\[HIGH\]'

# Restart agent
sudo systemctl restart agent_v2

# Stop agent
sudo systemctl stop agent_v2
```

## Testing

```bash
# Run comprehensive tests
cd /opt/insider-threat-agent
sudo python3 test_agent_v2.py

# Run agent in test mode
sudo python3 agent_v2.py --test-mode --debug

# Generate test failed SSH
for i in {1..5}; do
  echo "wrong" | timeout 2 ssh fakeuser@localhost 2>&1
done

# Generate dangerous command
history -s "rm -rf /" && history -a
```

## Monitoring

```bash
# Check queue size
sudo sqlite3 /var/lib/insider-threat-agent/queue.db \
  "SELECT COUNT(*) FROM event_queue"

# Check HIGH severity events in queue
sudo sqlite3 /var/lib/insider-threat-agent/queue.db \
  "SELECT COUNT(*) FROM event_queue WHERE severity='high'"

# View recent events
sudo sqlite3 /var/lib/insider-threat-agent/queue.db \
  "SELECT * FROM event_queue ORDER BY id DESC LIMIT 10"
```

## Configuration

```bash
# Edit config
sudo vim /opt/insider-threat-agent/config.yaml

# Important settings:
# - server.url: Monitoring server URL
# - detection.*.threshold: Sensitivity (lower = more alerts)
# - transmission.batch_size: Events per transmission
# - filesystem_monitoring.watch_paths: Files to monitor

# Reload after config change
sudo systemctl restart agent_v2
```

## Troubleshooting

```bash
# Agent not starting
sudo python3 /opt/insider-threat-agent/agent_v2.py --debug

# Check dependencies
pip3 list | grep -E "pyyaml|pyinotify|psutil"

# Check log files exist
ls -la /var/log/auth.log /var/log/audit/audit.log

# Check mTLS certs
ls -la /opt/insider-threat-agent/certs/

# Test server connectivity
curl -k https://192.168.1.8/health

# View errors only
sudo journalctl -u agent_v2 -p err -f
```

## Detection Rules

| Event Type | Threshold | Window | Severity |
|------------|-----------|--------|----------|
| Failed SSH | 3 attempts | 60s | HIGH |
| Failed Sudo | 3 attempts | 60s | HIGH |
| Rapid File Ops | 100 files | 10s | HIGH |
| Root Login | 1 occurrence | - | HIGH |
| Dangerous Cmd | Pattern match | - | HIGH |
| Critical File Mod | 1 occurrence | - | HIGH |

## Common Adjustments

### Too Many False Positives

```yaml
# In config.yaml
detection:
  failed_auth:
    threshold: 10        # Increase from 3
    window_seconds: 300  # Increase from 60
```

### Missing Events

```yaml
# In config.yaml
log_sources:
  auth:
    enabled: true
    path: "/var/log/auth.log"  # Verify correct path

filesystem_monitoring:
  enabled: true  # Ensure not disabled
```

### High Resource Usage

```yaml
# In config.yaml
performance:
  max_memory_mb: 256      # Reduce from 512
  thread_pool_size: 5     # Reduce from 10

transmission:
  batch_size: 25          # Reduce from 50
  flush_interval: 10      # Increase from 5
```

## Key Files & Paths

| Path | Purpose |
|------|---------|
| `/opt/insider-threat-agent/agent_v2.py` | Main agent code |
| `/opt/insider-threat-agent/config.yaml` | Configuration |
| `/var/lib/insider-threat-agent/queue.db` | Persistent queue |
| `/var/log/insider-threat-agent/agent.log` | Agent log file |
| `/etc/systemd/system/agent_v2.service` | Systemd service |
| `/opt/insider-threat-agent/certs/` | mTLS certificates |

## Quick Health Check

```bash
#!/bin/bash
echo "=== Agent Health Check ==="
echo "Service Status:"
systemctl is-active agent_v2
echo "Queue Size:"
sqlite3 /var/lib/insider-threat-agent/queue.db "SELECT COUNT(*) FROM event_queue"
echo "Recent Errors:"
journalctl -u agent_v2 -p err --since "10 minutes ago" | wc -l
echo "Last 3 Events:"
tail -3 /var/log/insider-threat-agent/agent.log
```

Save as `/usr/local/bin/agent-health` and run: `sudo agent-health`

## Emergency Procedures

### Agent Consuming Too Much CPU

```bash
# Restart agent
sudo systemctl restart agent_v2

# If persists, stop and debug
sudo systemctl stop agent_v2
sudo python3 /opt/insider-threat-agent/agent_v2.py --debug
```

### Queue Growing Too Large

```bash
# Check queue
sudo sqlite3 /var/lib/insider-threat-agent/queue.db \
  "SELECT COUNT(*), severity FROM event_queue GROUP BY severity"

# If server is down, events will queue
# Check server connectivity
ping -c 3 192.168.1.8
curl -k https://192.168.1.8/health

# Clear old events (emergency only!)
sudo sqlite3 /var/lib/insider-threat-agent/queue.db \
  "DELETE FROM event_queue WHERE id < (SELECT MAX(id) - 1000 FROM event_queue)"
```

### Agent Not Detecting Events

```bash
# Verify log tailing
ps aux | grep "tail -F"

# Manually test detection
sudo python3 -c "
from agent_v2 import LogParser
line = 'Failed password for root from 1.2.3.4'
event = LogParser.parse_auth_log(line, 'test')
print(event)
"

# Check filesystem monitoring
lsof -p $(pgrep -f agent_v2.py) | grep inotify
```

## Performance Benchmarks

Expected performance on typical Linux system:
- **Events/sec**: 500-1000
- **Memory**: 100-200 MB
- **CPU**: 5-10% (during active monitoring)
- **Disk I/O**: <1 MB/s
- **Network**: <100 KB/s
- **Queue latency**: <5 seconds

If exceeding these, tune configuration.

---

**For detailed documentation, see `AGENT_V2_DEPLOYMENT.md`**
