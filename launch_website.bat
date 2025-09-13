@echo off
echo Starting Revue.ai Website...
echo.

echo Starting Backend Server...
start "Backend Server" cmd /k "cd /d "C:\Users\saad\Saved Games\Revue.ai" && python main.py"

echo Waiting 3 seconds for backend to start...
timeout /t 3 /nobreak >nul

echo Starting Frontend Server...
start "Frontend Server" cmd /k "cd /d "C:\Users\saad\Saved Games\Revue.ai\frontend" && npm start"

echo.
echo ✅ Both servers are starting!
echo 🌐 Frontend will open at: http://localhost:3000
echo 🔧 Backend API at: http://localhost:8000
echo.
echo Press any key to exit...
pause >nul

