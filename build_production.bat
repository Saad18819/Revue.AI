@echo off
echo 🚀 Building Revue.ai for Production...

echo.
echo 📦 Building React Frontend...
cd frontend
call npm run build
if %errorlevel% neq 0 (
    echo ❌ Frontend build failed!
    pause
    exit /b 1
)
cd ..

echo.
echo ✅ Production build complete!
echo 📁 Frontend build files are in: frontend/build/
echo 🌐 Ready for deployment to Vercel, Netlify, or any static hosting service!

echo.
echo 📋 Next steps:
echo 1. Push to GitHub: git push origin main
echo 2. Deploy backend to Render using render.yaml
echo 3. Deploy frontend to Vercel/Netlify
echo.
pause
