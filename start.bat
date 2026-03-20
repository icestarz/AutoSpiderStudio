@echo off
echo Starting AutoSpider Studio...
echo.

echo Starting backend on port 8000...
start cmd /k "cd /d %~dp0backend && pip install -r requirements.txt > nul 2>&1 && uvicorn main:app --reload --port 8000"

timeout /t 5 /nobreak > nul

echo Starting frontend on port 3000...
start cmd /k "cd /d %~dp0frontend && npm install > nul 2>&1 && npm run dev"

echo.
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
echo.
pause
