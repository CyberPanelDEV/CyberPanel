# Development Setup Guide

This guide explains how to run the development environment for the Insider Threat Detection System.

## Prerequisites

1. **Python 3.8+** - Install from [python.org](https://www.python.org/downloads/)
2. **Node.js 16+** - Install from [nodejs.org](https://nodejs.org/)
3. **MongoDB** - Either install locally or use Docker (see Docker setup below)

## Quick Start

### Option 1: Use PowerShell Scripts (Windows)

1. **Start the Flask Backend Server:**
   ```powershell
   # From project root directory
   .\start_server.ps1
   ```

2. **Start the Frontend (in a separate terminal):**
   ```powershell
   # From project root directory
   cd frontend
   npm run dev
   ```

### Option 2: Manual Start

#### Start Flask Backend

**Windows PowerShell:**
```powershell
# Navigate to project root
cd C:\Users\ADMIN\Desktop\grad\insider-threat-server\insider-threat-server

# Set environment variables
$env:FLASK_APP = "server.app"
$env:FLASK_DEBUG = "1"
$env:PORT = "5000"

# Run the server
python server\app.py
```

**Linux/Mac:**
```bash
# Navigate to project root
cd /path/to/insider-threat-server

# Set environment variables
export FLASK_APP=server.app
export FLASK_DEBUG=1
export PORT=5000

# Run the server
python server/app.py
```

#### Start Frontend

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
```

## Accessing the Application

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:5000
- **API Health Check:** http://localhost:5000/api/health

## Troubleshooting

### "ECONNREFUSED" Errors in Frontend

This means the Flask backend server is not running. 

**Solution:**
1. Make sure you've started the Flask server (see "Start Flask Backend" above)
2. Verify the server is running by visiting http://localhost:5000/api/health
3. Check that the frontend `vite.config.ts` has the correct proxy target: `http://localhost:5000`

### "ModuleNotFoundError" When Starting Flask

**Solution:**
1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Make sure you're running from the project root directory (where `server/` folder exists)

### "Flask app not found" Error

**Solution:**
1. Make sure you're in the project root directory
2. Use the correct environment variable format:
   - Windows PowerShell: `$env:FLASK_APP = "server.app"`
   - Linux/Mac: `export FLASK_APP=server.app`
3. Or run directly: `python server/app.py` (Windows) or `python server/app.py` (Linux/Mac)

### MongoDB Connection Issues

If you see MongoDB connection errors:

**Option 1: Use Docker (Recommended)**
```bash
# Start MongoDB with Docker
docker-compose up mongodb -d
```

**Option 2: Install MongoDB Locally**
- Windows: Download from [mongodb.com](https://www.mongodb.com/try/download/community)
- Linux: `sudo apt-get install mongodb` (Ubuntu/Debian)
- Mac: `brew install mongodb-community`

Then update `server/config.py` with your MongoDB connection string.

## Development Workflow

1. **Terminal 1:** Start Flask backend (`.\start_server.ps1` or `python server/app.py`)
2. **Terminal 2:** Start frontend (`cd frontend && npm run dev`)
3. **Browser:** Open http://localhost:5173

Both servers support hot-reload, so changes to code will automatically refresh.

## Production Deployment

For production, use Docker Compose:

```bash
docker-compose up --build
```

This starts:
- MongoDB
- Flask API (via Gunicorn)
- Nginx reverse proxy with mTLS

See `README.md` for full deployment instructions.

