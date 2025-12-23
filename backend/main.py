from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from backend.services.factcheck import google_fact_check
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

load_dotenv()

# Initialize Rate Limiter
limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Secure CORS
origins = [
    "http://127.0.0.1:8000",
    "http://127.0.0.1:5500", # Common VS Code Live Server
    "https://fpulse.vercel.app",
    "https://fpulse-backend.onrender.com"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins, # RESTRICTED ORIGINS
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"], # ONLY ALLOW NEEDED METHODS
    allow_headers=["*"],
)

class NewsInput(BaseModel):
    text: str = Field(..., min_length=10, max_length=5000, description="News text to verify")

@app.get("/")
def root():
    return {"message": "AntiGravity AI backend running (Secure)"}

@app.post("/check-text")
@limiter.limit("5/minute") # Rate Limit: 5 requests per minute per IP
def check_text(request: Request, data: NewsInput):
    return google_fact_check(data.text)
