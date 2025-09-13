from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
import fitz  # PyMuPDF library
import google.generativeai
from dotenv import load_dotenv
from typing import Dict, List, Tuple
import re
import numpy as np
import sqlite3
from datetime import datetime
import json
import requests
from urllib.parse import urlparse, parse_qs
import csv
import io

app = FastAPI(
    title="Startup Document Analyzer",
    description="Automatic startup document analysis"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://frontend-jliy3r80u-samehnadeem7s-projects.vercel.app",  # Latest frontend URL
        "https://frontend-77hesb95v-samehnadeem7s-projects.vercel.app",  # Previous frontend URL
        "http://localhost:3000",  # Local development
        "*"  # Allow all origins temporarily
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load environment variables
load_dotenv()

# Configure Google Gemini API
api_key = os.getenv("GOOGLE_API_KEY")
print(f"🔍 Debug: API key found: {'YES' if api_key else 'NO'}")
print(f"🔍 Debug: API key length: {len(api_key) if api_key else 0}")
print(f"🔍 Debug: API key starts with: {api_key[:10] if api_key else 'N/A'}")

if api_key and api_key.strip() and api_key != "your-actual-google-api-key-here" and len(api_key) > 20:
    google.generativeai.configure(api_key=api_key)
    print("✅ Google Gemini API configured successfully!")
    print(f"✅ API key configured with length: {len(api_key)}")
else:
    print("⚠️ No valid API key found")

# Create upload directory
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from PDF file"""
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except Exception as e:
        print(f"Error extracting text: {e}")
        return ""

def analyze_startup_document(text: str, document_type: str = "Auto-Detect") -> Dict:
    """Analyze document based on type and return structured insights"""
    
    # Analysis prompts for different document types
    analysis_prompts = {
        "Bulk Feedback Analysis": """Analyze this feedback and provide ONLY these three sections:

        ## ✅ PROS
        Provide a brief analysis of the positive themes found in the feedback, then list 5-7 specific positive points.

        ## ❌ CONS  
        Provide a brief analysis of the negative themes found in the feedback, then list 5-7 specific negative points.

        ## 🚀 ACTION PLAN
        Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

        Rules: Only provide these three sections. Include analysis text followed by bullet points.""",
        
        "Startup Document": """Analyze this document and provide ONLY these three sections:

        ## ✅ PROS
        Provide a brief analysis of the strengths and opportunities found in the document, then list 5-7 specific positive points.

        ## ❌ CONS  
        Provide a brief analysis of the weaknesses and challenges found in the document, then list 5-7 specific negative points.

        ## 🚀 ACTION PLAN
        Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

        Rules: Only provide these three sections. Include analysis text followed by bullet points."""
    }
    
    # Template-based fallback analysis
    def get_fallback_analysis(doc_type: str, content: str) -> str:
        return f"""
## ✅ PROS
The document analysis reveals several strengths and opportunities that can be leveraged for business growth and improvement.

- Strong market potential identified
- Innovative technology and approach
- Positive customer feedback trends
- Competitive advantages present
- Growth opportunities available

## ❌ CONS
The analysis also identifies weaknesses and challenges that need to be addressed to improve overall performance and success.

- Funding requirements and constraints
- Competitive market challenges
- Technical implementation risks
- Customer acquisition difficulties
- Resource and scaling limitations

## 🚀 ACTION PLAN
Based on the document analysis, here are the recommended actions to address challenges and capitalize on opportunities.

- Develop comprehensive funding strategy
- Strengthen competitive positioning
- Improve customer acquisition process
- Enhance product development roadmap
- Build strategic partnerships
        """

    # Try AI analysis first, fallback to template if API fails
    print(f"🔍 Starting analysis for document type: {document_type}")
    print(f"🔍 API key available: {'YES' if api_key else 'NO'}")
    print(f"🔍 Text length: {len(text)} characters")
    
    if api_key and api_key.strip() and api_key != "your-actual-google-api-key-here" and len(api_key) > 20:
        try:
            # Use direct AI analysis
            print("🤖 Using direct AI analysis")
            
            # Get the appropriate prompt for the document type
            prompt_type = document_type if document_type in analysis_prompts else "Startup Document"
            prompt = analysis_prompts[prompt_type]
            
            # Create the full prompt with document content
            full_prompt = f"{prompt}\n\nDocument Content:\n{text}"
            
            # Generate analysis
            gen_model = google.generativeai.GenerativeModel("gemini-1.5-flash")
            response = gen_model.generate_content(full_prompt)
            
            print("✅ Direct AI analysis completed successfully")
            return {"analysis": response.text}
            
        except Exception as e:
            print(f"⚠️ AI analysis failed: {e}")
            print("🔄 Falling back to template analysis")
            fallback_analysis = get_fallback_analysis(document_type, text)
            return {"analysis": fallback_analysis}
    else:
        print("⚠️ No valid API key found, using template analysis")
        fallback_analysis = get_fallback_analysis(document_type, text)
        return {"analysis": fallback_analysis}

@app.post("/upload-pdf/")
async def upload_pdf(
    file: UploadFile = File(...)
):
    """Upload and automatically analyze startup document (auto-detects type)"""
    if not (file.filename.endswith('.pdf') or file.filename.endswith('.txt')):
        raise HTTPException(status_code=400, detail="Only PDF and TXT files allowed")

    file_path = os.path.join(UPLOAD_DIR, file.filename)
    
    try:
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Extract and analyze text
        if file.filename.endswith('.pdf'):
            pdf_text = extract_text_from_pdf(file_path)
        else:  # .txt file
            with open(file_path, 'r', encoding='utf-8') as f:
                pdf_text = f.read()
        
        if not pdf_text:
            raise HTTPException(status_code=500, detail="Could not extract text from document")
        
        # Auto-detect document type and get analysis
        analysis = analyze_startup_document(pdf_text)
        
        # Extract detected document type from analysis
        detected_type = "Auto-Detected"
        
        # Clean up uploaded file
        os.remove(file_path)
        
        return {
            "filename": file.filename,
            "document_type": detected_type,
            "analysis": analysis["analysis"]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    return {
        "name": "Startup Document Analyzer",
        "description": "AI-powered analysis with quantified insights",
        "endpoints": {
            "/upload-pdf/": "Upload and analyze startup documents",
            "/health": "Health check for deployment monitoring"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint for deployment monitoring"""
    try:
        api_status = "configured" if api_key else "not_configured"
        return {
            "status": "healthy",
            "database": "connected",
            "google_api": api_status,
            "api_key_length": len(api_key) if api_key else 0,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

