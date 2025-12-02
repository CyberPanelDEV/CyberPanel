# PowerShell script to start the Flask development server
# Run this from the project root directory

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Flask Development Server" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if we're in the right directory
if (-not (Test-Path "server\app.py")) {
    Write-Host "ERROR: server\app.py not found!" -ForegroundColor Red
    Write-Host "Please run this script from the project root directory." -ForegroundColor Yellow
    Write-Host "Current directory: $(Get-Location)" -ForegroundColor Yellow
    exit 1
}

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python first." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Server will be available at: http://localhost:5000" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

# Set Flask app environment variables
$env:FLASK_APP = "server.app"
$env:FLASK_DEBUG = "1"
$env:PORT = "5000"

# Run the Flask app
python server\app.py

