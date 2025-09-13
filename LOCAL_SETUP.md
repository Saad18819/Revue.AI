# 🚀 Revue.ai Local Development Setup

## Quick Start

### 1. Environment Setup
```bash
# Copy the environment template
copy env.example .env

# Edit .env and add your Google Gemini API key
# Get your API key from: https://makersuite.google.com/app/apikey
```

### 2. Run the Application
```bash
# Double-click the launch script
launch_local.bat
```

Or run manually:

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Node.js dependencies
cd frontend
npm install
cd ..

# Start backend (Terminal 1)
python main.py

# Start frontend (Terminal 2)
cd frontend
npm start
```

## Access Points

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Features

- ✅ PDF document analysis
- ✅ CSV feedback analysis
- ✅ Google Forms integration
- ✅ AI-powered insights
- ✅ Analysis history
- ✅ Real-time processing

## Troubleshooting

### Backend Issues
- Check if port 8000 is available
- Verify Python dependencies are installed
- Check .env file for API key

### Frontend Issues
- Check if port 3000 is available
- Verify Node.js dependencies are installed
- Check browser console for errors

### Connection Issues
- Use the "Test Connection" button in the frontend
- Check if both servers are running
- Verify CORS settings in main.py

## Development Notes

- Backend runs on FastAPI with Uvicorn
- Frontend runs on React with Create React App
- Database: SQLite (startup_analyzer.db)
- AI: Google Gemini API
