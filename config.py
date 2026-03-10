"""Configuration for CRM extractor demo."""

from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    """Scraper configuration."""

    # CRM target (replace with actual CRM URL)
    crm_url: str = "https://quotes.toscrape.com"
    login_url: str = "https://quotes.toscrape.com/login"
    username: str = "demo"
    password: str = "demo"

    # Google Sheets
    sheet_id: str = ""  # Set via CLI or env
    credentials_file: Path = Path("credentials.json")

    # Scraper behavior
    headless: bool = True
    timeout_ms: int = 30_000
    max_retries: int = 3
    retry_delay_s: float = 2.0
    page_delay_s: float = 1.0  # delay between pages

    # Output
    output_csv: Path = Path("output.csv")
    log_file: Path = Path("scraper.log")


settings = Settings()
