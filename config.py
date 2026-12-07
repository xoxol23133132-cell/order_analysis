"""Конфигурация проекта order_analysis."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = BASE_DIR / "reports" / "summary_report.csv"
LOG_FILE = BASE_DIR / "logs" / "errors.log"

TARGET_STATUS = "Delivered"

COLUMN_RULES = {
    "order_id": {"type": "int"},
    "person_id": {"type": "int"},
    "order_date": {"type": "date", "format": "%Y-%m-%d"},
    "status": {"type": "enum", "allowed": [
        "Pending", "Shipped", "Delivered", "Cancelled",
        "Processing", "Returned", "Refunded", "On Hold",
    ]},
    "total_amount": {"type": "number", "positive": True},
    "currency": {"type": "code"},
    "payment_method": {"type": "text"},
    "shipping_method": {"type": "text"},
    "notes": {"type": "text", "allow_empty": True},
}

REQUIRED_COLUMNS = list(COLUMN_RULES.keys())