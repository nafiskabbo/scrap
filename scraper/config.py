"""
Configuration settings for the web scraper.
"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"

# Target website settings
BASE_URL = "https://books.toscrape.com"
CATALOGUE_URL = f"{BASE_URL}/catalogue"

# Scraper settings
REQUEST_DELAY = 0.5  # Seconds between requests (be polite!)
REQUEST_TIMEOUT = 30  # Seconds before request times out
MAX_RETRIES = 3  # Number of retries for failed requests
RETRY_DELAY = 2  # Seconds between retries

# Concurrency settings (for scaling to larger sites)
MAX_WORKERS = 5  # Number of concurrent workers
BATCH_SIZE = 100  # Number of records to write per Excel batch

# Output settings
OUTPUT_FILE = DATA_DIR / "books_scraped.xlsx"
CHECKPOINT_FILE = DATA_DIR / "checkpoint.json"

# Logging settings
LOG_LEVEL = "INFO"
LOG_FILE = DATA_DIR / "scraper.log"

# User agent rotation (for larger scale scraping)
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]

# Excel column configuration
EXCEL_COLUMNS = [
    "title",
    "price",
    "price_excl_tax",
    "price_incl_tax",
    "tax",
    "availability",
    "stock_count",
    "rating",
    "category",
    "upc",
    "product_type",
    "description",
    "image_url",
    "book_url",
]

# Create data directory if it doesn't exist
os.makedirs(DATA_DIR, exist_ok=True)
