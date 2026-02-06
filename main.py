#!/usr/bin/env python3
"""
Web Scraper CLI - Main entry point.

Usage:
    python main.py scrape [--limit N] [--workers N]
    python main.py autocomplete <input_file>
    python main.py --help
"""
import argparse
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from scraper.config import DATA_DIR, OUTPUT_FILE
from scraper.scraper import BookScraper
from scraper.utils import (
    load_existing_excel,
    merge_data,
    save_to_excel,
    setup_logging,
    validate_data,
)


def cmd_scrape(args):
    """Handle the scrape command."""
    logger = setup_logging("main")
    
    logger.info("=" * 50)
    logger.info("Books to Scrape - Web Scraper")
    logger.info("=" * 50)
    
    scraper = BookScraper(
        delay=args.delay,
        max_workers=args.workers,
        verbose=not args.quiet
    )
    
    # Run the scraper
    books = scraper.scrape_all_books(limit=args.limit, resume=not args.fresh)
    
    # Export to Excel
    output_path = args.output or OUTPUT_FILE
    scraper.export_to_excel(output_path)
    
    # Print stats
    stats = scraper.get_stats()
    logger.info("-" * 50)
    logger.info(f"Scraping Complete!")
    logger.info(f"  Books scraped: {stats['total_scraped']}")
    logger.info(f"  Categories: {stats['categories']}")
    logger.info(f"  Output file: {output_path}")
    logger.info("-" * 50)


def cmd_autocomplete(args):
    """Handle the autocomplete command."""
    logger = setup_logging("main")
    
    input_path = Path(args.input_file)
    output_path = Path(args.output) if args.output else DATA_DIR / "merged_output.xlsx"
    
    logger.info("=" * 50)
    logger.info("Data Autocomplete")
    logger.info("=" * 50)
    
    # Load existing data
    logger.info(f"Loading existing data from: {input_path}")
    existing_df = load_existing_excel(input_path)
    logger.info(f"  Found {len(existing_df)} records")
    
    # Scrape fresh data
    logger.info("Scraping website for complete data...")
    scraper = BookScraper(delay=0.5, verbose=not args.quiet)
    scraped_data = scraper.scrape_all_books()
    
    # Merge data
    logger.info("Merging data...")
    merged_df = merge_data(
        scraped_data,
        existing_df,
        match_column=args.match_column
    )
    
    # Save merged data
    merged_data = merged_df.to_dict("records")
    validated = validate_data(merged_data)
    save_to_excel(validated, output_path)
    
    logger.info("-" * 50)
    logger.info(f"Autocomplete Complete!")
    logger.info(f"  Original records: {len(existing_df)}")
    logger.info(f"  Output file: {output_path}")
    logger.info("-" * 50)


def cmd_demo(args):
    """Quick demo to test the scraper."""
    logger = setup_logging("main")
    
    logger.info("Running demo scrape (first 10 books)...")
    
    scraper = BookScraper(delay=0.3, verbose=True)
    books = scraper.scrape_all_books(limit=10)
    
    # Print sample data
    print("\n" + "=" * 60)
    print("SAMPLE SCRAPED DATA")
    print("=" * 60)
    
    for i, book in enumerate(books[:3], 1):
        print(f"\nBook {i}:")
        print(f"  Title: {book.get('title', 'N/A')}")
        print(f"  Price: £{book.get('price', 0):.2f}")
        print(f"  Rating: {book.get('rating', 0)}/5 stars")
        print(f"  Category: {book.get('category', 'N/A')}")
        print(f"  Stock: {book.get('stock_count', 0)} available")
    
    # Export
    output_path = DATA_DIR / "demo_output.xlsx"
    scraper.export_to_excel(output_path)
    
    print(f"\nDemo complete! Output saved to: {output_path}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Web Scraper for books.toscrape.com (and similar sites)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py scrape                    # Scrape all books
  python main.py scrape --limit 100        # Scrape first 100 books
  python main.py scrape --workers 5        # Use 5 concurrent workers
  python main.py autocomplete input.xlsx   # Merge with existing data
  python main.py demo                      # Quick demo (10 books)
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Scrape command
    scrape_parser = subparsers.add_parser("scrape", help="Scrape books from the website")
    scrape_parser.add_argument(
        "--limit", "-l",
        type=int,
        default=None,
        help="Maximum number of books to scrape (default: all)"
    )
    scrape_parser.add_argument(
        "--workers", "-w",
        type=int,
        default=1,
        help="Number of concurrent workers (default: 1)"
    )
    scrape_parser.add_argument(
        "--delay", "-d",
        type=float,
        default=0.5,
        help="Delay between requests in seconds (default: 0.5)"
    )
    scrape_parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output Excel file path"
    )
    scrape_parser.add_argument(
        "--fresh",
        action="store_true",
        help="Start fresh, ignore any checkpoint"
    )
    scrape_parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress progress output"
    )
    
    # Autocomplete command
    auto_parser = subparsers.add_parser(
        "autocomplete",
        help="Merge scraped data with existing Excel file"
    )
    auto_parser.add_argument(
        "input_file",
        type=str,
        help="Path to existing Excel file with partial data"
    )
    auto_parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file path (default: data/merged_output.xlsx)"
    )
    auto_parser.add_argument(
        "--match-column", "-m",
        type=str,
        default="title",
        help="Column to match records on (default: title)"
    )
    auto_parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress progress output"
    )
    
    # Demo command
    demo_parser = subparsers.add_parser("demo", help="Run a quick demo scrape")
    
    args = parser.parse_args()
    
    if args.command == "scrape":
        cmd_scrape(args)
    elif args.command == "autocomplete":
        cmd_autocomplete(args)
    elif args.command == "demo":
        cmd_demo(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
