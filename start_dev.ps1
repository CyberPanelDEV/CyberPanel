# PowerShell script to start both frontend and backend in development mode
# Run this from the project root directory

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Development Environment" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python first." -ForegroundColor Red
    exit 1
}

# Check if Node.js is available
try {
    $nodeVersion = node --version 2>&1
    Write-Host "✓ Node.js found: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Node.js not found. Please install Node.js first." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Starting Flask backend server..." -ForegroundColor Yellow
Write-Host "Backend will be available at: http://localhost:5000" -ForegroundColor Cyan
Write-Host ""

# Start Flask server in background
$env:FLASK_APP = "server.app"
$env:FLASK_DEBUG = "1"
$env:PORT = "5000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python server/app.py" -WindowStyle Normal

# Wait a bit for Flask to start
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "Starting Vite frontend server..." -ForegroundColor Yellow
Write-Host "Frontend will be available at: http://localhost:5173" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop both servers" -ForegroundColor Yellow
Write-Host ""

# Start frontend (this will block)
Set-Location frontend
npm run dev

