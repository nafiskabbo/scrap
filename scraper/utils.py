"""
Utility functions for data export, import, and manipulation.
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils.dataframe import dataframe_to_rows

from .config import EXCEL_COLUMNS, LOG_FILE, LOG_LEVEL


def setup_logging(name: str = "scraper") -> logging.Logger:
    """
    Configure and return a logger instance.
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL))
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%H:%M:%S"
    )
    console_handler.setFormatter(console_format)
    
    # File handler
    file_handler = logging.FileHandler(LOG_FILE)
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler.setFormatter(file_format)
    
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger


def save_to_excel(
    data: List[Dict],
    output_path: Path,
    sheet_name: str = "Books"
) -> None:
    """
    Save scraped data to a formatted Excel file.
    
    Args:
        data: List of book dictionaries
        output_path: Path to save the Excel file
        sheet_name: Name of the worksheet
    """
    # Create DataFrame with proper column order
    df = pd.DataFrame(data)
    
    # Reorder columns to match config
    columns = [col for col in EXCEL_COLUMNS if col in df.columns]
    df = df[columns]
    
    # Create workbook with formatting
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    
    # Define styles
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_border = Border(
        bottom=Side(style="medium", color="000000")
    )
    cell_alignment = Alignment(wrap_text=True, vertical="top")
    
    # Write headers
    for col_idx, column in enumerate(columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=column.replace("_", " ").title())
        cell.font = header_font
        cell.fill = header_fill
        cell.border = header_border
        cell.alignment = Alignment(horizontal="center", vertical="center")
    
    # Write data rows
    for row_idx, row_data in enumerate(dataframe_to_rows(df, index=False, header=False), 2):
        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = cell_alignment
    
    # Auto-adjust column widths
    for col_idx, column in enumerate(columns, 1):
        max_length = len(column)
        for row in ws.iter_rows(min_row=2, min_col=col_idx, max_col=col_idx):
            for cell in row:
                if cell.value:
                    max_length = max(max_length, min(len(str(cell.value)), 50))
        ws.column_dimensions[ws.cell(1, col_idx).column_letter].width = max_length + 2
    
    # Freeze header row
    ws.freeze_panes = "A2"
    
    # Add metadata sheet
    meta_ws = wb.create_sheet("Metadata")
    meta_ws["A1"] = "Scrape Information"
    meta_ws["A1"].font = Font(bold=True, size=14)
    meta_ws["A3"] = "Date:"
    meta_ws["B3"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    meta_ws["A4"] = "Total Books:"
    meta_ws["B4"] = len(data)
    meta_ws["A5"] = "Source:"
    meta_ws["B5"] = "books.toscrape.com"
    
    # Save workbook
    wb.save(output_path)


def load_existing_excel(input_path: Path) -> pd.DataFrame:
    """
    Load an existing Excel file for data merging.
    
    Args:
        input_path: Path to the Excel file
        
    Returns:
        DataFrame with the existing data
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Excel file not found: {input_path}")
    
    return pd.read_excel(input_path)


def merge_data(
    scraped_data: List[Dict],
    existing_df: pd.DataFrame,
    match_column: str = "title"
) -> pd.DataFrame:
    """
    Merge scraped data with existing data based on a matching column.
    
    This is used for the autocomplete feature - filling in missing data
    from the scraped results.
    
    Args:
        scraped_data: List of scraped book dictionaries
        existing_df: DataFrame with existing (partial) data
        match_column: Column to match records on
        
    Returns:
        Merged DataFrame with completed data
    """
    scraped_df = pd.DataFrame(scraped_data)
    
    # Normalize match column for comparison (case-insensitive)
    scraped_df["_match_key"] = scraped_df[match_column].str.lower().str.strip()
    existing_df["_match_key"] = existing_df[match_column].str.lower().str.strip()
    
    # Merge dataframes - prioritize existing data, fill gaps with scraped data
    merged = existing_df.merge(
        scraped_df,
        on="_match_key",
        how="left",
        suffixes=("", "_scraped")
    )
    
    # Fill missing values from scraped data
    for col in scraped_df.columns:
        if col in ["_match_key"]:
            continue
        
        scraped_col = f"{col}_scraped"
        if scraped_col in merged.columns and col in merged.columns:
            merged[col] = merged[col].fillna(merged[scraped_col])
        elif scraped_col in merged.columns:
            merged[col] = merged[scraped_col]
    
    # Remove temporary and duplicate columns
    cols_to_drop = [c for c in merged.columns if c.endswith("_scraped") or c == "_match_key"]
    merged = merged.drop(columns=cols_to_drop)
    
    return merged


def validate_data(data: List[Dict]) -> List[Dict]:
    """
    Validate and clean scraped data.
    
    Args:
        data: List of book dictionaries
        
    Returns:
        Cleaned data list
    """
    validated = []
    
    for book in data:
        # Ensure required fields exist
        if not book.get("title"):
            continue
        
        # Clean string fields
        for key in ["title", "description", "category"]:
            if key in book and book[key]:
                book[key] = str(book[key]).strip()
        
        # Ensure numeric fields are proper types
        for key in ["price", "price_excl_tax", "price_incl_tax", "tax"]:
            if key in book:
                try:
                    book[key] = float(book[key])
                except (ValueError, TypeError):
                    book[key] = 0.0
        
        for key in ["rating", "stock_count"]:
            if key in book:
                try:
                    book[key] = int(book[key])
                except (ValueError, TypeError):
                    book[key] = 0
        
        validated.append(book)
    
    return validated


def save_checkpoint(
    checkpoint_path: Path,
    processed_urls: List[str],
    data: List[Dict]
) -> None:
    """
    Save scraping progress for resume capability.
    
    Args:
        checkpoint_path: Path to checkpoint file
        processed_urls: List of already processed URLs
        data: Scraped data so far
    """
    checkpoint = {
        "timestamp": datetime.now().isoformat(),
        "processed_urls": processed_urls,
        "data_count": len(data),
        "data": data
    }
    
    with open(checkpoint_path, "w") as f:
        json.dump(checkpoint, f, indent=2)


def load_checkpoint(checkpoint_path: Path) -> Optional[Dict[str, Any]]:
    """
    Load scraping progress from checkpoint file.
    
    Args:
        checkpoint_path: Path to checkpoint file
        
    Returns:
        Checkpoint data or None if not found
    """
    if not checkpoint_path.exists():
        return None
    
    with open(checkpoint_path, "r") as f:
        return json.load(f)


def clear_checkpoint(checkpoint_path: Path) -> None:
    """
    Remove checkpoint file after successful completion.
    
    Args:
        checkpoint_path: Path to checkpoint file
    """
    if checkpoint_path.exists():
        checkpoint_path.unlink()
