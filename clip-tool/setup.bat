@echo off
cd /d "%~dp0"
where py >nul 2>nul || winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
where ffmpeg >nul 2>nul || winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
where py >nul 2>nul || goto reopen
where ffmpeg >nul 2>nul || goto reopen
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
echo.
echo Setup OK. Drag a video file onto clip.bat.
pause
exit /b 0
:reopen
echo.
echo Installed. Close this window and run setup.bat once more.
pause
exit /b 0
:failed
echo.
echo Setup failed. Copy the messages above and ask Claude.
pause
exit /b 1
