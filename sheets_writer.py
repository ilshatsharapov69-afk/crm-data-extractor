"""Google Sheets writer — writes flattened claim data to a Google Sheet.

Requires:
  1. Google Cloud service account JSON key (credentials.json)
  2. Google Sheet shared with the service account email
  3. pip install gspread google-auth
"""

import csv
import logging
from pathlib import Path

try:
    from .config import settings
    from .models import SHEET_HEADERS, FlatRow, flatten_claims, Claim
except ImportError:
    from config import settings
    from models import SHEET_HEADERS, FlatRow, flatten_claims, Claim

logger = logging.getLogger(__name__)


def write_to_google_sheets(claims: list[Claim], sheet_id: str | None = None) -> int:
    """Flatten claims and write to Google Sheets. Returns rows written."""
    try:
        import gspread
    except ImportError:
        logger.error("gspread not installed. Run: pip install gspread google-auth")
        raise

    sid = sheet_id or settings.sheet_id
    if not sid:
        logger.error("No sheet_id provided. Use --sheet-id or set in config.")
        raise ValueError("sheet_id is required for Google Sheets output")

    creds_path = settings.credentials_file
    if not creds_path.exists():
        logger.error("Credentials file not found: %s", creds_path)
        raise FileNotFoundError(f"Missing {creds_path}")

    # Flatten claims → rows
    flat_rows = flatten_claims(claims)
    if not flat_rows:
        logger.warning("No rows to write")
        return 0

    # Connect to Google Sheets
    gc = gspread.service_account(filename=str(creds_path))
    spreadsheet = gc.open_by_key(sid)
    worksheet = spreadsheet.sheet1

    # Clear existing data and write headers + rows
    worksheet.clear()
    worksheet.update("A1", [SHEET_HEADERS])

    # Convert FlatRow objects to list of lists
    data = [_row_to_list(row) for row in flat_rows]
    worksheet.update(f"A2:AA{len(data) + 1}", data)

    logger.info("Wrote %d rows to Google Sheet %s", len(data), sid)
    return len(data)


def write_to_csv(claims: list[Claim], output_path: Path | None = None) -> int:
    """Flatten claims and write to CSV. Fallback when no Google Sheets credentials."""
    flat_rows = flatten_claims(claims)
    if not flat_rows:
        logger.warning("No rows to write")
        return 0

    path = output_path or settings.output_csv
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(SHEET_HEADERS)
        for row in flat_rows:
            writer.writerow(_row_to_list(row))

    logger.info("Wrote %d rows to %s", len(flat_rows), path)
    return len(flat_rows)


def _row_to_list(row: FlatRow) -> list[str]:
    """Convert a FlatRow to a list of string values matching SHEET_HEADERS order."""
    return [
        row.claim_ref_no,
        row.claim_status,
        row.claim_type,
        row.cancellation_reason,
        row.assigned_to,
        row.date_created,
        row.date_of_loss,
        row.peril,
        row.escape_of_water,
        row.survey_visit_date,
        row.letter_of_authority_signed,
        row.sow_subject,
        row.sow_status,
        row.schedule_name,
        row.scheduled_survey_date,
        row.detail_of_damage,
        row.contractor_net,
        row.contractor_gross,
        row.sell_net,
        row.sell_gross,
        row.referred_by,
        row.lead_source,
        row.referral_partner_reference,
        row.referral_partners,
        row.referral_fee_value,
        row.referral_fee_paid,
        row.last_scraped,
    ]
