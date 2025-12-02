# Final Project Organization

## 📁 Complete Directory Structure

```
insider-threat-server/
├── agent/                    # Agent files
│   ├── agent_v2.py          # Main agent script
│   ├── config.yaml          # Agent configuration
│   ├── test_agent_minimal.py # Minimal test script
│   ├── agent_v2.service     # Systemd service file
│   └── scripts/             # Agent utility scripts
│       ├── check_ca_cert.sh
│       ├── debug_agent.sh
│       ├── restart_agent.sh
│       ├── verify_agent.sh
│       ├── setup_and_test_agent.sh
│       ├── install_agent_dependencies_kali.sh
│       ├── generate_real_events.sh
│       └── generate_test_events.sh
│
├── server/                   # Backend server files
│   ├── app.py               # Main Flask application
│   ├── database.py          # Database connection
│   ├── middleware.py        # Flask middleware
│   ├── validators.py        # Input validation
│   ├── config.py            # Configuration utilities
│   └── logging_config.py    # Logging configuration
│
├── scripts/                  # Utility and tool scripts
│   ├── device_registration.py    # Device registration module
│   ├── register_device.py        # Device registration CLI
│   ├── find_device_cert.py      # Find certificate utility
│   ├── serve_certs.py            # Certificate HTTP server
│   ├── mtls_diagnostic.py        # mTLS diagnostic tool
│   ├── log_summarizer.py         # Log summarization utility
│   ├── init_users.py             # User initialization
│   ├── generate_certs_python.py  # Python cert generator
│   ├── generate_certs.sh         # Shell cert generator
│   ├── generate_certs.bat        # Windows cert generator
│   └── generate_certs_fixed.sh   # Fixed cert generator
│
├── frontend/                 # Frontend files
│   ├── src/                 # React/TypeScript source
│   ├── index.html           # HTML entry point
│   ├── vite.config.ts       # Vite configuration
│   ├── tsconfig.json        # TypeScript config
│   ├── tailwind.config.js   # Tailwind CSS config
│   ├── postcss.config.js    # PostCSS config
│   ├── package.json         # Node.js dependencies
│   └── package-lock.json    # Lock file
│
├── readme/                  # Documentation
│   └── [All documentation files]
│
├── certs/                   # Certificates (unchanged)
├── data/                    # MongoDB data (unchanged)
├── tests/                   # Test suite
│
├── docker-compose.yml       # Docker orchestration (root)
├── Dockerfile               # Docker build (root)
├── nginx.conf               # Nginx config (root)
├── requirements.txt         # Python dependencies (root)
├── setup_firewall.ps1      # Windows firewall setup (root)
└── README.md                # Main readme (root)
```

## 🔧 Import Path Updates

### Server Files
All server files use relative imports:
- `server/middleware.py`: `from .validators import RateLimiter`
- `server/database.py`: `from .config import AppConfig`
- `server/app.py`: Adds `scripts/` to path for device_registration and log_summarizer

### Scripts
Scripts in `scripts/` can import from each other directly:
- `scripts/register_device.py`: `from device_registration import ...`
- `scripts/find_device_cert.py`: `from device_registration import ...`

### Tests
Tests import from server directory:
- `tests/test_config.py`: Adds `server/` to path
- `tests/test_validators.py`: Adds `server/` to path
- `tests/conftest.py`: Adds `server/` to path

## 🚀 Usage After Reorganization

### Running the Server

**Development:**
```bash
# From root directory
export FLASK_APP=server.app
export FLASK_ENV=development
flask run
```

**Production (Docker):**
```bash
docker-compose up --build
```

### Running the Agent

**From root:**
```bash
python3 agent/agent_v2.py --test-mode --debug
```

**From agent directory:**
```bash
cd agent
python3 agent_v2.py --test-mode --debug
```

### Running Scripts

**Device Registration:**
```bash
python3 scripts/register_device.py register "device-name"
```

**Certificate Generation:**
```bash
python3 scripts/generate_certs_python.py
# or
bash scripts/generate_certs.sh
```

**Initialize Users:**
```bash
python3 scripts/init_users.py
```

### Running Tests

```bash
# From root directory
pytest tests/
```

## 📝 Important Notes

1. **Server Imports**: Server files use relative imports (`.validators`, `.config`)
2. **Scripts Path**: `server/app.py` adds `scripts/` directory to Python path
3. **Docker**: Updated Dockerfile to copy `server/` and `scripts/` directories
4. **Agent Paths**: Agent automatically finds config and certificates
5. **Frontend**: Run from `frontend/` directory

## ✅ All Files Organized

- ✅ Agent files → `agent/`
- ✅ Frontend files → `frontend/`
- ✅ Server files → `server/`
- ✅ Utility scripts → `scripts/`
- ✅ Agent scripts → `agent/scripts/`
- ✅ Documentation → `readme/`
- ✅ Docker files → Root (standard practice)
- ✅ Configuration files → Root

The project is now fully organized with clear separation of concerns!

