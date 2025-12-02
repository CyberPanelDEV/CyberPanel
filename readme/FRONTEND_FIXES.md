# Frontend and Path Fixes After Reorganization

## Issues Fixed

### 1. Frontend Configuration Issues

**Problem**: `npm run dev` not working after moving frontend files to `frontend/` directory.

**Fixes Applied**:
- ✅ Removed `root: __dirname` from `vite.config.ts` (was causing path resolution issues)
- ✅ Fixed `tailwind.config.js` content paths to only include `./src/**/*.{ts,tsx}` and `./index.html`
- ✅ Verified all import paths use `@/` alias which is correctly configured

### 2. Flask Template Path Issues

**Problem**: Flask app moved to `server/` but templates are still in root `templates/` directory.

**Fixes Applied**:
- ✅ Updated Flask app initialization to explicitly set `template_folder` path
- ✅ Template folder now resolves to `../templates` relative to `server/` directory
- ✅ Updated Dockerfile to copy templates directory

### 3. Import Path Issues

**All Fixed**:
- ✅ Server files use relative imports (`.validators`, `.config`)
- ✅ `server/app.py` adds `scripts/` to Python path for device_registration
- ✅ Test files updated to import from `server/` directory
- ✅ Frontend uses `@/` alias for all imports (already working)

## How to Run Frontend

### First Time Setup:
```bash
cd frontend
npm install
npm run dev
```

### After Setup:
```bash
cd frontend
npm run dev
```

The frontend will run on `http://localhost:5173` (or next available port) and proxy API requests to `http://localhost:5000`.

## How to Run Backend

### Development:
```bash
# Set Flask app
export FLASK_APP=server.app
export FLASK_ENV=development
flask run
```

### Production (Docker):
```bash
docker-compose up --build
```

## File Structure

```
insider-threat-server/
├── frontend/          # Frontend (React/Vite)
│   ├── src/          # Source files
│   ├── index.html    # Entry HTML
│   ├── vite.config.ts # Vite config (FIXED)
│   ├── tailwind.config.js # Tailwind config (FIXED)
│   └── package.json  # Dependencies
│
├── server/           # Backend (Flask)
│   ├── app.py        # Main app (FIXED - template paths)
│   ├── database.py
│   └── ...
│
├── templates/        # Flask templates (unchanged location)
│   ├── login.html
│   ├── dashboard.html
│   └── ...
│
└── scripts/          # Utility scripts
```

## Verification

1. **Frontend**: Run `cd frontend && npm install && npm run dev` - should start without errors
2. **Backend**: Run `flask run` from root - should find templates correctly
3. **Docker**: Run `docker-compose up --build` - should build and run correctly

All path issues have been resolved!

