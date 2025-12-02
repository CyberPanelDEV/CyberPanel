# Fix: Environment Variables Not Preserved with sudo

## Problem

When running with `sudo`, environment variables like `DEVICE_NAME` are not preserved by default. This causes the agent to use the hostname instead of your device name.

## Solutions

### Option 1: Use sudo -E (Preserve Environment) - RECOMMENDED

```bash
# Preserve environment variables when using sudo
sudo -E python3 agent_v2.py

# Or for test mode
sudo -E python3 agent_v2.py --test-mode --debug
```

The `-E` flag tells sudo to preserve the environment variables.

### Option 2: Set Device Name in config.yaml

Edit `config.yaml`:

```yaml
device:
  name: "YOUSSEF"  # Set your device name here
```

Then run normally:
```bash
sudo python3 agent_v2.py
```

### Option 3: Export in sudo Command

```bash
sudo DEVICE_NAME=YOUSSEF python3 agent_v2.py
```

### Option 4: Run Without sudo (if possible)

If you don't need root privileges for log file access:

```bash
# Try without sudo first
python3 agent_v2.py

# If you get permission errors, you'll need sudo
```

## Verify It's Working

After applying the fix, check the logs:

```bash
sudo -E python3 agent_v2.py --test-mode --debug 2>&1 | grep -i "device\|cert"
```

You should see:
- `Device: YOUSSEF` (not "kali")
- `mTLS session configured with certificates` (not "cert files not found")
- `Client Cert: .../YOUSSEF/client.crt` (not "kali")

## Quick Test

```bash
# Set environment variable
export DEVICE_NAME=YOUSSEF

# Run with sudo -E
sudo -E python3 test_agent_minimal.py
```

This should now find your certificates in the `YOUSSEF` directory.

