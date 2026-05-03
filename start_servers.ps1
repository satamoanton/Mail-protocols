#!/usr/bin/env pwsh
# PowerShell script to start all mail servers and the GUI client
# Runs on Windows with PowerShell

param(
    [switch]$WithGUI = $false,
    [switch]$NoGUI = $false
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting Mail Servers..." -ForegroundColor Cyan
Write-Host "======================" -ForegroundColor Cyan

# Function to start a server in a new window
function Start-Server {
    param(
        [string]$ServerName,
        [string]$ScriptFile
    )
    
    Write-Host "Starting $ServerName..." -ForegroundColor Green
    
    $fullPath = Join-Path $scriptDir $ScriptFile
    
    # Start in a new PowerShell window
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$scriptDir'; python '$fullPath'"
    
    Start-Sleep -Seconds 1
}

# Start all servers
Start-Server "SMTP Server (port 2525)" "smtp_server.py"
Start-Server "POP3 Server (port 1110)" "pop3_server.py"
Start-Server "IMAP Server (port 1143)" "imap_server.py"

# Start GUI if requested (default is yes, unless -NoGUI is specified)
if (-not $NoGUI) {
    Write-Host "Starting Mail Client GUI..." -ForegroundColor Green
    $fullPath = Join-Path $scriptDir "mail_client_gui.py"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$scriptDir'; python '$fullPath'"
}

Write-Host ""
Write-Host "All servers started!" -ForegroundColor Cyan
Write-Host "======================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Server Information:" -ForegroundColor Yellow
Write-Host "  SMTP Server: localhost:2525"
Write-Host "  POP3 Server: localhost:1110"
Write-Host "  IMAP Server: localhost:1143"
Write-Host ""
Write-Host "Default Credentials:" -ForegroundColor Yellow
Write-Host "  Username: testuser@example.com"
Write-Host "  Password: password"
Write-Host ""

if ($NoGUI) {
    Write-Host "GUI client not started (use -WithGUI flag or omit -NoGUI to start it)" -ForegroundColor Yellow
} else {
    Write-Host "GUI client should open in a new window" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Press Ctrl+C in any server window to stop it" -ForegroundColor Yellow
