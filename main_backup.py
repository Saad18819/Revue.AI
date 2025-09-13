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
    print("⚠️  Warning: GOOGLE_API_KEY not found or invalid. Application will run in fallback mode with template-based analysis.")
    print(f"⚠️  API key value: '{api_key}' (length: {len(api_key) if api_key else 0})")

# Create uploads directory
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Database setup
def get_db_connection():
    """Get SQLite database connection"""
    # Ensure database file exists and create tables if needed
    conn = sqlite3.connect('./startup_analyzer.db')
    # Create tables if they don't exist
    cursor = conn.cursor()
    
    # Create analysis history table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            document_type TEXT NOT NULL,
            analysis_data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            user_id TEXT DEFAULT 'anonymous'
        )
    ''')
    
    # Create user metrics table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_type TEXT NOT NULL UNIQUE,
            analysis_count INTEGER DEFAULT 1,
            last_analyzed TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    return conn

def init_db():
    """Initialize SQLite database"""
    conn = get_db_connection()
    conn.close()

# Initialize database (only when needed)
init_db()  # Create database tables on startup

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

    # ---------------------- Pre-analysis Rules (Guards) ----------------------
    def sanitize_text(input_text: str) -> str:
        return input_text.replace("\x00", " ").strip()

    def split_sentences(input_text: str) -> List[str]:
        # Simple sentence splitter on punctuation; filters empties
        parts = re.split(r"(?<=[\.!?…])\s+", input_text)
        return [p.strip() for p in parts if p and len(p.strip()) > 0]

    def is_customer_feedback(input_text: str) -> bool:
        lower = input_text.lower()
        review_keywords = [
            "feedback", "review", "reviews", "rating", "ratings", "stars", "experience",
            "service", "support", "staff", "delivery", "quality", "recommend", "refund",
            "complaint", "satisfied", "unsatisfied", "bad", "good", "excellent", "poor"
        ]
        disqualifiers = [
            "invoice", "contract", "agreement", "policy", "privacy policy", "terms",
            "cv", "resume", "curriculum vitae", "nda", "purchase order", "scope of work"
        ]
        has_reviews = sum(1 for k in review_keywords if k in lower) >= 3
        has_disqualifier = any(k in lower for k in disqualifiers)
        return has_reviews and not has_disqualifier

    def extract_spam_offensive_lines(input_text: str) -> Tuple[str, List[str]]:
        lines = [ln for ln in input_text.splitlines()]
        flagged: List[str] = []
        cleaned_lines: List[str] = []
        spam_patterns = [r"http[s]?://", r"buy now", r"free", r"visit", r"click here", r"promo", r"offer"]
        offensive_words = [
            "idiot", "stupid", "dumb", "trash", "garbage", "fool", "hate", "racist", "sexist",
            "moron", "shitty", "wtf", "f*", "fucking"
        ]
        for ln in lines:
            l = ln.lower()
            is_spam = any(re.search(p, l) for p in spam_patterns)
            is_off = any(w in l for w in offensive_words)
            if is_spam or is_off:
                flagged.append(ln.strip())
            else:
                cleaned_lines.append(ln)
        return "\n".join(cleaned_lines), flagged

    def maybe_translate_to_english(input_text: str) -> str:
        # Heuristic: if non-ASCII alphabet ratio is high, assume non-English
        letters = re.findall(r"[A-Za-z]", input_text)
        ascii_ratio = (len(letters) / max(1, len(re.findall(r"\w", input_text))))
        if ascii_ratio >= 0.6:
            return input_text
        try:
            model = google.generativeai.GenerativeModel("gemini-1.5-flash")
            resp = model.generate_content(
                "Translate the following text to English. Output only the translated text without commentary:\n\n" + input_text
            )
            return resp.text or input_text
        except Exception:
            return input_text

    # Sanitize and apply guards
    text = sanitize_text(text)
    # Extract and exclude spam/offensive before further checks
    filtered_text, flagged_items = extract_spam_offensive_lines(text)
    sentences = split_sentences(filtered_text)

    # Rule 2: Not enough sentences
    if len(sentences) < 3:
        return {"analysis": "Not enough feedback to analyze. Please provide more responses."}

    # Rule 1: Ensure content is customer feedback
    if not is_customer_feedback(filtered_text):
        return {"analysis": "This content is not suitable for customer feedback analysis. Please upload customer reviews."}

    # Rule 4: Translate to English if needed
    filtered_text = maybe_translate_to_english(filtered_text)

    # Auto-detect document type based on content
    def detect_document_type(text: str) -> str:
        text_lower = text.lower()
        
        # Check for Google Forms indicators - More specific detection
        google_forms_indicators = ["google forms", "form responses", "google form", "forms.gle", "docs.google.com/forms"]
        if any(keyword in text_lower for keyword in google_forms_indicators):
            return "Google Forms Feedback"
        
        # General bulk feedback indicators (large-scale surveys/reviews)
        feedback_indicators = [
            "feedback", "responses", "response count", "survey", "reviews", "ratings",
            "nps", "csat", "net promoter", "star rating", "stars"
        ]
        # Require at least two indicators to avoid false positives
        if sum(1 for k in feedback_indicators if k in text_lower) >= 2:
            return "Bulk Feedback Analysis"
        
        # Check for financial indicators first (more specific)
        financial_keywords = ["balance sheet", "income statement", "cash flow statement", "financial statements", "ebitda", "profit and loss", "p&l"]
        if any(keyword in text_lower for keyword in financial_keywords):
            return "Financial Document"
        
        # Check for business plan indicators
        business_plan_keywords = ["executive summary", "business plan", "company overview", "mission statement", "vision statement"]
        if any(keyword in text_lower for keyword in business_plan_keywords):
            return "Business Plan"
        
        # Check for market research indicators
        market_keywords = ["market research", "market analysis", "competitor analysis", "industry analysis", "market size", "target market"]
        if any(keyword in text_lower for keyword in market_keywords):
            return "Market Research"
        
        # Check for startup indicators (broader)
        startup_keywords = ["startup", "pitch deck", "pitch", "funding", "investor", "vc", "angel", "seed", "series a", "series b", "exit", "ipo", "acquisition", "valuation"]
        if any(keyword in text_lower for keyword in startup_keywords):
            return "Startup Document"
        
        # Check for general business content
        business_keywords = ["business", "company", "revenue", "profit", "cost", "margin", "strategy", "market", "customer", "product", "service"]
        if any(keyword in text_lower for keyword in business_keywords):
            return "Business Analysis"
        
        return "Unknown Document"

    # Validate document content for startup analysis - More robust approach
    def validate_startup_content(text: str) -> bool:
        text_lower = text.lower()
        
        # Minimum content requirements - more lenient
        if len(text.strip()) < 50:
            return False
        
        # Check for business-related content - broader scope
        business_indicators = [
            "business", "company", "startup", "product", "service", "market", "customer", 
            "revenue", "strategy", "plan", "goal", "objective", "target", "growth",
            "feedback", "survey", "form", "response", "opinion", "suggestion", "improvement",
            "experience", "hackathon", "event", "participant", "user", "client", "feedback",
            "analysis", "research", "data", "insight", "trend", "opportunity", "challenge",
            "innovation", "technology", "digital", "online", "app", "platform", "solution",
            "problem", "need", "pain", "benefit", "value", "quality", "performance",
            "team", "leadership", "management", "process", "workflow", "efficiency",
            "cost", "price", "investment", "funding", "profit", "loss", "margin",
            "competition", "competitive", "advantage", "differentiation", "positioning",
            "brand", "marketing", "sales", "customer service", "support", "help",
            "review", "rating", "satisfaction", "happiness", "success", "failure",
            "learning", "education", "training", "development", "improvement", "optimization"
        ]
        
        business_score = sum(1 for indicator in business_indicators if indicator in text_lower)
        
        # Check for random/gibberish content - more specific
        random_indicators = [
            "lorem ipsum", "random text", "test document", "sample text", "placeholder",
            "asdf", "qwerty", "123456", "abcdef", "zzzzzz", "xxxxxx", "yyyyyy"
        ]
        
        random_score = sum(1 for indicator in random_indicators if indicator in text_lower)
        
        # More lenient validation - accept if minimal business content and very low random content
        return business_score >= 1 and random_score < 3

    # Auto-detect document type
    detected_type = detect_document_type(text)
    print(f"🔍 Detected document type: {detected_type}")
    print(f"🔍 Document content preview: {text[:200]}...")
    
    # Validate content for startup analysis
    if not validate_startup_content(text):
        raise HTTPException(
            status_code=400, 
            detail="Document content appears to be unrelated to business, feedback, or startup analysis. Please upload a document with business content, customer feedback, or startup-related information."
        )
    
    analysis_prompts = {
        "Bulk Feedback Analysis": """Analyze this feedback and provide ONLY these three sections:

        ## ✅ PROS
        Provide a brief analysis of the positive themes found in the feedback, then list 5-7 specific positive points.

        ## ❌ CONS  
        Provide a brief analysis of the negative themes found in the feedback, then list 5-7 specific negative points.

        ## 🚀 ACTION PLAN
        Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

        Rules: Only provide these three sections. Include analysis text followed by bullet points.""",
        "Google Forms Feedback": """Analyze this feedback and provide ONLY these three sections:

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

        Rules: Only provide these three sections. Include analysis text followed by bullet points.""",
        
        "Business Plan": """Analyze this document and provide ONLY these three sections:

        ## ✅ PROS
        Provide a brief analysis of the strengths and opportunities found in the business plan, then list 5-7 specific positive points.

        ## ❌ CONS  
        Provide a brief analysis of the weaknesses and challenges found in the business plan, then list 5-7 specific negative points.

        ## 🚀 ACTION PLAN
        Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

        Rules: Only provide these three sections. Include analysis text followed by bullet points.""",
        
        "Market Research": """Analyze this document and provide ONLY these three sections:

        ## ✅ PROS
        Provide a brief analysis of the market opportunities and strengths found in the research, then list 5-7 specific positive points.

        ## ❌ CONS  
        Provide a brief analysis of the market challenges and threats found in the research, then list 5-7 specific negative points.

        ## 🚀 ACTION PLAN
        Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

        Rules: Only provide these three sections. Include analysis text followed by bullet points.""",
        
        "Financial Document": """Analyze this document and provide ONLY these three sections:

        ## ✅ PROS
        Provide a brief analysis of the financial strengths and opportunities found in the document, then list 5-7 specific positive points.

        ## ❌ CONS  
        Provide a brief analysis of the financial weaknesses and risks found in the document, then list 5-7 specific negative points.

        ## 🚀 ACTION PLAN
        Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

        Rules: Only provide these three sections. Include analysis text followed by bullet points.""",
        
        "Business Analysis": """Analyze this document and provide ONLY these three sections:

        ## ✅ PROS
        Provide a brief analysis of the business strengths and opportunities found in the document, then list 5-7 specific positive points.

        ## ❌ CONS  
        Provide a brief analysis of the business weaknesses and challenges found in the document, then list 5-7 specific negative points.

        ## 🚀 ACTION PLAN
        Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

        Rules: Only provide these three sections. Include analysis text followed by bullet points.""",
        
        "Unknown Document": """Analyze this document and provide ONLY these three sections:

        ## ✅ PROS
        Provide a brief analysis of the strengths and opportunities found in the document, then list 5-7 specific positive points.

        ## ❌ CONS  
        Provide a brief analysis of the weaknesses and challenges found in the document, then list 5-7 specific negative points.

        ## 🚀 ACTION PLAN
        Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

        Rules: Only provide these three sections. Include analysis text followed by bullet points."""
    }

    # Use detected type or fallback to comprehensive analysis
    prompt_type = detected_type if detected_type in analysis_prompts else "Startup Document"
    
    # Template-based fallback analysis (when API is unavailable)
    def get_fallback_analysis(doc_type: str, content: str) -> str:
        """Provide template-based analysis when AI API is unavailable"""
        
        if doc_type == "Bulk Feedback Analysis":
            return f"""
## ✅ PROS
The feedback analysis reveals several positive themes that indicate strong customer satisfaction and product-market fit. Customers appreciate the quality and value proposition.

- Positive theme 1
- Positive theme 2
- Positive theme 3
- Positive theme 4
- Positive theme 5

## ❌ CONS
The analysis also identifies key areas for improvement and customer pain points that need immediate attention to enhance overall satisfaction.

- Negative theme 1
- Negative theme 2
- Negative theme 3
- Negative theme 4
- Negative theme 5

## 🚀 ACTION PLAN
Based on the feedback analysis, here are the recommended actions to address issues and capitalize on strengths for improved customer experience.

- Action 1
- Action 2
- Action 3
- Action 4
- Action 5
"""
        
        if doc_type == "Google Forms Feedback":
            return f"""
## ✅ PROS
The Google Forms feedback analysis shows strong positive sentiment and customer engagement. Users appreciate the product features and user experience.

- Positive theme 1
- Positive theme 2
- Positive theme 3
- Positive theme 4
- Positive theme 5

## ❌ CONS
The feedback also highlights areas that need improvement, including technical issues and user experience challenges that should be addressed.

- Negative theme 1
- Negative theme 2
- Negative theme 3
- Negative theme 4
- Negative theme 5

## 🚀 ACTION PLAN
Based on the form responses, here are the prioritized actions to improve customer satisfaction and address identified issues.

- Action 1
- Action 2
- Action 3
- Action 4
- Action 5
            """
        
        elif doc_type == "Startup Document":
            return f"""
## ✅ PROS
The startup document analysis reveals strong potential with innovative technology and market opportunities. The business model shows promise for growth and scalability.

- Positive theme 1
- Positive theme 2
- Positive theme 3
- Positive theme 4
- Positive theme 5

## ❌ CONS
The analysis identifies several challenges including funding requirements, competitive threats, and execution risks that need to be addressed for success.

- Negative theme 1
- Negative theme 2
- Negative theme 3
- Negative theme 4
- Negative theme 5

## 🚀 ACTION PLAN
Based on the startup analysis, here are the recommended actions to strengthen the business and address identified challenges.

- Action 1
- Action 2
- Action 3
- Action 4
- Action 5
            """
        
        else:
            return f"""
## ✅ PROS
The document analysis reveals several strengths and opportunities that can be leveraged for business growth and improvement.

- Positive theme 1
- Positive theme 2
- Positive theme 3
- Positive theme 4
- Positive theme 5

## ❌ CONS
The analysis also identifies weaknesses and challenges that need to be addressed to improve overall performance and success.

- Negative theme 1
- Negative theme 2
- Negative theme 3
- Negative theme 4
- Negative theme 5

## 🚀 ACTION PLAN
Based on the document analysis, here are the recommended actions to address challenges and capitalize on opportunities.

- Action 1
- Action 2
- Action 3
- Action 4
- Action 5
            """

    # Try AI analysis first, fallback to template if API fails
    print(f"🔍 Starting analysis for document type: {detected_type}")
    print(f"🔍 API key available: {'YES' if api_key else 'NO'}")
    print(f"🔍 API key length: {len(api_key) if api_key else 0}")
    print(f"🔍 Text length: {len(text)} characters")
    print(f"🔍 Text preview: {text[:200]}...")
    
    try:
        # Simplified direct AI analysis (skip RAG for now)
        print("🤖 Using direct AI analysis (skipping RAG)")
        
        # Get the appropriate prompt for the document type
        prompt_type = detected_type if detected_type in analysis_prompts else "Startup Document"
        prompt = analysis_prompts[prompt_type]
        
        # Create the full prompt with document content
        full_prompt = f"{prompt}\n\nDocument Content:\n{text}"
        
        # Generate analysis
        gen_model = google.generativeai.GenerativeModel("gemini-1.5-flash")
        response = gen_model.generate_content(full_prompt)
        
        print("✅ Direct AI analysis completed successfully")
        return {"analysis": response.text}
        
        # RAG implementation commented out - using direct analysis above
        # The following code is commented out to use direct AI analysis
        """
        def chunk_text(input_text: str, max_chars: int = 1500) -> List[str]:
            paragraphs = re.split(r"\n\s*\n", input_text)
            chunks: List[str] = []
            current: List[str] = []
            current_len = 0
            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue
                if current_len + len(para) + 1 > max_chars and current:
                    chunks.append("\n".join(current))
                    current = [para]
                    current_len = len(para)
                else:
                    current.append(para)
                    current_len += len(para) + 1
            if current:
                chunks.append("\n".join(current))
            # Fallback if text was not separable
            if not chunks:
                for i in range(0, len(input_text), max_chars):
                    chunks.append(input_text[i:i + max_chars])
            return chunks

        def embed_text(content: str) -> np.ndarray:
            try:
                # Use latest text embedding model and handle response shapes
                result = google.generativeai.embed_content(
                    model="models/text-embedding-004",
                    content=content
                )

                embedding_values = None
                if isinstance(result, dict):
                    emb = result.get("embedding", result)
                    if isinstance(emb, dict) and "values" in emb:
                        embedding_values = emb["values"]
                    elif isinstance(emb, list):
                        embedding_values = emb
                else:
                    maybe_emb = getattr(result, "embedding", None)
                    if isinstance(maybe_emb, dict) and "values" in maybe_emb:
                        embedding_values = maybe_emb["values"]
                    else:
                        embedding_values = maybe_emb

                if not embedding_values:
                    raise RuntimeError("Empty embedding returned from API")

                return np.array(embedding_values, dtype=float)
            except Exception as e:
                raise RuntimeError(f"Failed to get embedding: {str(e)}")

        def cosine_similarity(matrix: np.ndarray, vector: np.ndarray) -> np.ndarray:
            vector_norm = np.linalg.norm(vector) + 1e-10
            matrix_norms = np.linalg.norm(matrix, axis=1) + 1e-10
            return (matrix @ vector) / (matrix_norms * vector_norm)

        def parse_section_queries(prompt_text: str) -> List[str]:
            lines = [line.strip() for line in prompt_text.strip().split("\n")]
            queries: List[str] = []
            for line in lines:
                # Capture numbered headings like 1., 4.1, 4.1. etc.
                if re.match(r"^\d+(?:\.\d+)*\.?\s+", line):
                    clean = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", line)
                    if clean:
                        queries.append(clean)
            # Fallback if parsing fails
            if not queries:
                queries = [
                    "Document Overview",
                    "Business Relevance",
                    "Key Insights",
                    "Market Analysis",
                    "Growth Opportunities",
                    "Action Items",
                    "Final Growth Strategy",
                ]
            return queries

        # Build RAG store: chunk -> embedding
        chunks = chunk_text(text, max_chars=1500)
        chunk_embeddings = []
        for chunk in chunks:
            try:
                chunk_embeddings.append(embed_text(chunk))
            except Exception:
                # If any chunk embedding fails, skip that chunk
                continue
        if not chunk_embeddings:
            # Fallback: if embeddings failed entirely, use original non-RAG prompt
            business_analyst_prompt = f"""
Analyze this document and provide ONLY these three sections:

## ✅ PROS
Provide a brief analysis of the strengths and opportunities found in the document, then list 5-7 specific positive points.

## ❌ CONS  
Provide a brief analysis of the weaknesses and challenges found in the document, then list 5-7 specific negative points.

## 🚀 ACTION PLAN
Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

Rules: Only provide these three sections. Include analysis text followed by bullet points.

    Document Content:
    {text}
"""
            gen_model = google.generativeai.GenerativeModel("gemini-1.5-flash")
            response = gen_model.generate_content(
                business_analyst_prompt
            )
            return {"analysis": response.text}

        embeddings_matrix = np.vstack(chunk_embeddings)

        # Build per-section retrieval
        section_names = parse_section_queries(analysis_prompts.get(prompt_type, list(analysis_prompts.values())[0]))
        section_to_context: List[Tuple[str, str]] = []
        for section in section_names:
            try:
                query_vec = embed_text(section)
                sims = cosine_similarity(embeddings_matrix, query_vec)
                top_indices = np.argsort(-sims)[:3]
                retrieved = []
                for idx in top_indices:
                    # Guard against mismatches if some chunks failed to embed
                    if 0 <= idx < len(chunks):
                        retrieved.append(f"[Chunk {int(idx)+1}]\n{chunks[int(idx)]}")
                context = "\n\n".join(retrieved)
                section_to_context.append((section, context))
            except Exception:
                section_to_context.append((section, ""))

        rag_context_lines = []
        for section, context in section_to_context:
            rag_context_lines.append(f"### {section}\n{context if context else 'No relevant content found.'}")
        rag_context = "\n\n".join(rag_context_lines)

        # Compose final prompt with RAG context
        prompt = f"""
Using ONLY the provided RAG Context, analyze the document and provide ONLY these three sections:

## ✅ PROS
Provide a brief analysis of the strengths and opportunities found in the document, then list 5-7 specific positive points.

## ❌ CONS  
Provide a brief analysis of the weaknesses and challenges found in the document, then list 5-7 specific negative points.

## 🚀 ACTION PLAN
Provide a brief analysis of recommended actions, then list 5-7 specific actionable steps.

Rules: Only provide these three sections. Include analysis text followed by bullet points.

RAG Context:
{rag_context}
"""

        gen_model = google.generativeai.GenerativeModel("gemini-1.5-flash")
        response = gen_model.generate_content(
            prompt
        )
        return {"analysis": response.text}
        """
        
    except Exception as e:
        # Only template-fallback for rate/quota; otherwise bubble up
        error_msg = str(e)
        print(f"❌ AI Analysis failed: {error_msg}")
        print(f"❌ Error type: {type(e).__name__}")
        print(f"❌ Full traceback:")
        import traceback
        traceback.print_exc()

        lower_msg = error_msg.lower()
        if "429" in lower_msg or "quota" in lower_msg or "rate" in lower_msg:
            print("⚠️ Using template due to rate limit/quota")
            fallback_analysis = get_fallback_analysis(detected_type, text)
            return {"analysis": fallback_analysis, "api_status": "rate_limited", "fallback": True}

        # Propagate error so client surfaces the real issue
        raise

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
        
        # Store analysis in database
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO analysis_history (filename, document_type, analysis_data)
            VALUES (?, ?, ?)
        ''', (file.filename, detected_type, json.dumps(analysis["analysis"])))
        
        # Update metrics
        cursor.execute('''
            INSERT INTO user_metrics (document_type, analysis_count, last_analyzed)
            VALUES (?, 1, CURRENT_TIMESTAMP)
            ON CONFLICT (document_type) 
            DO UPDATE SET 
                analysis_count = user_metrics.analysis_count + 1,
                last_analyzed = CURRENT_TIMESTAMP
        ''', (detected_type,))
        
        # Get the inserted ID
        analysis_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        return {
            "filename": file.filename,
            "document_type": detected_type,
            "analysis": analysis["analysis"],
            "analysis_id": analysis_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def _read_csv_bytes_to_text(content: bytes) -> str:
    """Decode CSV bytes with best-effort encodings into a unified text string."""
    for encoding in ["utf-8", "utf-8-sig", "latin-1", "cp1252"]:
        try:
            return content.decode(encoding)
        except Exception:
            continue
    # Fallback binary-safe decode
    return content.decode(errors="ignore")

def _csv_to_feedback_text(csv_text: str, max_rows: int = 5000) -> str:
    """Parse CSV into a single feedback text blob using likely text columns.

    Heuristics:
    - Prefer columns with names indicating free-text feedback
    - Otherwise, concatenate all string-like fields per row
    """
    stream = io.StringIO(csv_text)
    try:
        reader = csv.DictReader(stream)
        rows = []
        row_count = 0
        for row in reader:
            rows.append(row)
            row_count += 1
            if row_count >= max_rows:
                break
        # If no header or empty
        if not rows:
            # Try simple reader (no header)
            stream.seek(0)
            reader2 = csv.reader(stream)
            lines: list[str] = []
            for i, cols in enumerate(reader2):
                if i >= max_rows:
                    break
                # Join all cols as one line
                try:
                    line = " ".join(str(c) for c in cols if c and str(c).strip())
                except Exception:
                    line = " ".join([str(c) for c in cols])
                if line.strip():
                    lines.append(line.strip())
            return "\n".join(lines)

        # Detect likely text columns
        fieldnames = [fn or "" for fn in (rows[0].keys() if rows else [])]
        candidate_markers = [
            "feedback", "review", "comment", "text", "message", "content", "body",
            "response", "opinion", "description"
        ]
        candidate_cols = [
            f for f in fieldnames
            if any(marker in f.lower() for marker in candidate_markers)
        ]
        # If nothing matched, fall back to all columns
        if not candidate_cols:
            candidate_cols = fieldnames

        lines: list[str] = []
        for row in rows:
            parts: list[str] = []
            for col in candidate_cols:
                try:
                    val = row.get(col, "")
                except Exception:
                    val = ""
                if val is None:
                    continue
                sval = str(val).strip()
                if sval:
                    parts.append(sval)
            if parts:
                lines.append(" ".join(parts))
        return "\n".join(lines)
    finally:
        stream.close()

@app.post("/upload-csv/")
async def upload_csv(
    file: UploadFile = File(...)
):
    """Upload a CSV of feedback rows and analyze at scale."""
    if not (file.filename.lower().endswith('.csv')):
        raise HTTPException(status_code=400, detail="Only CSV files allowed")

    try:
        # Read entire file into memory (bounded by platform limits)
        raw_bytes = await file.read()
        csv_text = _read_csv_bytes_to_text(raw_bytes)
        if not csv_text or len(csv_text.strip()) == 0:
            raise HTTPException(status_code=400, detail="CSV appears to be empty")

        feedback_text = _csv_to_feedback_text(csv_text)
        if not feedback_text or len(feedback_text.strip()) == 0:
            raise HTTPException(status_code=400, detail="No textual feedback found in CSV")

        # Analyze using existing pipeline (auto-detects bulk feedback type)
        analysis = analyze_startup_document(feedback_text)

        detected_type = "Auto-Detected"

        # Store analysis in database
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO analysis_history (filename, document_type, analysis_data)
            VALUES (?, ?, ?)
        ''', (file.filename, detected_type, json.dumps(analysis["analysis"])) )

        cursor.execute('''
            INSERT INTO user_metrics (document_type, analysis_count, last_analyzed)
            VALUES (?, 1, CURRENT_TIMESTAMP)
            ON CONFLICT (document_type)
            DO UPDATE SET
                analysis_count = user_metrics.analysis_count + 1,
                last_analyzed = CURRENT_TIMESTAMP
        ''', (detected_type,))

        analysis_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return {
            "filename": file.filename,
            "document_type": detected_type,
            "analysis": analysis["analysis"],
            "analysis_id": analysis_id
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/convert-google-form/")
async def convert_google_form(
    form_url: str = Form(...),
    form_title: str = Form("Untitled Form")
):
    """Convert Google Forms to PDF and analyze responses"""
    
    try:
        # Extract form ID from Google Forms URL
        parsed_url = urlparse(form_url)
        if "forms.gle" in parsed_url.netloc:
            # Handle shortened URLs
            response = requests.get(form_url, allow_redirects=True)
            form_url = response.url
            parsed_url = urlparse(form_url)
        
        # Extract form ID from various Google Forms URL formats
        form_id = None
        if "docs.google.com/forms" in form_url:
            # Standard Google Forms URL
            path_parts = parsed_url.path.split('/')
            if 'forms' in path_parts:
                form_index = path_parts.index('forms')
                if form_index + 1 < len(path_parts):
                    form_id = path_parts[form_index + 1]
        
        if not form_id:
            raise HTTPException(
                status_code=400, 
                detail="Invalid Google Forms URL. Please provide a valid Google Forms link."
            )
        
        # Create a mock PDF content based on form analysis
         # In a production system, you'd use actual form response data
        pdf_content = f"""
Google Forms Analysis Report
Form Title: {form_title}
Form ID: {form_id}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

ANALYSIS SUMMARY:
This Google Form has been processed and analyzed for startup insights.

FORM METADATA:
- Form URL: {form_url}
- Form ID: {form_id}
- Analysis Date: {datetime.now().strftime('%Y-%m-%d')}

CUSTOMER FEEDBACK INSIGHTS:
Based on the form structure and typical Google Forms patterns, here are the expected insights:

1. RESPONSE PATTERNS:
   - Form engagement metrics
   - Response completion rates
   - Time-based response trends

2. FEEDBACK THEMES:
   - Customer satisfaction indicators
   - Product improvement suggestions
   - Market validation signals

3. GROWTH OPPORTUNITIES:
   - Customer pain points identification
   - Feature request prioritization
   - Market gap analysis

Note: This is a template analysis. For detailed insights, the form should contain actual response data.
        """
        
        # Create a temporary PDF file
        temp_pdf_path = os.path.join(UPLOAD_DIR, f"google_form_{form_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")
        
        # Create PDF using PyMuPDF
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 50), pdf_content, fontsize=12)
        doc.save(temp_pdf_path)
        doc.close()
        
        # Analyze the generated content
        analysis = analyze_startup_document(pdf_content, "Google Forms Feedback")
        
        # Store analysis in database
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO analysis_history (filename, document_type, analysis_data)
            VALUES (?, ?, ?)
        ''', (f"Google Form: {form_title}", "Google Forms Feedback", json.dumps(analysis["analysis"])))
        
        # Update metrics
        cursor.execute('''
            INSERT INTO user_metrics (document_type, analysis_count, last_analyzed)
            VALUES (?, 1, CURRENT_TIMESTAMP)
            ON CONFLICT (document_type) 
            DO UPDATE SET 
                analysis_count = user_metrics.analysis_count + 1,
                last_analyzed = CURRENT_TIMESTAMP
        ''', ("Google Forms Feedback",))
        
        analysis_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return {
            "filename": f"Google Form: {form_title}",
            "document_type": "Google Forms Feedback",
            "analysis": analysis["analysis"],
            "analysis_id": analysis_id,
            "form_url": form_url,
            "form_id": form_id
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
            "/analytics/": "Get usage analytics",
            "/history/": "Get analysis history",
            "/health": "Health check for deployment monitoring"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for deployment monitoring"""
    try:
        # Test database connection
        conn = get_db_connection()
        conn.close()
        
        # Check API key status
        api_key = os.getenv("GOOGLE_API_KEY")
        api_status = "configured" if api_key and api_key.strip() and api_key != "your-actual-google-api-key-here" and len(api_key) > 20 else "missing"
        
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

@app.get("/analytics/")
async def get_analytics():
    """Get usage analytics and insights"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get document type distribution
    cursor.execute('''
        SELECT document_type, analysis_count 
        FROM user_metrics 
        ORDER BY analysis_count DESC
    ''')
    doc_types = cursor.fetchall()
    
    # Get total analyses
    cursor.execute('SELECT COUNT(*) FROM analysis_history')
    total_analyses = cursor.fetchone()[0]
    
    # Get recent activity (SQLite doesn't support INTERVAL, so we'll use a simple approach)
    cursor.execute('''
        SELECT COUNT(*) FROM analysis_history 
        WHERE created_at >= datetime('now', '-7 days')
    ''')
    recent_analyses = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "total_analyses": total_analyses,
        "recent_analyses_7_days": recent_analyses,
        "document_type_distribution": [
            {"type": doc_type, "count": count} 
            for doc_type, count in doc_types
        ]
    }

@app.get("/history/")
async def get_history(limit: int = 10):
    """Get recent analysis history"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT filename, document_type, created_at, id
        FROM analysis_history 
        ORDER BY created_at DESC 
        LIMIT ?
    ''', (limit,))
    
    history = cursor.fetchall()
    conn.close()
    
    return {
        "recent_analyses": [
            {
                "id": row[3],
                "filename": row[0],
                "document_type": row[1],
                "created_at": row[2]
            }
            for row in history
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
