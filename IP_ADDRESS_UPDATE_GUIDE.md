# Complete IP Address Update Guide

## ⚠️ Important: When Your IP Address Changes

When you change WiFi networks or your Windows IP address changes, you need to update the server address in **multiple files** to keep everything working. This guide covers **ALL** files that need updates, including Python files and shell scripts.

---

## 📋 Complete List of Files to Update

### 🔴 CRITICAL - Agent Files (Must Update)

#### 1. **Agent Configuration File** ⭐ MOST IMPORTANT
**File:** `agent/config.yaml`
**Line:** 33
**Current:** `url: "https://192.168.1.8"`
**What to change:** Update the IP address to your new Windows IP

```yaml
server:
  url: "https://YOUR_NEW_IP_ADDRESS"  # Change this!
```

**Why:** This is where agents (monitoring devices) connect to send logs. If this is wrong, agents won't be able to reach your server.

---

#### 2. **Agent Python Code - Default Server URL**
**File:** `agent/agent_v2.py`
**Lines:** 170, 1381
**Current:** 
- Line 170: `'url': 'https://192.168.1.5'` (in `_default_config()` method)
- Line 1381: `self.server_url = self.config.get('server.url', 'https://192.168.1.8')` (fallback default)

**What to change:** Update both default values to your new IP

```python
# Line ~170 in _default_config() method:
'server': {
    'url': 'https://YOUR_NEW_IP_ADDRESS',  # Change this!
    ...
}

# Line ~1381 in __init__ method:
self.server_url = self.config.get('server.url', 'https://YOUR_NEW_IP_ADDRESS')  # Change fallback
```

**Why:** These are fallback defaults if config.yaml is missing or doesn't specify a URL. The agent will use these if config.yaml can't be loaded.

---

#### 3. **Agent Test Script**
**File:** `agent/test_agent_minimal.py`
**Lines:** 40, 235, 249, 283, 291
**Current:** Uses `server_url` from config.yaml (no hardcoded IP, but references it)

**What to change:** No direct change needed - it reads from config.yaml. But make sure config.yaml is updated first.

**Why:** This test script reads the server URL from config.yaml, so updating config.yaml is sufficient.

---

#### 4. **Agent Setup Script** ⚠️ IMPORTANT
**File:** `agent/scripts/setup_and_test_agent.sh`
**Line:** 18
**Current:** `SERVER_IP="192.168.1.8"  # Change this to your Windows host IP`

**What to change:** Update the SERVER_IP variable

```bash
SERVER_IP="YOUR_NEW_IP_ADDRESS"  # Change this to your Windows host IP
```

**Why:** This script tests connectivity to your server. If the IP is wrong, tests will fail.

**Also used in:**
- Line 168: `ping -c 2 -W 2 $SERVER_IP`
- Line 177: `curl -k -s --connect-timeout 5 "https://$SERVER_IP/health"`
- Line 196: `"https://$SERVER_IP/health"`
- Line 203: `"https://$SERVER_IP/health"`
- Line 324: `curl -k -s "https://$SERVER_IP/api/logs?limit=5"`

---

### 🟡 SERVER FILES (For Server Access)

#### 5. **Nginx Configuration**
**File:** `nginx.conf`
**Line:** 125
**Current:** `server_name insider-threat-server.local 192.168.1.5 192.168.1.8 10.102.12.167 172.20.10.2 192.168.41.1 192.168.200.1;`
**What to change:** Add your new IP address to the list (or replace old ones)

```nginx
server_name insider-threat-server.local YOUR_NEW_IP_ADDRESS;
```

**Why:** Nginx needs to recognize your IP address to accept connections. You can keep multiple IPs here if you switch between networks.

---

### 🟢 FRONTEND FILES (If accessing from browser on different machine)

#### 6. **Frontend API Service**
**File:** `frontend/src/lib/api.ts`
**Line:** 1
**Current:** `const API_BASE_URL = '' // Use relative URLs - Vite will proxy to https://localhost`
**What to change:** Usually no change needed (uses relative URLs with proxy), but if accessing from different machine, you may need to set this.

---

#### 7. **Frontend Logs Page**
**File:** `frontend/src/pages/logs.tsx`
**Lines:** 78, 108
**Current:** 
- Line 78: `const response = await fetch('http://localhost:5000/api/devices/list', {`
- Line 108: `const response = await fetch(`http://localhost:5000/api/logs?${params}`, {`

**What to change:** Replace `localhost:5000` with your new IP and port

```typescript
// Line 78:
const response = await fetch('http://YOUR_NEW_IP_ADDRESS:5000/api/devices/list', {

// Line 108:
const response = await fetch(`http://YOUR_NEW_IP_ADDRESS:5000/api/logs?${params}`, {
```

---

#### 8. **Frontend Admin Users Page**
**File:** `frontend/src/pages/admin-users.tsx`
**Lines:** 53, 95, 121
**Current:** All have `http://localhost:5000`
**What to change:** Replace all occurrences

```typescript
// Line 53:
const response = await fetch("http://YOUR_NEW_IP_ADDRESS:5000/api/admin/users", {

// Line 95:
const response = await fetch("http://YOUR_NEW_IP_ADDRESS:5000/api/admin/users", {

// Line 121:
const response = await fetch(`http://YOUR_NEW_IP_ADDRESS:5000/api/admin/users/${userId}`, {
```

---

#### 9. **Frontend Test Auth Page**
**File:** `frontend/src/pages/test-auth.tsx`
**Lines:** 16, 27, 56
**Current:** All have `http://localhost:5000`
**What to change:** Replace all occurrences

