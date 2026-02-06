"""
HTML parsing functions for the book scraper.
Uses BeautifulSoup to extract data from book listing and detail pages.
"""
import re
from typing import Dict, List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def parse_book_listing(html: str, base_url: str) -> List[Dict]:
    """
    Parse a book listing page and extract basic info for each book.
    
    Args:
        html: Raw HTML content of the listing page
        base_url: Base URL for constructing absolute URLs
        
    Returns:
        List of dictionaries with basic book information
    """
    soup = BeautifulSoup(html, "lxml")
    books = []
    
    for article in soup.select("article.product_pod"):
        book = {}
        
        # Title and URL
        title_elem = article.select_one("h3 a")
        if title_elem:
            book["title"] = title_elem.get("title", title_elem.text.strip())
            book["book_url"] = urljoin(base_url, title_elem.get("href", ""))
        
        # Price
        price_elem = article.select_one("p.price_color")
        if price_elem:
            book["price"] = clean_price(price_elem.text)
        
        # Availability
        avail_elem = article.select_one("p.availability")
        if avail_elem:
            book["availability"] = avail_elem.text.strip()
        
        # Rating
        star_elem = article.select_one("p.star-rating")
        if star_elem:
            book["rating"] = parse_rating(star_elem.get("class", []))
        
        # Image URL
        img_elem = article.select_one("img")
        if img_elem:
            book["image_url"] = urljoin(base_url, img_elem.get("src", ""))
        
        books.append(book)
    
    return books


def parse_book_detail(html: str, base_url: str) -> Dict:
    """
    Parse a book detail page and extract comprehensive information.
    
    Args:
        html: Raw HTML content of the book detail page
        base_url: Base URL for constructing absolute URLs
        
    Returns:
        Dictionary with all book details
    """
    soup = BeautifulSoup(html, "lxml")
    book = {}
    
    # Title
    title_elem = soup.select_one("div.product_main h1")
    if title_elem:
        book["title"] = title_elem.text.strip()
    
    # Price
    price_elem = soup.select_one("p.price_color")
    if price_elem:
        book["price"] = clean_price(price_elem.text)
    
    # Availability with stock count
    avail_elem = soup.select_one("p.availability")
    if avail_elem:
        avail_text = avail_elem.text.strip()
        book["availability"] = "In stock" if "In stock" in avail_text else "Out of stock"
        
        # Extract stock count
        stock_match = re.search(r"\((\d+)\s+available\)", avail_text)
        book["stock_count"] = int(stock_match.group(1)) if stock_match else 0
    
    # Rating
    star_elem = soup.select_one("p.star-rating")
    if star_elem:
        book["rating"] = parse_rating(star_elem.get("class", []))
    
    # Category (from breadcrumb)
    breadcrumb = soup.select("ul.breadcrumb li")
    if len(breadcrumb) >= 3:
        book["category"] = breadcrumb[2].text.strip()
    
    # Description
    desc_elem = soup.select_one("article.product_page > p")
    if desc_elem:
        book["description"] = desc_elem.text.strip()
    
    # Product Information Table
    table = soup.select_one("table.table-striped")
    if table:
        for row in table.select("tr"):
            header = row.select_one("th")
            value = row.select_one("td")
            if header and value:
                key = header.text.strip().lower().replace(" ", "_")
                val = value.text.strip()
                
                if key == "upc":
                    book["upc"] = val
                elif key == "product_type":
                    book["product_type"] = val
                elif key == "price_(excl._tax)":
                    book["price_excl_tax"] = clean_price(val)
                elif key == "price_(incl._tax)":
                    book["price_incl_tax"] = clean_price(val)
                elif key == "tax":
                    book["tax"] = clean_price(val)
    
    # Image URL
    img_elem = soup.select_one("div.item.active img")
    if img_elem:
        book["image_url"] = urljoin(base_url, img_elem.get("src", ""))
    
    return book


def parse_category_links(html: str, base_url: str) -> List[Dict[str, str]]:
    """
    Extract all category links from the sidebar.
    
    Args:
        html: Raw HTML content
        base_url: Base URL for constructing absolute URLs
        
    Returns:
        List of dictionaries with category name and URL
    """
    soup = BeautifulSoup(html, "lxml")
    categories = []
    
    # Categories are in the sidebar navigation
    nav = soup.select_one("div.side_categories ul.nav-list > li > ul")
    if nav:
        for link in nav.select("li a"):
            categories.append({
                "name": link.text.strip(),
                "url": urljoin(base_url, link.get("href", ""))
            })
    
    return categories


def parse_pagination(html: str, base_url: str) -> Optional[str]:
    """
    Get the URL of the next page if it exists.
    
    Args:
        html: Raw HTML content
        base_url: Base URL for constructing absolute URLs
        
    Returns:
        URL of next page or None if no more pages
    """
    soup = BeautifulSoup(html, "lxml")
    
    next_btn = soup.select_one("li.next a")
    if next_btn:
        return urljoin(base_url, next_btn.get("href", ""))
    
    return None


def parse_total_books(html: str) -> int:
    """
    Extract total number of books from results text.
    
    Args:
        html: Raw HTML content
        
    Returns:
        Total number of books
    """
    soup = BeautifulSoup(html, "lxml")
    
    results = soup.select_one("form.form-horizontal strong")
    if results:
        try:
            return int(results.text.strip())
        except ValueError:
            pass
    
    return 0


def clean_price(price_str: str) -> float:
    """
    Convert price string to float value.
    Handles currency symbols like £ and €.
    
    Args:
        price_str: Price string (e.g., "£51.77")
        
    Returns:
        Float price value
    """
    if not price_str:
        return 0.0
    
    # Keep only digits and decimal point to handle potential encoding issues
    cleaned = re.sub(r"[^0-9.]", "", price_str)
    
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def parse_rating(class_list: List[str]) -> int:
    """
    Convert star rating CSS class to numeric rating.
    
    Args:
        class_list: List of CSS classes from the star-rating element
        
    Returns:
        Numeric rating (1-5)
    """
    rating_map = {
        "One": 1,
        "Two": 2,
        "Three": 3,
        "Four": 4,
        "Five": 5
    }
    
    for cls in class_list:
        if cls in rating_map:
            return rating_map[cls]
    
    return 0
