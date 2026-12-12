@echo off
setlocal
cd /d "%~dp0"
set "SRC=D:\YWC21\ywc21-hackathon-lat\public\models"
if not exist "models" mkdir "models"
for %%F in (simple_room.glb personal_room.glb template_room.glb) do (
  if exist "%SRC%\%%F" (
    if exist "models\%%F" (
      echo Already present: models\%%F -- preserved
    ) else (
      copy "%SRC%\%%F" "models\%%F" >nul
      if errorlevel 1 (echo Copy failed: %%F) else (echo Copied: %%F)
    )
  ) else (
    echo Missing source: %SRC%\%%F
  )
)
echo Ready. Run START_LOCALHOST.bat to open the planner.
pause
