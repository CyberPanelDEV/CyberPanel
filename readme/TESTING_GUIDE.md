# Agent Testing Guide for Kali VM

This guide explains how to test the enhanced Insider Threat Monitoring Agent on your Kali Linux VM.

## Quick Start (2 minutes)

### Option 1: Automated Full Test

```bash
# Make script executable
chmod +x setup_and_test_agent.sh

# Run full automated test
./setup_and_test_agent.sh
```

This script will:
- ✓ Check all dependencies
- ✓ Verify certificates
- ✓ Test server connectivity
- ✓ Check log file access
- ✓ Run unit tests
- ✓ Generate test events
- ✓ Run agent for 30 seconds
- ✓ Verify logs on server
- ✓ Show manual testing instructions

### Option 2: Quick Test (30 seconds)

```bash
# Make script executable
chmod +x quick_test.sh

# Run quick test
./quick_test.sh
```

## Manual Testing Steps

### 1. Prerequisites

**Update the Server IP:**
```bash
nano agent.py

# Change this line to your Windows host IP:
SERVER_URL = "https://192.168.1.8"  # <-- Update this
```

**Ensure Certificates Are Present:**
```bash
ls -la certs/ca.crt
ls -la certs/clients/KaliVM/client.crt
ls -la certs/clients/KaliVM/client.key
```

If certificates are missing, copy them from your Windows machine.

### 2. Install Dependencies

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-pip
pip3 install requests psutil urllib3
```

### 3. Run Unit Tests

```bash
python3 test_agent.py
```

Expected output:
```
============================================================
Testing Log Severity Classification
============================================================

✓ PASS - High severity authentication failure detected
✓ PASS - Medium severity package installation detected
✓ PASS - Low severity successful login detected
...
Results: 12 passed, 0 failed
```

### 4. Test Server Connection

```bash
# Test basic connectivity
curl -k https://192.168.1.8/health

# Test with mTLS
curl -k \
  --cert certs/clients/KaliVM/client.crt \
  --key certs/clients/KaliVM/client.key \
  --cacert certs/ca.crt \
  https://192.168.1.8/health
```

Expected response:
```json
{"status": "healthy"}
```

### 5. Run Agent (Interactive Mode)

```bash
sudo python3 agent.py
```

Expected output:
```
============================================================
Starting Insider Threat Monitoring Agent (Enhanced)
Real-time log monitoring and analysis for Kali Linux
============================================================

mTLS session configured - Device: KaliVM
Testing connection to https://192.168.1.8/health
Connection test successful - Status: 200

Starting real-time log monitoring...
Starting monitoring thread for auth: /var/log/auth.log
Starting monitoring thread for audit: /var/log/audit/audit.log
Starting monitoring thread for syslog: /var/log/syslog
Starting monitoring thread for bash_history: /home/user/.bash_history
Starting monitoring thread for ufw: /var/log/ufw.log
Started 5 monitoring threads

============================================================
Agent is now monitoring system logs in real-time
Press Ctrl+C to stop
============================================================
```

### 6. Generate Test Events

**Open a second terminal** and run these commands to generate different severity events:

**HIGH Severity Events:**
```bash
# Failed login (try wrong password)
ssh localhost

# Failed sudo
sudo -k
sudo ls /root  # Enter wrong password 3 times
```

**MEDIUM Severity Events:**
```bash
# Install package
sudo apt-get install net-tools

# Access sensitive files
cat /etc/passwd
cat /etc/shadow  # Will fail but gets logged

# Run scripts
python3 -c "print('test')"
bash -c "echo 'test'"
```

**LOW Severity Events:**
```bash
# Normal commands
ls -la
pwd
whoami

# Successful login
ssh user@localhost  # Enter correct password
```

### 7. Verify Logs in Agent Terminal

You should see output like:
```
Queued high severity auth log: Failed password for invalid user...
Queued medium severity bash_history log: cat /etc/passwd
Sent 5/5 queued logs
```

### 8. Check Web Dashboard

Open browser: **http://localhost:5173/logs**

You should see:
- Logs with different severity levels (colored badges)
- Device filter showing "KaliVM"
- Event types: authentication, command_execution, system_event, etc.
- Real-time updates as you generate new events

### 9. Test Filtering

On the web dashboard:
- Click **"High"** severity filter - see only critical events
- Click **"KaliVM"** device filter - see only logs from this device
- Use **search box** - search for "password", "sudo", etc.

## Running in Background

### Using nohup

```bash
# Start in background
sudo nohup python3 agent.py > agent_output.log 2>&1 &

