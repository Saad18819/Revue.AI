@echo off
echo Loading environment variables from .env file...

REM Load environment variables from .env file
for /f "usebackq tokens=1,2 delims==" %%a in (".env") do (
    if not "%%a"=="" if not "%%a:~0,1%"=="#" (
        set "%%a=%%b"
        echo Set %%a=%%b
    )
)

echo.
echo Environment variables loaded successfully!
echo.
echo Current environment variables:
echo ================================
echo GOOGLE_API_KEY=%GOOGLE_API_KEY%
echo DATABASE_URL=%DATABASE_URL%
echo.
echo You can now run your Python application with: python main.py
echo.

