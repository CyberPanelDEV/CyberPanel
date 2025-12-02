# Kali Linux Agent Setup Guide

Complete guide to set up the Insider Threat Detection Agent on Kali Linux.

## Prerequisites

- Kali Linux VM (or physical machine)
- Python 3.8 or higher
- Network connectivity to the monitoring server
- Certificates from the server

## Step 1: Install Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and pip
sudo apt install -y python3 python3-pip python3-venv

# Install required system packages
sudo apt install -y build-essential python3-dev libffi-dev libssl-dev

# Install Python dependencies
pip3 install --user pyyaml requests urllib3 pyinotify psutil
```

## Step 2: Get the Agent Files

### Option A: Clone/Download from Server

```bash
# Create working directory
mkdir -p ~/insider-threat-agent
cd ~/insider-threat-agent

# Copy agent files from server (adjust path as needed)
# You can use SCP, shared folder, or manual copy
```

### Option B: Manual Copy

Copy these files from the server to your Kali machine:
- `agent_v2.py`
- `config.yaml`
- `test_agent_minimal.py` (optional, for testing)

Place them in: `~/insider-threat-agent/`

## Step 3: Get Certificates

### Method 1: Copy from Server (Recommended)

On your **Windows server**, certificates are located at:
```
C:\Users\ADMIN\Desktop\grad\insider-threat-server\insider-threat-server\certs\
├── ca.crt
└── clients\
    └── {device_name}\
        ├── client.crt
        └── client.key
```

**On Kali**, create the certs directory:
```bash
cd ~/insider-threat-agent
mkdir -p certs/clients/$(hostname)
```

**Copy certificates** using one of these methods:

#### A. Using SCP (if SSH enabled on Windows)
```bash
# From Kali
scp user@192.168.1.8:"C:/Users/ADMIN/Desktop/grad/insider-threat-server/insider-threat-server/certs/ca.crt" ./certs/
scp user@192.168.1.8:"C:/Users/ADMIN/Desktop/grad/insider-threat-server/insider-threat-server/certs/clients/{device_name}/client.crt" ./certs/clients/$(hostname)/
scp user@192.168.1.8:"C:/Users/ADMIN/Desktop/grad/insider-threat-server/insider-threat-server/certs/clients/{device_name}/client.key" ./certs/clients/$(hostname)/
```

#### B. Using Shared Folder (VMware/VirtualBox)
```bash
# If shared folder is mounted at /mnt/hgfs
cp /mnt/hgfs/SharedFolder/certs/ca.crt ./certs/
cp /mnt/hgfs/SharedFolder/certs/clients/{device_name}/client.crt ./certs/clients/$(hostname)/
cp /mnt/hgfs/SharedFolder/certs/clients/{device_name}/client.key ./certs/clients/$(hostname)/
```

#### C. Manual Copy (USB/Network Share)
1. Copy files from Windows to a USB drive or network share
2. Mount/copy to Kali
3. Place in `~/insider-threat-agent/certs/` structure

### Method 2: Register New Device (If certificates don't exist)

If you need to register a new device, use the web interface or API on the server.

### Set Certificate Permissions

```bash
cd ~/insider-threat-agent
chmod 644 certs/ca.crt
chmod 644 certs/clients/$(hostname)/client.crt
chmod 600 certs/clients/$(hostname)/client.key
```

## Step 4: Configure the Agent

Edit `config.yaml`:

```bash
cd ~/insider-threat-agent
nano config.yaml
```

### Update these settings:

```yaml
server:
  url: "https://192.168.1.8"  # Your server IP
  mtls:
    ca_cert: "certs/ca.crt"
    client_cert: "certs/clients/$(hostname)/client.crt"  # Replace $(hostname) with actual device name
    client_key: "certs/clients/$(hostname)/client.key"

device:
  name: "$(hostname)"  # Or set a custom name like "kaliVM"
