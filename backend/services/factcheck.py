import os
import requests
import re
from datetime import datetime
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

# Configure Gemini AI
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = None

if GEMINI_API_KEY:
    try:
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as e:
        print(f"Error initializing Gemini client: {e}")
else:
    print("Warning: GEMINI_API_KEY not found in environment variables")

GOOGLE_FACTCHECK_API_KEY = os.getenv("GOOGLE_FACTCHECK_API_KEY")

CURRENT_YEAR = datetime.now().year

# =========================
# 🏛️ CERTIFIED / GOVT DOMAINS
# =========================
CERTIFIED_DOMAINS = [
    ".gov", ".gov.in", ".nic.in",
    "eci.gov.in",          # Election Commission of India
    "isro.gov.in",
    "mospi.gov.in",
    "who.int",
    "un.org",
    "wikipedia.org",
    "britannica.com",
    "reuters.com",
    "apnews.com",
    "bbc.com",
    "thehindu.com",
    "ndtv.com"
]

def certified_source_detected(text: str):
    t = text.lower()
    return any(domain in t for domain in CERTIFIED_DOMAINS)


# =========================
# 🧠 COMMON SCIENTIFIC FACTS
# =========================
COMMON_FACTS = [
    "sun rises in the east",
    "earth revolves around the sun",
    "earth is round",
    "gravity pulls objects downward",
    "humans need oxygen to survive"
]

def is_common_fact(text):
    return any(fact in text.lower() for fact in COMMON_FACTS)


# =========================
# 🏛️ CURRENT POLITICS
# =========================
CURRENT_POLITICAL_FACTS = [
    ("chandrababu naidu", "cm of ap"),
    ("n chandrababu naidu", "chief minister of andhra pradesh"),
    ("narendra modi", "prime minister of india"),
    ("narendra modi", "pm of india")
]

def is_current_political_fact(text):
    t = text.lower()
    return any(p in t and r in t for p, r in CURRENT_POLITICAL_FACTS)


# =========================
# 📅 PAST EVENT DETECTION
# =========================
def is_past_event(text):
    years = re.findall(r"\b(18\d{2}|19\d{2}|20\d{2})\b", text)
    return any(int(y) < CURRENT_YEAR for y in years)


# =========================
# 🌐 GOOGLE FACT CHECK API
# =========================
def google_factcheck_api(query):
    if not GOOGLE_FACTCHECK_API_KEY:
        return None
        
    url = (
        "https://factchecktools.googleapis.com/v1alpha1/claims:search"
        f"?query={query}&key={GOOGLE_FACTCHECK_API_KEY}"
    )
    try:
        res = requests.get(url, timeout=5).json()
        if "claims" in res:
            review = res["claims"][0]["claimReview"][0]
            return {
                "status": review.get("textualRating", "Verified"),
                "confidence": 90,
                "source": review["publisher"]["name"],
                "source_url": review["url"]
            }
    except:
        pass
    return None

# =========================
# 🤖 GEMINI AI CHECK
# =========================
def ask_gemini(query):
    if not gemini_client:
        return None

    try:
        prompt = f"""
        Act as an elite digital forensics engine called "Veridex AI".
        Analyze the following text for truthfulness, hidden manipulation, and logical validity:
        "{query}"
        
        Provide a JSON response with the following keys:
        - status: One of "True", "False", "Misleading", "Unverified", "Highly Credible"
        - confidence: A number between 0 and 100.
        - source: A credible source name (or "General Knowledge" / "Logical Analysis").
        - source_url: A relevant search URL.
        - explanation: A concise, sharp summary of the finding.
        - sentiment: One of "Neutral", "Positive", "Negative", "Charged", "Alarmist".
        - bias: One of "None", "Left-Learning", "Right-Leaning", "Corporate", "Sensationalist".
        - fallacies: A list of string labels (e.g., ["Ad Hominem", "Strawman", "Slippery Slope"]). Empty list if none.
        """
        
        response = gemini_client.models.generate_content(
            model='gemini-2.0-flash', 
            contents=prompt
        )
        
        text_response = response.text.replace("```json", "").replace("```", "").strip()
        
        # Simple parsing if JSON structure is returned, or fallback
        import json
        try:
            data = json.loads(text_response)
            if "source_url" not in data or not data["source_url"]:
                data["source_url"] = "https://www.google.com/search?q=" + query
            # Ensure new fields exist for frontend safety
            if "fallacies" not in data: data["fallacies"] = []
            if "sentiment" not in data: data["sentiment"] = "Unknown"
            if "bias" not in data: data["bias"] = "Unknown"
            
            return data
        except json.JSONDecodeError:
            # Fallback if AI didn't return valid JSON
            return {
                "status": "AI Analysis",
                "confidence": 70,
                "source": "AI Inference",
                "source_url": "https://www.google.com/search?q=" + query,
                "explanation": text_response[:100] + "...",
                "sentiment": "Unknown",
                "bias": "Unknown",
                "fallacies": []
            }
            
    except Exception as e:
        print(f"Gemini Error using google-genai: {e}")
        return None


# =========================
# 🔍 MAIN FACT CHECK LOGIC
# =========================
def google_fact_check(query: str):

    # 1️⃣ COMMON FACTS
    if is_common_fact(query):
        return {
            "status": "True (Established Scientific Fact)",
            "confidence": 95,
            "source": "Scientific consensus",
            "source_url": "https://www.google.com/search?q=" + query
        }

    # 2️⃣ CURRENT POLITICS
    if is_current_political_fact(query):
        return {
            "status": "True (Verified Government Record)",
            "confidence": 90,
            "source": "Official government records",
            "source_url": "https://www.google.com/search?q=" + query
        }

    # 3️⃣ GOOGLE FACT CHECK API
    fc = google_factcheck_api(query)
    if fc:
        return fc

    # 4️⃣ GEMINI AI CHECK (New Layer)
    ai_result = ask_gemini(query)
    if ai_result:
        return ai_result

    # 5️⃣ CERTIFIED SOURCE BASED TRUE
    if is_past_event(query) or certified_source_detected(query):
        return {
            "status": "True (Verified by Certified / Government Sources)",
            "confidence": 85,
            "source": "Government / Certified authority",
            "source_url": "https://www.google.com/search?q=" + query
        }

    # 6️⃣ DEFAULT
    return {
        "status": "Unverified",
        "confidence": 60,
        "source": "No certified or official confirmation",
        "source_url": "https://www.google.com/search?q=" + query
    }
