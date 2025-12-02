# Agent Quick Start Guide - Real-Time Monitoring

## 🚀 Fast Setup (3 Steps)

### On Your Kali VM:

```bash
# 1. Make scripts executable
chmod +x *.sh

# 2. Restart agent with new real-time code
sudo ./restart_agent.sh
# Choose option 1 (foreground) or 2 (background)

# 3. Generate test events (in another terminal if using foreground)
sudo ./generate_test_events.sh
# Choose option 1 (all events)
```

That's it! 🎉

## ✅ Verify It's Working

```bash
# Check agent status
./verify_agent.sh

# Watch logs in real-time
tail -f agent.log
```

You should see:
```
✓ Agent has enhanced real-time monitoring code
✓ Agent is running (PID: 12345)
✓ Agent has monitoring threads (expected: 6, got: 6)
✓ Agent is actively monitoring and queuing events!
```

## 📊 Expected Output

When running correctly, the agent shows:
```
============================================================
Agent is now monitoring system logs in real-time
Press Ctrl+C to stop
============================================================

Queued high severity auth log: Failed password for invalid user admin...
Sent 1/1 queued logs
Queued medium severity bash_history log: cat /etc/passwd
Sent 1/1 queued logs
Queued low severity syslog log: systemd: Started User Manager...
Sent 1/1 queued logs
```

## 🔧 Troubleshooting

### Agent exits after 4 events?
```bash
# Stop old version
sudo pkill -f agent.py

# Restart with new code
sudo ./restart_agent.sh
```

### Not seeing any events?
```bash
# Generate test events
sudo ./generate_test_events.sh

# Check agent detected them
tail -20 agent.log | grep -i "queued"
```

### Permission errors?
```bash
# Run with sudo
sudo python3 agent.py
```

## 📁 All Available Scripts

| Script | Purpose | Usage |
|--------|---------|-------|
| `agent.py` | Main agent program | `sudo python3 agent.py` |
| `restart_agent.sh` | Stop and start agent | `sudo ./restart_agent.sh` |
| `verify_agent.sh` | Check agent status | `./verify_agent.sh` |
| `generate_test_events.sh` | Create test events | `sudo ./generate_test_events.sh` |
| `quick_test.sh` | Quick functionality test | `./quick_test.sh` |
| `setup_and_test_agent.sh` | Full setup & test | `./setup_and_test_agent.sh` |
| `test_agent.py` | Python unit tests | `python3 test_agent.py` |

## 🎯 Common Tasks

### Start Agent in Background
```bash
sudo nohup python3 agent.py > agent_output.log 2>&1 &
```

### Check if Running
```bash
ps aux | grep agent.py
# or
./verify_agent.sh
```

### Watch Real-Time Activity
```bash
tail -f agent.log
```

### Stop Agent
```bash
sudo pkill -f agent.py
# or press Ctrl+C if running in foreground
```

### Generate Specific Event Types
```bash
sudo ./generate_test_events.sh
# Then choose:
# 2 = High severity only
# 3 = Medium severity only
# 4 = Low severity only
# 5 = Attack scenario
```

### Continuous Stress Test
```bash
sudo ./generate_test_events.sh
# Choose option 7 for continuous random events
```

## 🌐 View Results

**Web Dashboard:**
```
http://localhost:5173/logs
```

- Filter by severity (High/Medium/Low)
- Filter by device (KaliVM)
- Search for specific terms
- See real-time updates

## 📈 What Gets Monitored

The agent watches these files **in real-time**:

| File | Events Detected | Severity Examples |
|------|----------------|-------------------|
| `/var/log/auth.log` | Logins, sudo, SSH | Failed login = HIGH |
| `/var/log/audit/audit.log` | Kernel audit events | Root activity = HIGH |
| `/var/log/syslog` | System messages | Package install = MEDIUM |
| `~/.bash_history` | Commands executed | `rm -rf` = HIGH, `cat /etc/passwd` = MEDIUM |
| `/var/log/ufw.log` | Firewall events | Blocked connection = MEDIUM |

## 🔐 Severity Classification

**HIGH (Red)** 🔴
- Failed login attempts
- Failed sudo/su attempts
- Root account activity
- Security service tampering
- Dangerous commands (rm -rf, dd, mkfs)

**MEDIUM (Yellow)** 🟡
- Software installation
- Script execution
- Sensitive file access (/etc/passwd, /etc/shadow)
- Network connections
- USB device insertion

**LOW (Green)** 🟢
- Successful logins
- Normal commands (ls, pwd, whoami)
- Service start/stop
- Info messages

## 🎓 Learning Flow

1. **First Time?** Run `./setup_and_test_agent.sh` for guided setup
2. **Quick Test?** Run `./quick_test.sh` for 30-second verification
3. **Production Use?** Run `sudo python3 agent.py` and leave it running
4. **Troubleshooting?** Run `./verify_agent.sh` to check status
5. **Generate Events?** Run `./generate_test_events.sh` anytime

## 💡 Pro Tips

1. **Run in tmux/screen** for persistent sessions:
   ```bash
   tmux new -s agent
   sudo python3 agent.py
   # Detach with Ctrl+B, D
   ```

2. **Monitor from Windows** by opening dashboard in browser

3. **Check logs periodically** with `tail -f agent.log`

4. **Test regularly** by running `./generate_test_events.sh`

5. **Use systemd** for automatic startup (see TESTING_GUIDE.md)

## 📚 Documentation

- `REAL_TIME_FIX.md` - Why agent was exiting & how it's fixed
- `TESTING_GUIDE.md` - Comprehensive testing instructions
- `AGENT_README.md` - Full agent documentation
- `AGENT_QUICK_START.md` - This file

## ❓ Still Having Issues?

1. Check `agent.log` for errors
2. Run `./verify_agent.sh` and share output
3. Ensure certificates are in `certs/` directory
4. Verify server IP in `agent.py` is correct
5. Test server connectivity: `curl -k https://192.168.1.8/health`

## 🎊 Success Checklist

- [ ] Agent starts without errors
- [ ] Shows "Agent is now monitoring system logs in real-time"
- [ ] Shows "Started 5 monitoring threads"
- [ ] Doesn't exit after 4 events
- [ ] Detects events when you run `./generate_test_events.sh`
- [ ] Shows "Queued X severity log: ..." messages
- [ ] Shows "Sent X/Y queued logs" every 5 seconds
- [ ] Events appear in web dashboard
- [ ] Can filter by severity and device
- [ ] Agent only stops when you press Ctrl+C

If all boxes are checked: **Congratulations! Your agent is working perfectly!** ✨
