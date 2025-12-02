# Test Event Generator - Usage Guide

## Problem Solved

The original `generate_test_events.sh` script uses the `logger` command, which may not write to the correct log files or in the correct format for the agent to detect.

## Solution: Direct Log Injection

I've created **`inject_test_logs.sh`** which directly writes to the log files that the agent monitors:
- `/var/log/auth.log` - SSH/sudo authentication events
- `/var/log/syslog` - System events
- `/var/log/kern.log` - Kernel events (if exists)
- `~/.bash_history` - Command history

---

## How to Use on Your Kali VM

### Step 1: Make sure the agent is running

```bash
# Check if agent is running
ps aux | grep agent.py

# If not running, start it
sudo python3 agent.py &

# Verify it's monitoring
tail -f agent.log
# You should see: "Agent is now monitoring system logs in real-time"
```

### Step 2: Copy the script to your Kali VM

On your Windows machine, copy `inject_test_logs.sh` to your Kali VM:

```bash
# From Windows, use SCP or your preferred method
# Or manually create the file on Kali VM
```

### Step 3: Make it executable

```bash
chmod +x inject_test_logs.sh
```

### Step 4: Run with sudo

```bash
sudo ./inject_test_logs.sh
```

### Step 5: Check the results

**Option 1: Watch the agent log**
```bash
tail -f agent.log
```
You should see messages like:
- "Queued high severity auth log"
- "Sending log to https://192.168.1.8/api/logs"
- "Log sent successfully"

**Option 2: Check the web UI**
- Open `http://localhost:5173/` (or your server IP)
- Look for HIGH severity events (red badges)
- You should see events like:
  - "Failed SSH login attempt for admin on kaliVM"
  - "Authentication failed for [user] on kaliVM"
  - "Root login detected on kaliVM"

**Option 3: Check the log files directly**
```bash
sudo tail -20 /var/log/auth.log
sudo tail -20 /var/log/syslog
tail -20 ~/.bash_history
```

---

## What This Script Does

### HIGH Severity Events Injected:

1. **Failed SSH Login Attempts** (auth.log)
   - Multiple failed password attempts for invalid users
   - Triggers: `failed password|authentication failure|failed login|invalid user`

2. **Failed Sudo Attempts** (auth.log)
   - Multiple incorrect password attempts
   - Triggers: `sudo.*incorrect password|authentication failure`

3. **Unauthorized Root Access** (auth.log)
   - Root login events
   - Unauthorized sudo attempts
   - Triggers: `session opened for user root|root login`

4. **Security Service Tampering** (syslog)
   - Audit service disabled
   - Firewall disabled
   - Triggers: `firewall.*disabled|security.*disabled|audit.*disabled`

5. **Kernel Panic Events** (kern.log/syslog)
   - Kernel panic
   - Out of memory (OOM)
   - Triggers: `kernel panic|out of memory|oom`

6. **Data Exfiltration** (syslog)
   - Unauthorized file access
   - Large data transfers
   - Triggers: `unauthorized.*root`

7. **Malware Activity** (syslog)
   - Reverse shell detection
   - Malware alerts
   - Triggers: `authentication failure` + malware keywords

8. **Dangerous Commands** (bash_history)
   - `rm -rf /`
   - `dd if=/dev/zero of=/dev/sda`
   - Fork bombs
   - Data exfiltration commands
   - Reverse shells

---

## Troubleshooting

### "Agent still not detecting events"

1. **Check agent is monitoring:**
   ```bash
   tail -f agent.log
   ```
   Look for: "Starting monitoring thread for auth: /var/log/auth.log"

2. **Verify logs were written:**
   ```bash
   sudo tail -20 /var/log/auth.log | grep "HIGH SEVERITY TEST"
   ```

3. **Check file permissions:**
   ```bash
   ls -la /var/log/auth.log
   ls -la /var/log/syslog
   ```

4. **Restart the agent:**
   ```bash
   sudo pkill -f agent.py
   sudo python3 agent.py &
   ```

### "Permission denied"

Make sure you run with `sudo`:
```bash
sudo ./inject_test_logs.sh
```

### "Agent log shows errors"

Check the agent log for specific errors:
```bash
cat agent.log | grep ERROR
```

---

## Why Direct Injection Works

The `logger` command may:
- Write to different facilities than expected
- Format messages differently
- Get filtered by rsyslog configuration
- Not write to monitored files immediately

**Direct injection:**
- ✅ Writes exactly to the files the agent monitors
- ✅ Uses the correct timestamp format
- ✅ Bypasses any rsyslog filtering
- ✅ Immediately visible to the agent's `tail -F` monitoring
- ✅ Guaranteed to trigger the agent's severity patterns

---

## Alternative: Original Script with Logger

If you still want to use the original `generate_test_events.sh` script:

1. Make sure rsyslog is running:
   ```bash
   sudo systemctl status rsyslog
   ```

2. Check rsyslog configuration allows auth facility:
   ```bash
   cat /etc/rsyslog.conf | grep auth
   ```

3. Restart rsyslog after running the script:
   ```bash
   sudo systemctl restart rsyslog
   ```

4. Wait longer (30-60 seconds) for logs to be processed

---

## Summary

**Use `inject_test_logs.sh` for reliable, immediate testing of HIGH severity events!**

```bash
# Quick start:
chmod +x inject_test_logs.sh
sudo ./inject_test_logs.sh
# Then check: http://localhost:5173/
```