```

**Important**: Replace `$(hostname)` with your actual device name or the directory name where your certificates are stored.

To find your hostname:
```bash
hostname
```

## Step 5: Test the Setup

### Test 1: Minimal Test

```bash
cd ~/insider-threat-agent
python3 test_agent_minimal.py
```

This should show:
- ✓ All imports working
- ✓ Config loaded
- ✓ Certificates found
- ✓ Agent imported

### Test 2: Test Mode

```bash
cd ~/insider-threat-agent
python3 agent_v2.py --test-mode --debug
```

This runs the agent in test mode and generates sample events.

### Test 3: Check Certificate Paths

```bash
cd ~/insider-threat-agent
ls -la certs/
ls -la certs/clients/
ls -la certs/clients/$(hostname)/
```

Verify all three files exist:
- `certs/ca.crt`
- `certs/clients/{device_name}/client.crt`
- `certs/clients/{device_name}/client.key`

## Step 6: Run the Agent

### Option A: Run in Foreground (for testing)

```bash
cd ~/insider-threat-agent
python3 agent_v2.py --debug
```

### Option B: Run as Systemd Service (production)

```bash
# Copy service file
sudo cp agent_v2.service /etc/systemd/system/

# Edit service file to match your paths
sudo nano /etc/systemd/system/agent_v2.service

# Update paths in service file:
# ExecStart=/usr/bin/python3 /home/kali/insider-threat-agent/agent_v2.py
# WorkingDirectory=/home/kali/insider-threat-agent

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable agent_v2
sudo systemctl start agent_v2

# Check status
sudo systemctl status agent_v2

# View logs
sudo journalctl -u agent_v2 -f
```

## Step 7: Verify Events are Being Sent

### Check Agent Logs

```bash
tail -f ~/insider-threat-agent/agent.log
```

You should see:
- Events being processed
- Events being sent to server
- Queue statistics

### Generate Test Events

```bash
# Generate real security events
./generate_real_events.sh

# Or manually trigger events
sudo tail -f /var/log/auth.log
# In another terminal, try: ssh localhost (with wrong password)
```

### Check Server Logs

On the server, check if events are being received:
- Check MongoDB for new log entries
- Check server logs
- Check web dashboard

## Troubleshooting

### Certificates Not Found

**Problem**: `✗ CA: certs/ca.crt NOT FOUND`

**Solutions**:
1. Check current directory: `pwd`
2. Verify certificates exist: `ls -la certs/`
3. Check config.yaml paths match actual file locations
4. Use absolute paths in config.yaml if needed

### Connection Timeout

**Problem**: `Connection to 192.168.1.8 timed out`

**Solutions**:
1. Verify server IP: `ping 192.168.1.8`
2. Check firewall: `sudo ufw status`
3. Verify server is running
4. Check port 443 is open: `telnet 192.168.1.8 443`

### Permission Denied

**Problem**: `Permission denied` when reading log files

**Solutions**:
1. Run with sudo: `sudo python3 agent_v2.py`
2. Add user to required groups: `sudo usermod -aG adm systemd-journal $USER`
3. Check log file permissions: `ls -la /var/log/auth.log`

### Import Errors

**Problem**: `ModuleNotFoundError: No module named 'pyinotify'`

**Solutions**:
```bash
pip3 install --user pyinotify psutil pyyaml requests
# Or
sudo apt install python3-pyinotify python3-psutil
```

## Directory Structure

After setup, your directory should look like:

```
~/insider-threat-agent/
├── agent_v2.py
├── config.yaml
├── test_agent_minimal.py
├── agent.log
├── queue.db
└── certs/
    ├── ca.crt
    └── clients/
        └── {device_name}/
            ├── client.crt
            └── client.key
```

## Quick Reference

```bash
# Start agent
cd ~/insider-threat-agent && python3 agent_v2.py

# Test setup
python3 test_agent_minimal.py

# View logs
tail -f agent.log

# Check queue
sqlite3 queue.db "SELECT COUNT(*) FROM event_queue;"

# Stop agent
# Press Ctrl+C or: sudo systemctl stop agent_v2
```

## Next Steps

1. Generate real events using `generate_real_events.sh`
2. Monitor the server dashboard for incoming events
3. Set up the agent as a systemd service for automatic startup
4. Configure log rotation for `agent.log`
5. Set up monitoring/alerting for the agent itself

## Support

If you encounter issues:
1. Run `test_agent_minimal.py` to diagnose
2. Check `agent.log` for errors
3. Verify certificate paths in `config.yaml`
4. Ensure network connectivity to server
5. Check server logs for connection attempts

