import os

from dotenv import load_dotenv

load_dotenv()

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")
MISTRAL_MODEL = os.getenv("MISTRAL_MODEL", "mistral-medium-latest")
MISTRAL_BASE_URL = os.getenv("MISTRAL_BASE_URL", "https://api.mistral.ai")
DB_PATH = os.getenv("DB_PATH", "prix_mini.db")

try:
    CHECK_INTERVAL_HOURS = max(1, int(os.getenv("CHECK_INTERVAL_HOURS", "24")))
except ValueError:
    CHECK_INTERVAL_HOURS = 24

try:
    MAX_OFFERS_PER_CONDITION = max(1, int(os.getenv("MAX_OFFERS_PER_CONDITION", "5")))
except ValueError:
    MAX_OFFERS_PER_CONDITION = 5

SITES = ["ebay.fr", "leboncoin.fr", "amazon.fr"]
