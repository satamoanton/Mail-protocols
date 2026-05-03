@echo off
REM Batch script to start all mail servers on Windows
REM Opens each server in its own command window

setlocal enabledelayedexpansion

echo.
echo ===========================
echo Starting Mail Servers...
echo ===========================
echo.

REM Get the directory of this script
set "SCRIPT_DIR=%~dp0"

echo Starting SMTP Server (port 2525)...
start "SMTP Server" cmd /k "cd /d "%SCRIPT_DIR%" && python smtp_server.py"
timeout /t 1 /nobreak > nul

echo Starting POP3 Server (port 1110)...
start "POP3 Server" cmd /k "cd /d "%SCRIPT_DIR%" && python pop3_server.py"
timeout /t 1 /nobreak > nul

echo Starting IMAP Server (port 1143)...
start "IMAP Server" cmd /k "cd /d "%SCRIPT_DIR%" && python imap_server.py"
timeout /t 1 /nobreak > nul

echo Starting Mail Client GUI...
start "Mail Client GUI" cmd /k "cd /d "%SCRIPT_DIR%" && python mail_client_gui.py"
timeout /t 1 /nobreak > nul

echo.
echo ===========================
echo All servers started!
echo ===========================
echo.
echo Server Information:
echo   SMTP Server: localhost:2525
echo   POP3 Server: localhost:1110
echo   IMAP Server: localhost:1143
echo.
echo Default Credentials:
echo   Username: testuser@example.com
echo   Password: password
echo.
echo GUI client should open in new windows.
echo Close any server window to stop it.
echo.
pause
