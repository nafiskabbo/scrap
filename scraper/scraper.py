"""
Main scraper class for extracting book data from books.toscrape.com.
Handles pagination, rate limiting, retries, and concurrent scraping.
"""
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from tqdm import tqdm

from .config import (
    BASE_URL,
    BATCH_SIZE,
    CATALOGUE_URL,
    CHECKPOINT_FILE,
    MAX_RETRIES,
    MAX_WORKERS,
    OUTPUT_FILE,
    REQUEST_DELAY,
    REQUEST_TIMEOUT,
    RETRY_DELAY,
    USER_AGENTS,
)
from .parsers import (
    parse_book_detail,
    parse_book_listing,
    parse_category_links,
    parse_pagination,
    parse_total_books,
)
from .utils import (
    clear_checkpoint,
    load_checkpoint,
    save_checkpoint,
    save_to_excel,
    setup_logging,
    validate_data,
)


class BookScraper:
    """
    Web scraper for books.toscrape.com.
    
    Features:
    - Pagination handling
    - Rate limiting (polite scraping)
    - Retry logic for failed requests
    - Concurrent scraping for large datasets
    - Checkpoint/resume capability
    """
    
    def __init__(
        self,
        delay: float = REQUEST_DELAY,
        max_workers: int = 1,
        verbose: bool = True
    ):
        """
        Initialize the scraper.
        
        Args:
            delay: Seconds between requests
            max_workers: Number of concurrent workers (1 = sequential)
            verbose: Enable progress output
        """
        self.delay = delay
        self.max_workers = max_workers
        self.verbose = verbose
        self.logger = setup_logging()
        self.session = self._create_session()
        self.scraped_data: List[Dict] = []
        self.processed_urls: set = set()
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with default headers."""
        session = requests.Session()
        session.headers.update({
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Connection": "keep-alive",
        })
        return session
    
    @retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_exponential(multiplier=RETRY_DELAY, min=1, max=60)
    )
    def _fetch_page(self, url: str) -> str:
        """
        Fetch a page with retry logic.
        
        Args:
            url: URL to fetch
            
        Returns:
            HTML content of the page
        """
        response = self.session.get(url, timeout=REQUEST_TIMEOUT)
        response.encoding = "utf-8"
        response.raise_for_status()
        return response.text
    
    def _polite_delay(self) -> None:
        """Add a delay between requests to be polite to the server."""
        time.sleep(self.delay)
    
    def get_all_categories(self) -> List[Dict[str, str]]:
        """
        Get all book category URLs from the homepage.
        
        Returns:
            List of category dictionaries with 'name' and 'url'
        """
        self.logger.info("Fetching category list...")
        html = self._fetch_page(BASE_URL)
        categories = parse_category_links(html, BASE_URL)
        self.logger.info(f"Found {len(categories)} categories")
        return categories
    
    def scrape_listing_page(self, url: str) -> List[Dict]:
        """
        Scrape a single listing page for book previews.
        
        Args:
            url: URL of the listing page
            
        Returns:
            List of book dictionaries with basic info
        """
        self._polite_delay()
        html = self._fetch_page(url)
        books = parse_book_listing(html, url)
        next_page = parse_pagination(html, url)
        
        return books, next_page
    
    def scrape_book_detail(self, book_url: str) -> Optional[Dict]:
        """
        Scrape detailed information from a book's page.
        
        Args:
            book_url: URL of the book detail page
            
        Returns:
            Dictionary with complete book details
        """
        if book_url in self.processed_urls:
            return None
        
        self._polite_delay()
        
        try:
            html = self._fetch_page(book_url)
            book = parse_book_detail(html, book_url)
            book["book_url"] = book_url
            self.processed_urls.add(book_url)
            return book
        except Exception as e:
            self.logger.error(f"Error scraping {book_url}: {e}")
            return None
    
    def scrape_all_books(
        self,
        limit: Optional[int] = None,
        resume: bool = True
    ) -> List[Dict]:
        """
        Scrape all books from the website.
        
        Args:
            limit: Maximum number of books to scrape (None = all)
            resume: Whether to resume from checkpoint
            
        Returns:
            List of all scraped book dictionaries
        """
        # Check for checkpoint
        if resume:
            checkpoint = load_checkpoint(CHECKPOINT_FILE)
            if checkpoint:
                self.logger.info(
                    f"Resuming from checkpoint: {checkpoint['data_count']} books already scraped"
                )
                self.scraped_data = checkpoint["data"]
                self.processed_urls = set(checkpoint["processed_urls"])
        
        self.logger.info("Starting full site scrape...")
        
        # Get all books from the main catalogue
        url = f"{CATALOGUE_URL}/page-1.html"
        all_book_urls = []
        
        # First, collect all book URLs from listing pages
        self.logger.info("Collecting book URLs from listing pages...")
        
        while url:
            try:
                self._polite_delay()
                html = self._fetch_page(url)
                books = parse_book_listing(html, url)
                
                for book in books:
                    if book.get("book_url") and book["book_url"] not in self.processed_urls:
                        all_book_urls.append(book["book_url"])
                
                url = parse_pagination(html, url)
                
                if limit and len(all_book_urls) + len(self.scraped_data) >= limit:
                    all_book_urls = all_book_urls[:limit - len(self.scraped_data)]
                    break
                    
            except Exception as e:
                self.logger.error(f"Error on listing page {url}: {e}")
                break
        
        self.logger.info(f"Found {len(all_book_urls)} new books to scrape")
        
        # Now scrape each book's detail page
        if self.max_workers > 1:
            self._scrape_concurrently(all_book_urls)
        else:
            self._scrape_sequentially(all_book_urls)
        
        # Clear checkpoint on success
        clear_checkpoint(CHECKPOINT_FILE)
        
        return self.scraped_data
    
    def _scrape_sequentially(self, book_urls: List[str]) -> None:
        """Scrape books one at a time with progress bar."""
        pbar = tqdm(book_urls, desc="Scraping books", disable=not self.verbose)
        
        for url in pbar:
            book = self.scrape_book_detail(url)
            if book:
                self.scraped_data.append(book)
                
                # Save checkpoint periodically
                if len(self.scraped_data) % BATCH_SIZE == 0:
                    save_checkpoint(
                        CHECKPOINT_FILE,
                        list(self.processed_urls),
                        self.scraped_data
                    )
    
    def _scrape_concurrently(self, book_urls: List[str]) -> None:
        """Scrape books using concurrent workers."""
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self.scrape_book_detail, url): url
                for url in book_urls
            }
            
            pbar = tqdm(
                as_completed(futures),
                total=len(futures),
                desc="Scraping books",
                disable=not self.verbose
            )
            
            for future in pbar:
                try:
                    book = future.result()
                    if book:
                        self.scraped_data.append(book)
                        
                        if len(self.scraped_data) % BATCH_SIZE == 0:
                            save_checkpoint(
                                CHECKPOINT_FILE,
                                list(self.processed_urls),
                                self.scraped_data
                            )
                except Exception as e:
                    self.logger.error(f"Error in concurrent scraping: {e}")
    
    def export_to_excel(self, output_path: Optional[str] = None) -> str:
        """
        Export scraped data to Excel file.
        
        Args:
            output_path: Custom output path (uses default if None)
            
        Returns:
            Path to the generated Excel file
        """
        output = output_path or OUTPUT_FILE
        validated_data = validate_data(self.scraped_data)
        save_to_excel(validated_data, output)
        self.logger.info(f"Exported {len(validated_data)} books to {output}")
        return str(output)
    
    def get_stats(self) -> Dict:
        """Get statistics about the scraping session."""
        return {
            "total_scraped": len(self.scraped_data),
            "processed_urls": len(self.processed_urls),
            "categories": len(set(b.get("category", "") for b in self.scraped_data)),
        }
