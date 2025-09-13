@echo off
echo 🚀 Setting up GitHub repository for Revue.ai...

echo.
echo 📋 Please follow these steps:
echo.
echo 1. Go to https://github.com and sign in
echo 2. Click "New repository"
echo 3. Name: revue-ai
echo 4. Description: AI-powered platform to help startups make data-driven decisions
echo 5. Make it Public (for free hosting)
echo 6. DON'T initialize with README
echo 7. Click "Create repository"
echo.
echo 8. Copy the repository URL (it will look like: https://github.com/YOUR_USERNAME/revue-ai.git)
echo.
set /p REPO_URL="Enter your GitHub repository URL: "

if "%REPO_URL%"=="" (
    echo ❌ No URL provided. Please run this script again.
    pause
    exit /b 1
)

echo.
echo 🔗 Connecting to GitHub repository...
git remote add origin %REPO_URL%
git branch -M main
git push -u origin main

if %errorlevel% equ 0 (
    echo.
    echo ✅ Successfully pushed to GitHub!
    echo.
    echo 🌐 Next steps:
    echo 1. Deploy backend to Render: https://render.com
    echo 2. Deploy frontend to Vercel: https://vercel.com
    echo 3. See DEPLOYMENT_STEPS.md for detailed instructions
    echo.
) else (
    echo.
    echo ❌ Failed to push to GitHub. Please check your repository URL and try again.
    echo.
)

pause
