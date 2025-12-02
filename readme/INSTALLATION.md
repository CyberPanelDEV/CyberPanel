# 🚀 Installation & Setup Guide

## Enterprise-Grade Insider Threat Monitoring System

---

## 📋 Prerequisites

Before you begin, ensure you have the following installed:

### Required:
- **Docker** (v20.10+) - [Install Docker](https://docs.docker.com/get-docker/)
- **Docker Compose** (v2.0+) - [Install Docker Compose](https://docs.docker.com/compose/install/)
- **Node.js** (v18+) - [Install Node.js](https://nodejs.org/)
- **Python** (v3.11+) - [Install Python](https://www.python.org/downloads/)
- **Git** - [Install Git](https://git-scm.com/downloads)

### Optional (for development):
- **VS Code** - [Install VS Code](https://code.visualstudio.com/)
- **Postman** - For API testing

---

## ⚡ Quick Start (5 Minutes)

### Step 1: Clone Repository
```bash
cd ~/Desktop  # or your preferred directory
git clone <your-repository-url>
cd insider-threat-server
```

### Step 2: Create Environment File
```bash
# Copy the example environment file
cp .env.example .env

# Generate a secure secret key
python3 -c 'import secrets; print(f"SECRET_KEY={secrets.token_hex(32)}")'
# Copy the output and update .env

# Edit .env file (change at minimum):
# - SECRET_KEY (use the generated one above)
# - MONGO_ROOT_PASSWORD (use a strong password)
```

### Step 3: Install Dependencies

#### Backend:
```bash
pip install -r requirements.txt
```

#### Frontend:
```bash
npm install
```

### Step 4: Generate Certificates (for mTLS)

#### On Linux/Mac:
```bash
chmod +x generate_certs.sh
./generate_certs.sh
```

#### On Windows:
```bash
python generate_certs_python.py
```

### Step 5: Start Services
```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode (background)
docker-compose up -d --build
```

### Step 6: Verify Installation
```bash
# Check API health
curl http://localhost:5000/health

# Expected output:
# {
#   "api": "ok",
#   "mongo": "ok",
#   ...
# }
```

### Step 7: Access the Application

- **Frontend Dashboard**: http://localhost:5173
- **Backend API**: http://localhost:5000
- **MongoDB**: localhost:27017 (if needed)

---

## 🔧 Detailed Installation

### 1. Backend Setup (Python/Flask)

#### Install Python Dependencies:
```bash
# Create virtual environment (recommended)
python3 -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Test Backend:
```bash
# Run unit tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=. --cov-report=html
```

#### Run Backend Locally (without Docker):
```bash
# Set environment variables
export FLASK_ENV=development
export MONGO_URI=mongodb://root:rootpassword@localhost:27017/insider_threat_db?authSource=admin

# Run Flask app
python app.py

# App should start on http://localhost:5000
```

---

### 2. Frontend Setup (React/TypeScript)

#### Install Node Dependencies:
```bash
cd insider-threat-server
npm install
```

#### Run Frontend Dev Server:
```bash
npm run dev

# Frontend should start on http://localhost:5173
```

#### Build for Production:
```bash
npm run build

# Built files will be in dist/
```

#### Lint and Format:
```bash
# Run ESLint
npm run lint

# Format code (if you have Prettier)
npm run format
```

---

### 3. Database Setup (MongoDB)

#### Option A: Docker (Recommended)
```bash
# MongoDB starts automatically with docker-compose
docker-compose up mongo -d

# Connect to MongoDB shell
docker exec -it insider-threat-mongo mongosh -u root -p rootpassword
```

#### Option B: Local MongoDB
```bash
# Install MongoDB locally
# See: https://www.mongodb.com/docs/manual/installation/

# Start MongoDB service
sudo systemctl start mongod  # Linux
brew services start mongodb-community  # Mac

# Connect
mongosh mongodb://localhost:27017
```

#### Initialize Database:
```bash
# Run initialization script
python init_users.py

# Or populate with sample data
python populate_database.py
```

---

### 4. Certificate Setup (mTLS)

#### Automatic Generation:
```bash
# Linux/Mac
./generate_certs.sh

# Windows
python generate_certs_python.py
```

#### Manual Generation:
```bash
# Create certs directory
mkdir -p certs/ca certs/server certs/clients

# Generate Root CA
openssl genrsa -out certs/ca/ca.key 4096
openssl req -x509 -new -nodes -key certs/ca/ca.key \
  -sha256 -days 3650 -out certs/ca/ca.crt \
  -subj "/C=US/ST=CA/L=San Francisco/O=InsiderThreat Corp/CN=Root CA"

# Generate Server Certificate
openssl genrsa -out certs/server/server.key 2048
openssl req -new -key certs/server/server.key \
  -out certs/server/server.csr \
  -subj "/C=US/ST=CA/L=San Francisco/O=InsiderThreat Corp/CN=localhost"
openssl x509 -req -in certs/server/server.csr \
  -CA certs/ca/ca.crt -CAkey certs/ca/ca.key \
  -CAcreateserial -out certs/server/server.crt \
  -days 365 -sha256

# Generate Client Certificate
python register_device.py register "example_device"
```

---

### 5. Docker Setup

#### Build Images:
```bash
# Build all services
docker-compose build

# Build specific service
docker-compose build flask_app
```

#### Start Services:
```bash
# Start all services
docker-compose up

# Start in detached mode
docker-compose up -d

# Start specific service
docker-compose up flask_app
```

#### View Logs:
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f flask_app

# Last 100 lines
docker-compose logs --tail=100 flask_app
```

#### Stop Services:
```bash
# Stop services
docker-compose stop

# Stop and remove containers
docker-compose down

# Stop and remove volumes (WARNING: deletes data)
docker-compose down -v
```

---

## 🔒 Security Configuration

### 1. Generate Strong SECRET_KEY:
```bash
python3 -c 'import secrets; print(secrets.token_hex(32))'
# Output: a5f8c3e2b1d9f4a6e7c8b2d3f4a5e6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3
```

### 2. Change Default Passwords:
```bash
# Edit .env file:
MONGO_ROOT_PASSWORD=<your-strong-password-here>
SECRET_KEY=<generated-secret-key>
```

### 3. Configure CORS:
```bash
# For development (allow all)
CORS_ORIGINS=*

# For production (specific domains)
CORS_ORIGINS=https://app.example.com,https://admin.example.com
```

### 4. Enable HTTPS:
```bash
# In production, use real SSL certificates
# Update nginx.conf with your certificates

# For development, use self-signed certificates
./generate_certs.sh
```

---

## 🧪 Testing

### Run All Tests:
```bash
# Backend unit tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=. --cov-report=html

# Frontend tests (if configured)
npm test
```

### Manual Testing:
```bash
# Test API endpoints
curl http://localhost:5000/health
curl http://localhost:5000/api/logs?limit=10

# Test with mTLS
curl -X POST https://localhost/api/logs \
  --cert certs/clients/example_device/client.crt \
  --key certs/clients/example_device/client.key \
  --cacert certs/ca.crt \
  -H "Content-Type: application/json" \
  -d '{"username":"test","event_type":"file_access","details":"Test log"}'
```

---

## 🐛 Troubleshooting

### Common Issues:

#### 1. Port Already in Use:
```bash
# Check what's using port 5000
lsof -i :5000  # Mac/Linux
netstat -ano | findstr :5000  # Windows

# Change port in .env
API_PORT=5001
```

#### 2. MongoDB Connection Failed:
```bash
# Check if MongoDB is running
docker ps | grep mongo

# Check MongoDB logs
docker logs insider-threat-mongo

# Restart MongoDB
docker-compose restart mongo
```

#### 3. Permission Denied (Linux):
```bash
# Fix certificate permissions
chmod +x generate_certs.sh
chmod 600 certs/server/server.key
chmod 644 certs/server/server.crt
```

#### 4. Module Not Found (Python):
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt

# Check virtual environment is activated
which python  # Should show venv path
```

#### 5. npm install Fails:
```bash
# Clear cache
npm cache clean --force

# Delete node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

#### 6. Docker Build Fails:
```bash
# Clear Docker cache
docker system prune -a

# Rebuild without cache
docker-compose build --no-cache
```

---

## 🔄 Updates & Maintenance

### Update Dependencies:

#### Backend:
```bash
# Update all packages
pip install --upgrade -r requirements.txt

# Update specific package
pip install --upgrade flask
```

#### Frontend:
```bash
# Update all packages
npm update

# Update specific package
npm install react@latest

# Check for outdated packages
npm outdated
```

### Database Maintenance:
```bash
# Backup MongoDB
docker exec insider-threat-mongo mongodump --out /backup

# Restore MongoDB
docker exec insider-threat-mongo mongorestore /backup

# Compact database
docker exec -it insider-threat-mongo mongosh
> use insider_threat_db
> db.runCommand({ compact: 'logs' })
```

---

## 📊 Monitoring

### Health Checks:
```bash
# API health
curl http://localhost:5000/health

# Docker container health
docker ps

# Check logs
tail -f logs/app.log
tail -f logs/error.log
tail -f logs/security.log
```

### Performance Monitoring:
```bash
# Docker stats
docker stats

# Database stats
docker exec -it insider-threat-mongo mongosh
> db.stats()
> db.logs.stats()
```

---

## 🚀 Deployment

### Development Environment:
```bash
# Use docker-compose
docker-compose up

# Access:
# - Frontend: http://localhost:5173
# - Backend: http://localhost:5000
```

### Staging/Production:
```bash
# Update .env for production
FLASK_ENV=production
FLASK_DEBUG=false
SESSION_COOKIE_SECURE=true

# Build and deploy
docker-compose -f docker-compose.yml up -d --build

# Run health checks
./health_check.sh  # Create this script
```

---

## 📚 Next Steps

After installation:

1. ✅ Review [IMPROVEMENTS.md](./IMPROVEMENTS.md) for backend details
2. ✅ Read [FRONTEND_IMPROVEMENTS.md](./FRONTEND_IMPROVEMENTS.md) for UI components
3. ✅ Check [QUICKSTART_NEW_FEATURES.md](./QUICKSTART_NEW_FEATURES.md) for usage
4. ✅ Deploy to staging environment
5. ✅ Run security scan
6. ✅ Perform load testing
7. ✅ Train your team
8. ✅ Deploy to production

---

## 📞 Support

### Documentation:
- README.md - Original project docs
- IMPROVEMENTS.md - Backend improvements
- FRONTEND_IMPROVEMENTS.md - Frontend components
- QUICKSTART_NEW_FEATURES.md - Usage examples
- ENTERPRISE_UPGRADE_COMPLETE.md - Summary

### Getting Help:
- GitHub Issues - Bug reports
- GitHub Discussions - Questions
- Email - Technical support

---

## ✅ Installation Checklist

- [ ] Prerequisites installed (Docker, Node.js, Python)
- [ ] Repository cloned
- [ ] .env file created and configured
- [ ] Backend dependencies installed
- [ ] Frontend dependencies installed
- [ ] Certificates generated
- [ ] Docker services started
- [ ] Health check passed
- [ ] Sample data loaded
- [ ] Tests run successfully
- [ ] Frontend accessible
- [ ] Backend API working
- [ ] MongoDB connected
- [ ] Documentation reviewed

---

**Happy Deploying! 🎉**

For questions or issues, please refer to the troubleshooting section above or create a GitHub issue.
