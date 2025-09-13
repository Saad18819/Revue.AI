@echo off
echo ========================================
echo    Revue.ai Local Development Setup
echo ========================================
echo.

REM Check if .env file exists
if not exist ".env" (
    echo WARNING: .env file not found!
    echo.
    echo Please create a .env file with your Google API key:
    echo 1. Copy env.example to .env
    echo 2. Add your Google Gemini API key
    echo 3. Run this script again
    echo.
    echo Press any key to continue anyway (will use fallback mode)...
    pause >nul
) else (
    echo ✅ Environment file found
)

echo.
echo Step 1: Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Failed to install Python dependencies
    pause
    exit /b 1
)

echo.
echo Step 2: Installing Node.js dependencies...
cd frontend
npm install
if %errorlevel% neq 0 (
    echo Failed to install Node.js dependencies
    pause
    exit /b 1
)
cd ..

echo.
echo Step 3: Starting Backend Server...
echo Backend will be available at: http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo.
start "Revue.ai Backend" cmd /k "python main.py"

echo Waiting 5 seconds for backend to start...
timeout /t 5 /nobreak >nul

echo.
echo Step 4: Starting Frontend Server...
echo Frontend will be available at: http://localhost:3000
echo.
cd frontend
start "Revue.ai Frontend" cmd /k "npm start"
cd ..

echo.
echo ========================================
echo    Both servers are starting!
echo ========================================
echo.
echo Frontend: http://localhost:3000
echo Backend:  http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo The website will open automatically in your browser.
echo.
echo Press any key to exit this launcher...
pause >nul
