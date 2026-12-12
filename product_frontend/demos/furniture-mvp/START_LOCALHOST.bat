@echo off
cd /d "%~dp0"
echo Habitat Room Planner - open http://127.0.0.1:8080/
echo Press Ctrl+C to stop the server.
where py >nul 2>nul
if %errorlevel% equ 0 (
    py -3 -m http.server 8080 --bind 127.0.0.1
) else (
    python -m http.server 8080 --bind 127.0.0.1
)
pause
