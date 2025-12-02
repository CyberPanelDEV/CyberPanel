# Setup Windows Firewall for Insider Threat Server
# Run this script as Administrator

Write-Host "Checking for existing firewall rules for port 443..." -ForegroundColor Cyan

# Check if rule already exists
$existingRule = Get-NetFirewallRule -DisplayName "Insider Threat Server - HTTPS" -ErrorAction SilentlyContinue

if ($existingRule) {
    Write-Host "✓ Firewall rule already exists!" -ForegroundColor Green
    Get-NetFirewallRule -DisplayName "Insider Threat Server - HTTPS" | Format-Table -Property DisplayName, Enabled, Direction, Action
} else {
    Write-Host "Creating firewall rule for port 443..." -ForegroundColor Yellow

    # Create inbound rule for HTTPS (443)
    New-NetFirewallRule `
        -DisplayName "Insider Threat Server - HTTPS" `
        -Description "Allow inbound HTTPS connections for Insider Threat Detection Server" `
        -Direction Inbound `
        -Protocol TCP `
        -LocalPort 443 `
        -Action Allow `
        -Profile Any `
        -Enabled True

    Write-Host "✓ Firewall rule created successfully!" -ForegroundColor Green
}

Write-Host ""
Write-Host "Checking for existing firewall rules for port 5000..." -ForegroundColor Cyan

# Also add rule for port 5000 (API direct access)
$existingRule5000 = Get-NetFirewallRule -DisplayName "Insider Threat Server - API" -ErrorAction SilentlyContinue

if ($existingRule5000) {
    Write-Host "✓ Firewall rule already exists!" -ForegroundColor Green
    Get-NetFirewallRule -DisplayName "Insider Threat Server - API" | Format-Table -Property DisplayName, Enabled, Direction, Action
} else {
    Write-Host "Creating firewall rule for port 5000..." -ForegroundColor Yellow

    New-NetFirewallRule `
        -DisplayName "Insider Threat Server - API" `
        -Description "Allow inbound connections for Insider Threat Detection Server API" `
        -Direction Inbound `
        -Protocol TCP `
        -LocalPort 5000 `
        -Action Allow `
        -Profile Any `
        -Enabled True

    Write-Host "✓ Firewall rule created successfully!" -ForegroundColor Green
}

Write-Host ""
Write-Host "Testing if ports are listening..." -ForegroundColor Cyan
Write-Host "Port 443:" -NoNewline
$test443 = Test-NetConnection -ComputerName localhost -Port 443 -InformationLevel Quiet -WarningAction SilentlyContinue
if ($test443) { Write-Host " ✓ Listening" -ForegroundColor Green } else { Write-Host " ✗ Not listening" -ForegroundColor Red }

Write-Host "Port 5000:" -NoNewline
$test5000 = Test-NetConnection -ComputerName localhost -Port 5000 -InformationLevel Quiet -WarningAction SilentlyContinue
if ($test5000) { Write-Host " ✓ Listening" -ForegroundColor Green } else { Write-Host " ✗ Not listening" -ForegroundColor Red }

Write-Host ""
Write-Host "Firewall setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Your Kali VM at 192.168.1.2 should now be able to connect" -ForegroundColor Cyan
Write-Host "Test from Kali VM: curl -k https://192.168.1.8:443/health" -ForegroundColor White
