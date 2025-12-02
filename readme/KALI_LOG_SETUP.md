# Kali Linux Log File Setup Guide

This guide explains how to set up the necessary log files on Kali Linux for the Insider Threat Detection Agent.

## Why Logs Show "Low" Severity and "Pending" Status

### Understanding Severity Levels

The agent uses a **rule-based detection engine** that starts all events at "low" severity and only escalates when specific security patterns are detected:

- **Low (default)**: Normal operations like network connections, file creation, routine system activity
- **Medium**: Suspicious patterns like multiple failed logins, unusual command patterns
- **High**: Critical threats like privilege escalation, security tool tampering, root logins

**Why your logs are "low":**
- `network_connection` events are normal system activity
- `file_create` events are routine operations
- These don't match any detection rules, so they remain "low"

**This is expected behavior!** The agent is designed to only escalate severity when actual threats are detected.

### Understanding Status

The status field indicates whether an action was:
- **"blocked"**: Action was denied/prevented (e.g., "authentication blocked", "access denied")
- **"allowed"**: Action was successful (e.g., "login allowed", "access granted")
- **"pending"**: Action status is unclear or monitoring-only (default for most events)

**Why your logs are "pending":**
- Events like "performed network_connection" are monitoring events, not access control decisions
- They don't contain keywords like "blocked", "denied", "allowed", or "success"
- So they default to "pending" status

## Setting Up Log Files on Kali Linux

Kali Linux may not have all the log files that the agent expects. Here's how to set them up:

### 1. Authentication Log (`/var/log/auth.log`)

This is the most important log file. On Kali, it should exist by default, but ensure proper permissions:

```bash
# Check if it exists
ls -la /var/log/auth.log

# If it doesn't exist, create it and set permissions
sudo touch /var/log/auth.log
sudo chmod 640 /var/log/auth.log
sudo chown root:adm /var/log/auth.log

# Ensure rsyslog is logging auth events
sudo systemctl status rsyslog
```

### 2. Audit Log (`/var/log/audit/audit.log`)

Linux Audit Daemon (auditd) provides detailed system auditing:

```bash
# Install auditd if not present
sudo apt-get update
sudo apt-get install -y auditd audispd-plugins

# Start and enable auditd
sudo systemctl enable auditd
sudo systemctl start auditd

# Verify it's running
sudo systemctl status auditd

# Check if audit.log exists
ls -la /var/log/audit/audit.log
```

**Note:** The agent has `fallback_enabled: true` for audit logs, so it will continue even if this file doesn't exist.

### 3. System Log (`/var/log/syslog`)

This should exist by default on Kali:

```bash
# Check if it exists
ls -la /var/log/syslog

# If missing, ensure rsyslog is running
sudo systemctl enable rsyslog
sudo systemctl start rsyslog
sudo systemctl status rsyslog
```

### 4. Kernel Log (`/var/log/kern.log`)

Kernel messages are usually in syslog, but some systems have a separate file:

```bash
# Check if it exists
ls -la /var/log/kern.log

# If missing, configure rsyslog to separate kernel messages
sudo nano /etc/rsyslog.d/50-default.conf

# Add or uncomment:
# kern.*                          -/var/log/kern.log

# Restart rsyslog
sudo systemctl restart rsyslog
```

**Note:** The agent has `fallback_enabled: true` for kern logs.

### 5. UFW Firewall Log (`/var/log/ufw.log`)

If you're using UFW (Uncomplicated Firewall):

```bash
# Install UFW if not present
sudo apt-get install -y ufw

# Enable UFW logging
sudo ufw logging on

# Check log level
sudo ufw status verbose

# Verify log file exists
ls -la /var/log/ufw.log
```

**Note:** The agent has `fallback_enabled: true` for UFW logs.

### 6. Fail2Ban Log (`/var/log/fail2ban.log`)

If you're using Fail2Ban for intrusion prevention:

```bash
# Install fail2ban
sudo apt-get install -y fail2ban

# Start and enable fail2ban
sudo systemctl enable fail2ban
sudo systemctl start fail2ban

# Verify it's running
sudo systemctl status fail2ban

# Check log file
ls -la /var/log/fail2ban.log
```

**Note:** The agent has `fallback_enabled: true` for fail2ban logs.

## Quick Setup Script for Kali

Create a setup script to configure all log files:

