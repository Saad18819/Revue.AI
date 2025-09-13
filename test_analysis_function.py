#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the analysis function directly
from main import analyze_startup_document

# Test the analysis function
test_text = """
This is a test startup document for FoodieFinder app.

The app helps users find the best restaurants in their area based on reviews and ratings.

Strengths:
- Strong market demand for food discovery apps
- Experienced team with 5 years in mobile development
- Unique AI-powered recommendation algorithm
- Strong partnerships with major restaurant chains

Challenges:
- High competition from established players like Yelp and Google
- Need significant funding for marketing and development
- User acquisition costs are high in the food app market
- Technical challenges with real-time data integration

Action Plan:
- Secure $2M Series A funding within 6 months
- Launch MVP with core features in 3 months
- Partner with 100 restaurants in first year
- Implement user referral program to reduce acquisition costs
- Build strong social media presence
"""

print("Testing analysis function...")
print("=" * 50)

try:
    result = analyze_startup_document(test_text)
    print("✅ Analysis completed successfully!")
    print("Analysis Result:")
    print("=" * 50)
    print(result["analysis"])
    print("=" * 50)
except Exception as e:
    print(f"❌ Analysis failed: {e}")
    import traceback
    traceback.print_exc()