# Check it's running
ps aux | grep agent.py

# View output
tail -f agent_output.log

# Stop agent
sudo pkill -f agent.py
```

### Using systemd (Recommended)

```bash
# Create service file
sudo nano /etc/systemd/system/insider-threat-agent.service
```

Paste this content:
```ini
[Unit]
Description=Insider Threat Monitoring Agent
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/user/insider-threat-server
ExecStart=/usr/bin/python3 /home/user/insider-threat-server/agent.py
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

## Troubleshooting

### Problem: "Permission denied" for log files

**Solution:**
```bash
# Run with sudo
sudo python3 agent.py

# Or grant read permissions
sudo chmod +r /var/log/auth.log
sudo chmod +r /var/log/syslog
```

### Problem: "Connection refused" to server

**Solutions:**
1. Check server is running: `docker-compose ps`
2. Verify IP address in agent.py matches your Windows host
3. Test network: `ping 192.168.1.8`
4. Check Windows firewall allows port 443

### Problem: Certificate verification failed

**Solutions:**
```bash
# Verify certificate chain
openssl verify -CAfile certs/ca.crt certs/clients/KaliVM/client.crt

# Check certificate CN matches device name
openssl x509 -in certs/clients/KaliVM/client.crt -noout -subject

# Ensure correct permissions
chmod 600 certs/clients/KaliVM/client.key
```

### Problem: No logs appearing in dashboard

**Solutions:**
1. Check agent is sending: Look for "Sent X/Y queued logs" in agent output
2. Verify server API: `curl -k https://192.168.1.8/api/logs?limit=5`
3. Check device name matches: Should be "KaliVM"
4. Generate test events (see step 6 above)
5. Check browser console for errors (F12)

### Problem: Agent crashes or exits

**Check logs:**
```bash
# If running in background
cat agent_output.log

# If using systemd
sudo journalctl -u insider-threat-agent -n 50
```

Common issues:
- Missing certificates
- Server unreachable
- Permission errors on log files

## Performance Monitoring

Monitor agent resource usage:
```bash
# CPU and memory
ps aux | grep agent.py

# Detailed stats
top -p $(pgrep -f agent.py)

# Number of threads
ps -eLf | grep agent.py | wc -l
```

Expected usage:
- CPU: < 1% (idle), up to 5% (active logging)
- Memory: 50-100 MB
- Threads: 6 (1 main + 5 monitoring threads)

## Logs Location

Agent creates the following files:
- `agent.log` - Agent activity log
- `agent_output.log` - stdout/stderr (if run with nohup)
- `agent_test_output.log` - Test script output

## Testing Checklist

- [ ] Unit tests pass (`python3 test_agent.py`)
- [ ] Server connectivity works
- [ ] Agent starts without errors
- [ ] All 5 log monitoring threads start
- [ ] High severity events are detected
- [ ] Medium severity events are detected
- [ ] Low severity events are detected
- [ ] Logs appear in web dashboard
- [ ] Device filter shows "KaliVM"
- [ ] Severity filtering works
- [ ] Search functionality works
- [ ] Agent can be stopped gracefully (Ctrl+C)

## What to Look For

**In Agent Output:**
```
✓ "Started 5 monitoring threads"
✓ "Sent X/Y queued logs"
✓ "Queued [high|medium|low] severity..."
✗ "Failed to send log"
✗ "Connection error"
✗ "Permission denied"
```

**In Web Dashboard:**
```
✓ Logs appearing in real-time
✓ Correct severity badges (red=high, yellow=medium, green=low)
✓ Device name shows "KaliVM"
✓ Event details are readable
✓ Timestamps are recent
```

## Next Steps After Testing

1. **Adjust sensitivity:** Modify `LogSeverityClassifier` patterns in agent.py
2. **Add custom logs:** Add new files to `LOG_FILES` dictionary
3. **Configure alerts:** Set up email/webhook alerts for high severity events
4. **Deploy to production:** Use systemd service for automatic startup
5. **Monitor multiple devices:** Register additional devices and deploy agent

## Support

If you encounter issues:
1. Check `agent.log` for detailed error messages
2. Run with debug logging: Edit agent.py, set `level=logging.DEBUG`
3. Verify all prerequisites are met
4. Review troubleshooting section above
