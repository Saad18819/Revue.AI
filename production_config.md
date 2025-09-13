# 🚀 Production Configuration for Revue.ai

## Environment Variables for Production

### Frontend (Vercel/Netlify)
```
REACT_APP_API_URL=https://your-backend-url.onrender.com
GENERATE_SOURCEMAP=false
```

### Backend (Render/Railway)
```
GEMINI_API_KEY=your_google_gemini_api_key_here
```

## Build Commands

### Frontend
```bash
cd frontend
npm run build
```

### Backend
```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port $PORT
```

## Deployment URLs
- **Frontend**: `https://your-project.vercel.app`
- **Backend**: `https://your-project.onrender.com`

## Features Included
- ✅ AI-powered document analysis
- ✅ Modern SaaS interface with animations
- ✅ Gen-Z footer with founder showcase
- ✅ Authentication system
- ✅ Responsive design
- ✅ Grey-white theme with glassmorphism
