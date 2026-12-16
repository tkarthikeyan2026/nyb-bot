import os
from pathlib import Path
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")


BASE_DIR = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
KNOWLEDGE_FILE = KNOWLEDGE_DIR / "knowledge.json"

NYB_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "NYB_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
HF_SPACE_ID = os.getenv("HF_SPACE_ID", "karthikeyan270/nybbbot").strip()
HF_SPACE_TOKEN = os.getenv("HF_SPACE_TOKEN", "").strip()
HF_REQUEST_TIMEOUT_SECONDS = float(os.getenv("HF_REQUEST_TIMEOUT_SECONDS", "60"))
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
CRAWL_MAX_PAGES = int(os.getenv("CRAWL_MAX_PAGES", "30"))
CRAWL_TIMEOUT_SECONDS = float(os.getenv("CRAWL_TIMEOUT_SECONDS", "12"))

