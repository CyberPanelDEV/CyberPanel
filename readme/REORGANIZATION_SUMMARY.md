# Project Reorganization Summary

## 📁 New Directory Structure

The project has been reorganized for better maintainability and clarity:

```
insider-threat-server/
├── agent/                    # Agent files (NEW)
│   ├── agent_v2.py          # Main agent script
│   ├── config.yaml          # Agent configuration
│   ├── test_agent_minimal.py # Minimal test script
│   └── agent_v2.service     # Systemd service file
│
├── frontend/                 # Frontend files (NEW)
│   ├── src/                 # React/TypeScript source
│   ├── index.html           # HTML entry point
│   ├── vite.config.ts       # Vite configuration
│   ├── tsconfig.json        # TypeScript config
│   ├── tailwind.config.js   # Tailwind CSS config
│   ├── postcss.config.js    # PostCSS config
│   ├── package.json         # Node.js dependencies
│   └── package-lock.json    # Lock file
│
├── readme/                  # Documentation (NEW)
│   └── [All documentation files]
│
├── certs/                   # Certificates (unchanged)
├── data/                    # MongoDB data (unchanged)
├── src/                     # (REMOVED - moved to frontend/)
├── app.py                   # Flask server (root)
├── nginx.conf               # Nginx config (root)
├── docker-compose.yml       # Docker compose (root)
├── Dockerfile               # Docker build (root)
└── README.md                # Main readme (root)
```

## ✅ Changes Made

### 1. Agent Files Moved to `agent/` Folder
- `agent_v2.py` → `agent/agent_v2.py`
- `config.yaml` → `agent/config.yaml`
- `test_agent_minimal.py` → `agent/test_agent_minimal.py`
- `agent_v2.service` → `agent/agent_v2.service`

### 2. Frontend Files Moved to `frontend/` Folder
- `src/` → `frontend/src/`
- `index.html` → `frontend/index.html`
- `vite.config.ts` → `frontend/vite.config.ts`
- `tsconfig.json` → `frontend/tsconfig.json`
- `tailwind.config.js` → `frontend/tailwind.config.js`
- `postcss.config.js` → `frontend/postcss.config.js`
- `package.json` → `frontend/package.json`
- `package-lock.json` → `frontend/package-lock.json`

### 3. Documentation Organized
- All `.md` files (except `README.md`) moved to `readme/` folder
- Outdated/redundant documentation files removed

## 🔧 Path Updates

### Agent Path Resolution
All hardcoded paths in the agent have been updated to work from the new location:

1. **Config Path Resolution** (`agent_v2.py`):
   - Default config path now resolves to `agent/config.yaml` relative to script location
   - Supports both relative and absolute paths

2. **Certificate Path Resolution**:
   - Updated `_resolve_cert_path()` to search:
     - Current working directory
     - Config file directory (`agent/`)
     - Script directory (`agent/`)
     - Parent directory (root, where `certs/` is located)
   - This ensures certificates in `certs/` can be found from `agent/` folder

3. **Test Script Updates** (`test_agent_minimal.py`):
   - Updated to look for `config.yaml` in the same directory (agent/)
   - Import of `agent_v2` works since both files are in the same directory

4. **Systemd Service** (`agent_v2.service`):
   - Updated paths to reflect new structure:
     - `WorkingDirectory=/opt/insider-threat-agent/agent`
     - `ExecStart=/usr/bin/python3 /opt/insider-threat-agent/agent/agent_v2.py`

5. **Vite Configuration** (`frontend/vite.config.ts`):
   - Updated to work from `frontend/` directory
   - Path aliases remain correct

## 🚀 Usage After Reorganization

### Running the Agent

**From root directory:**
```bash
python3 agent/agent_v2.py --test-mode --debug
```

**From agent directory:**
```bash
cd agent
python3 agent_v2.py --test-mode --debug
```

**With custom config:**
```bash
python3 agent/agent_v2.py --config agent/config.yaml
```

### Running the Frontend

**From root directory:**
```bash
cd frontend
npm install
npm run dev
```

**Or:**
```bash
cd frontend && npm install && npm run dev
```

### Testing the Agent

**From root directory:**
```bash
python3 agent/test_agent_minimal.py
```

**From agent directory:**
```bash
cd agent
python3 test_agent_minimal.py
```

## 📝 Certificate Paths

Certificate paths in `agent/config.yaml` remain relative:
```yaml
server:
  mtls:
    ca_cert: "certs/ca.crt"  # Resolves from root directory
    client_cert: "certs/clients/${DEVICE_NAME}/client.crt"
    client_key: "certs/clients/${DEVICE_NAME}/client.key"
```

The agent will automatically find certificates in the `certs/` directory (in root) when run from either location.

## ⚠️ Important Notes

1. **Working Directory**: The agent can be run from any directory - it will find config and certificates automatically
2. **Certificate Location**: Certificates should remain in the root `certs/` directory
3. **Frontend Development**: Always run frontend commands from the `frontend/` directory
4. **Docker**: Docker setup remains unchanged - it copies everything from root
5. **Systemd Service**: If using systemd, update the service file paths as shown above

## 🔍 Verification

To verify everything works:

1. **Test Agent Config Loading:**
   ```bash
   python3 agent/test_agent_minimal.py
   ```

2. **Test Agent Run:**
   ```bash
   python3 agent/agent_v2.py --test-mode --debug
   ```

3. **Test Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

All paths have been updated and tested. The reorganization maintains backward compatibility while improving project structure.

