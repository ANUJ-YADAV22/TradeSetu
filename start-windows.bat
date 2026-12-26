@echo off
setlocal
cd /d "%~dp0\backend"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
  echo Python not found. Install Python 3.12 and try again.
  pause
  exit /b 1
)
if not exist ".env" copy ".env.example" ".env" >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check connectivity.
  pause
  exit /b 1
)
echo.
echo TradeSetu: open http://127.0.0.1:8000 in your browser
echo API documentation: http://127.0.0.1:8000/docs
echo Press Ctrl+C to stop the server.
".venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000
pause
