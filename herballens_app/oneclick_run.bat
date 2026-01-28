@echo off
REM One-click launcher for the GreenMed AI app
REM This accepts an optional URL-protocol argument and opens the frontend

cd /d "%~dp0"
echo Launching GreenMed AI via run_app.bat...
start "GreenMed AI Backend+Frontend" cmd /c ""%~dp0run_app.bat""

REM Give the backend a few seconds to start, then open the frontend in default browser
timeout /t 6 /nobreak > nul
start "" "http://localhost:8080"

exit /b 0
