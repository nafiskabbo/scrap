# Web Scraper for Public Websites using Python

A scalable Python web scraper that extracts data from public websites and exports to Excel. Includes autocomplete functionality to merge scraped data with existing datasets.

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run a quick demo (scrapes 10 books)
python main.py demo

# Scrape all books
python main.py scrape

# Scrape with a limit
python main.py scrape --limit 100
```

## 📋 Features

- **Scalable Architecture**: Handles small to large datasets (tested up to 1000 pages)
- **Rate Limiting**: Polite scraping with configurable delays
- **Retry Logic**: Automatic retries for failed requests
- **Concurrent Scraping**: Optional multi-threaded scraping for speed
- **Checkpoint/Resume**: Automatically saves progress to resume interrupted scrapes
- **Excel Export**: Formatted Excel output with proper column widths and styling
- **Data Autocomplete**: Merge scraped data with existing Excel files

## 📁 Project Structure

```
scrap/
├── main.py              # CLI entry point
├── requirements.txt     # Python dependencies
├── README.md            # This file
├── scraper/             # Core scraper module
│   ├── __init__.py
│   ├── config.py        # Configuration settings
│   ├── scraper.py       # Main scraper class
│   ├── parsers.py       # HTML parsing functions
│   └── utils.py         # Utility functions
└── data/                # Output directory
    └── books_scraped.xlsx
```

## 🔧 Usage

### Scrape Command

```bash
# Scrape all books (default)
python main.py scrape

# Limit number of books
python main.py scrape --limit 50

# Use multiple workers for faster scraping
python main.py scrape --workers 5

# Custom output file
python main.py scrape --output my_books.xlsx

# Adjust delay between requests
python main.py scrape --delay 1.0

# Start fresh (ignore checkpoint)
python main.py scrape --fresh
```

### Autocomplete Command

Merge scraped data with an existing Excel file that has partial information:

```bash
# Basic usage
python main.py autocomplete my_existing_data.xlsx

# Specify output file
python main.py autocomplete input.xlsx --output completed.xlsx

# Match on a different column
python main.py autocomplete input.xlsx --match-column upc
```

### Demo Command

Quick test to verify the scraper is working:

```bash
python main.py demo
```

## 📊 Output Format

The Excel file includes these columns:

| Column | Description |
|--------|-------------|
| title | Book title |
| price | Price in GBP |
| price_excl_tax | Price excluding tax |
| price_incl_tax | Price including tax |
| tax | Tax amount |
| availability | In stock / Out of stock |
| stock_count | Number of items available |
| rating | Star rating (1-5) |
| category | Book category |
| upc | Universal Product Code |
| product_type | Type of product |
| description | Full book description |
| image_url | URL to book cover image |
| book_url | URL to book detail page |

## ⚙️ Configuration

Edit `scraper/config.py` to customize:

```python
REQUEST_DELAY = 0.5      # Seconds between requests
MAX_RETRIES = 3          # Retry attempts for failed requests
MAX_WORKERS = 5          # Concurrent workers (when enabled)
BATCH_SIZE = 100         # Checkpoint interval
```

## 🔄 Scaling to Larger Datasets

For scraping 700k+ pages:

1. **Enable concurrent workers**: `--workers 5`
2. **Use checkpoints**: Automatically enabled, resumes on failure
3. **Increase batch size**: Edit `BATCH_SIZE` in config
4. **Consider proxies**: Add proxy rotation in config (not included)
5. **Use database storage**: For very large datasets, modify `utils.py` to use SQLite

## 📝 Sample Website

This scraper is configured for [books.toscrape.com](https://books.toscrape.com), a sandbox site designed for web scraping practice. It contains ~1,000 books across 50 categories.

To adapt for a different website:
1. Update `BASE_URL` in `config.py`
2. Modify parsers in `parsers.py` to match the new HTML structure
3. Update `EXCEL_COLUMNS` in `config.py`

## ⚠️ Important Notes

- Always respect `robots.txt` and Terms of Service
- Use appropriate delays to avoid overloading servers
- This is for educational/demonstration purposes
- For production use, consider using official APIs when available

## Contribution
- Please create pull request to contribute

## 📄 License

MIT License - feel free to use and modify as needed.