```bash
#!/bin/bash
# setup_kali_logs.sh

set -e

echo "Setting up log files for Insider Threat Detection Agent..."

# 1. Ensure auth.log exists and has correct permissions
if [ ! -f /var/log/auth.log ]; then
    echo "Creating /var/log/auth.log..."
    sudo touch /var/log/auth.log
    sudo chmod 640 /var/log/auth.log
    sudo chown root:adm /var/log/auth.log
fi

# 2. Install and configure auditd
if ! command -v auditd &> /dev/null; then
    echo "Installing auditd..."
    sudo apt-get update
    sudo apt-get install -y auditd audispd-plugins
    sudo systemctl enable auditd
    sudo systemctl start auditd
fi

# 3. Ensure rsyslog is running
if ! systemctl is-active --quiet rsyslog; then
    echo "Starting rsyslog..."
    sudo systemctl enable rsyslog
    sudo systemctl start rsyslog
fi

# 4. Install UFW (optional, for firewall logs)
if ! command -v ufw &> /dev/null; then
    echo "Installing UFW..."
    sudo apt-get install -y ufw
    sudo ufw logging on
fi

# 5. Install fail2ban (optional, for intrusion prevention)
if ! command -v fail2ban-server &> /dev/null; then
    echo "Installing fail2ban..."
    sudo apt-get install -y fail2ban
    sudo systemctl enable fail2ban
    sudo systemctl start fail2ban
fi

echo "Log setup complete!"
echo ""
echo "Verifying log files:"
ls -la /var/log/auth.log 2>/dev/null && echo "✓ /var/log/auth.log exists" || echo "✗ /var/log/auth.log missing"
ls -la /var/log/audit/audit.log 2>/dev/null && echo "✓ /var/log/audit/audit.log exists" || echo "✗ /var/log/audit/audit.log missing (optional)"
ls -la /var/log/syslog 2>/dev/null && echo "✓ /var/log/syslog exists" || echo "✗ /var/log/syslog missing"
ls -la /var/log/kern.log 2>/dev/null && echo "✓ /var/log/kern.log exists" || echo "✗ /var/log/kern.log missing (optional)"
ls -la /var/log/ufw.log 2>/dev/null && echo "✓ /var/log/ufw.log exists" || echo "✗ /var/log/ufw.log missing (optional)"
ls -la /var/log/fail2ban.log 2>/dev/null && echo "✓ /var/log/fail2ban.log exists" || echo "✗ /var/log/fail2ban.log missing (optional)"
```

Save this as `setup_kali_logs.sh`, make it executable, and run:

```bash
chmod +x setup_kali_logs.sh
sudo ./setup_kali_logs.sh
```

## Testing Log Generation

After setting up logs, generate some test events:

```bash
# Generate authentication events
sudo su - root
exit

# Generate file system events
touch /tmp/test_file_$(date +%s).txt
rm /tmp/test_file_*.txt

# Generate network events (if monitoring is enabled)
curl -I https://www.google.com

# Check if events are being logged
sudo tail -f /var/log/auth.log
sudo tail -f /var/log/syslog
```

## Verifying Agent Can Read Logs

Check agent logs to see which log files it's monitoring:

```bash
# Run agent with debug mode
sudo python3 agent/agent_v2.py --test-mode --debug

# Look for lines like:
# INFO - Log file /var/log/auth.log found
# INFO - Watching /var/log/auth.log
```

## Important Notes

1. **Most log files require root/sudo access** - The agent should be run with appropriate permissions
2. **Some logs are optional** - Files with `fallback_enabled: true` in config.yaml will not cause the agent to fail if missing
3. **Log rotation** - Kali uses logrotate to manage log files. Old logs are compressed and archived
4. **Disk space** - Monitor disk space, especially for audit logs which can grow large

## Troubleshooting

### Agent says "Log file not found"

1. Check if the file exists: `ls -la /var/log/<filename>`
2. Check file permissions: `stat /var/log/<filename>`
3. Ensure the service generating the log is running (e.g., `systemctl status rsyslog`)
4. Check agent config: `grep -A 3 "path:" agent/config.yaml`

### No events being generated

1. Generate test events (see "Testing Log Generation" above)
2. Verify logs are being written: `sudo tail -f /var/log/auth.log`
3. Check agent is monitoring the correct paths
4. Ensure agent has read permissions on log files

### Permission denied errors

```bash
# Add your user to the adm group (for auth.log access)
sudo usermod -aG adm $USER

# Or run agent with sudo
sudo python3 agent/agent_v2.py
```