```typescript
// Line 16:
const verifyResponse = await fetch("http://YOUR_NEW_IP_ADDRESS:5000/api/auth/verify", {

// Line 27:
const response = await fetch("http://YOUR_NEW_IP_ADDRESS:5000/api/users", {

// Line 56:
const response = await fetch("http://YOUR_NEW_IP_ADDRESS:5000/api/logs?limit=5", {
```

---

#### 10. **Frontend Profiles Page**
**File:** `frontend/src/pages/profiles.tsx`
**Line:** 32
**Current:** `const response = await fetch("http://localhost:5000/api/users", {`
**What to change:** Replace with new IP

```typescript
const response = await fetch("http://YOUR_NEW_IP_ADDRESS:5000/api/users", {
```

---

#### 11. **Frontend Vite Config** (Development Proxy)
**File:** `frontend/vite.config.ts`
**Line:** 16
**Current:** `target: 'http://localhost:5000', // Use HTTP for development`
**What to change:** Update if you need to proxy to a different server

```typescript
target: 'http://YOUR_NEW_IP_ADDRESS:5000', // Only if needed
```

**Why:** This is mainly for development. Usually `localhost` is fine if running frontend and backend on the same machine.

---

## 🔍 How to Find Your Current Windows IP Address

1. **Open Command Prompt or PowerShell**
2. **Run:** `ipconfig`
3. **Look for:** "IPv4 Address" under your active network adapter
   - Usually under "Wireless LAN adapter Wi-Fi" or "Ethernet adapter"
   - Example: `192.168.1.100`

---

## 📝 Complete Update Checklist

When your IP changes, update these files in order:

### Priority 1 - Agent Files (Critical for agents to connect):
- [ ] **`agent/config.yaml`** - Line 33: Update `server.url`
- [ ] **`agent/agent_v2.py`** - Lines 170, 1381: Update default server URLs
- [ ] **`agent/scripts/setup_and_test_agent.sh`** - Line 18: Update `SERVER_IP` variable

### Priority 2 - Server Files (For server to accept connections):
- [ ] **`nginx.conf`** - Line 125: Add new IP to `server_name`

### Priority 3 - Frontend Files (Only if accessing from different machine):
- [ ] **`frontend/src/pages/logs.tsx`** - Lines 78, 108
- [ ] **`frontend/src/pages/admin-users.tsx`** - Lines 53, 95, 121
- [ ] **`frontend/src/pages/test-auth.tsx`** - Lines 16, 27, 56
- [ ] **`frontend/src/pages/profiles.tsx`** - Line 32
- [ ] **`frontend/vite.config.ts`** - Line 16 (optional)

### After Updates:
- [ ] **Restart services:**
  - Restart nginx/Flask server (docker-compose restart or restart services)
  - Restart agents on monitoring devices
  - Rebuild frontend if needed (`cd frontend && npm run build`)

---

## 💡 Pro Tips

1. **Keep multiple IPs in nginx.conf**: You can list multiple IPs separated by spaces, so it works on different networks:
   ```nginx
   server_name insider-threat-server.local 192.168.1.8 192.168.1.100 10.0.0.5;
   ```

2. **Agent config.yaml is the source of truth**: The agent reads from `config.yaml` first. The Python defaults are only fallbacks.

3. **Check firewall**: After IP changes, make sure Windows Firewall allows connections on ports 80, 443, and 5000.

4. **Agent certificates**: If you change the server URL significantly, you may need to regenerate agent certificates.

5. **Test connectivity**: Use the setup script to test: `cd agent/scripts && ./setup_and_test_agent.sh`

---

## 🚨 Common Issues After IP Change

- **Agents can't connect**: 
  - Check `agent/config.yaml` server URL
  - Check `agent/agent_v2.py` default URLs
  - Verify certificates are still valid

- **403 Forbidden errors**: 
  - Check `nginx.conf` server_name includes your IP
  - Verify nginx is restarted after changes

- **Frontend can't reach API**: 
  - Check hardcoded URLs in frontend files
  - Verify Vite proxy settings if using dev server

- **Connection refused**: 
  - Check Windows Firewall settings
  - Verify server is running on correct ports

- **Setup script fails**: 
  - Check `agent/scripts/setup_and_test_agent.sh` SERVER_IP variable

---

## 📍 Current Configuration Summary

Based on your files:
- **Agent server URL**: `https://192.168.1.8` (in `agent/config.yaml`)
- **Agent Python defaults**: `https://192.168.1.5` and `https://192.168.1.8` (in `agent/agent_v2.py`)
- **Agent setup script**: `192.168.1.8` (in `agent/scripts/setup_and_test_agent.sh`)
- **Nginx server names**: Multiple IPs listed (in `nginx.conf`)
- **Frontend API calls**: Using `localhost:5000` (in multiple frontend files)

---

## 🔄 Quick Update Script

You can create a simple script to update all IPs at once. Here's a PowerShell example:

```powershell
# Update all IP addresses in one go
$NEW_IP = "192.168.1.100"  # Your new IP

# Update config.yaml
(Get-Content agent/config.yaml) -replace 'https://192\.168\.1\.\d+', "https://$NEW_IP" | Set-Content agent/config.yaml

# Update agent_v2.py
(Get-Content agent/agent_v2.py) -replace 'https://192\.168\.1\.\d+', "https://$NEW_IP" | Set-Content agent/agent_v2.py

# Update setup script
(Get-Content agent/scripts/setup_and_test_agent.sh) -replace 'SERVER_IP="192\.168\.1\.\d+"', "SERVER_IP=`"$NEW_IP`"" | Set-Content agent/scripts/setup_and_test_agent.sh

# Update nginx.conf (add to existing list)
# Manual edit recommended for nginx.conf
```

**Remember:** The most critical file is `agent/config.yaml` because that's what agents use to find your server!

