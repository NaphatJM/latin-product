@echo off
setlocal
cd /d "%~dp0"
set "SRC=D:\YWC21\ywc21-hackathon-lat\public\assets"
if not exist "assets" mkdir "assets"
for %%F in (table.jpg chair.jpg bed.webp template.png) do (
 if exist "%SRC%\%%F" (
  if exist "assets\%%F" (echo Already exists: %%F -- preserved) else (
   copy "%SRC%\%%F" "assets\%%F" >nul
   if errorlevel 1 (echo Copy failed: %%F) else (echo Copied: %%F)
  )
 ) else (echo Missing source: %SRC%\%%F)
)
echo Open the MVP with START_LOCALHOST.bat.
pause
