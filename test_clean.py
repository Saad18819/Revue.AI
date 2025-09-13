import requests

# Test the upload endpoint
url = "http://localhost:8000/upload-pdf/"

# Create test content
test_content = """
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

# Save as text file
with open("test_startup.txt", "w", encoding="utf-8") as f:
    f.write(test_content)

try:
    with open("test_startup.txt", "rb") as f:
        files = {"file": ("test_startup.txt", f, "text/plain")}
        response = requests.post(url, files=files, timeout=120)
    
    print("Status Code:", response.status_code)
    
    if response.status_code == 200:
        result = response.json()
        print("✅ Upload successful!")
        print("Analysis:")
        print(result.get("analysis", "No analysis found"))
    else:
        print("❌ Upload failed:")
        print(response.text)
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
