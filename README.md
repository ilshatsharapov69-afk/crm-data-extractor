# CRM Data Extraction Script

Python + Playwright automation that logs into a web CRM, extracts claim records with nested Schedule of Work data, and writes structured output to Google Sheets.

## Features

- **Automated login** — Playwright handles CRM authentication
- **Paginated extraction** — processes all claims across multiple pages
- **1:N flattening** — one row per Schedule of Work (claims with multiple SOWs produce multiple rows)
- **Google Sheets output** — real-time write via Google Sheets API
- **CSV backup** — always generates a local CSV file
- **Error resilience** — skips broken records, logs failures, continues processing
- **Stable selectors** — uses data attributes and semantic selectors (no fragile XPaths)
- **Daily scheduling** — GitHub Actions workflow included

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install firefox
```

### 2. Run with CSV output (no Google credentials needed)

```bash
python -m demo.crm_extractor.main
```

### 3. Run with Google Sheets output

```bash
python -m demo.crm_extractor.main --sheet-id YOUR_SHEET_ID --credentials credentials.json
```

### 4. Show browser window (debug mode)

```bash
python -m demo.crm_extractor.main --no-headless
```

## Google Sheets Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable **Google Sheets API**
4. Go to **Credentials** → Create **Service Account**
5. Download JSON key → save as `credentials.json`
6. Create a Google Sheet and share it with the service account email (found in JSON key)
7. Copy the Sheet ID from the URL: `https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit`

## Output Schema

| Column | Description |
|--------|-------------|
| Claim Ref No | Unique claim reference |
| Claim Status | Open/Closed/Pending |
| Claim Type | Standard/Emergency/etc |
| Cancellation Reason | If cancelled |
| Assigned To | Handler name |
| Date Created | Claim creation date |
| Date of Loss | When loss occurred |
| Peril | Type of peril |
| Escape of Water | Water damage indicator |
| Survey Visit Date | Scheduled survey |
| Letter of Authority Signed | LOA status |
| SOW Subject | Schedule of Work subject |
| SOW Status | Active/Complete/Pending |
| Schedule Name | SOW identifier |
| Scheduled Survey Date | SOW survey date |
| Detail of the Damage | Damage description |
| Contractor Net | Contractor cost (net) |
| Contractor Gross | Contractor cost (gross) |
| Sell Net | Sell price (net) |
| Sell Gross | Sell price (gross) |
| Referred By | Referral source |
| Lead Source | How lead was acquired |
| Referral Partner Reference | Partner ref ID |
| Referral Partners | Partner name |
| Referral Fee Value | Fee amount |
| Referral Fee Paid | Fee payment status |
| Last Scraped Timestamp | When this record was extracted |

## Daily Scheduling

### GitHub Actions (recommended)

The included workflow (`.github/workflows/daily_scrape.yml`) runs daily at 6:00 AM UTC.

**Setup:**
1. Add repository secrets:
   - `GOOGLE_CREDENTIALS_JSON` — contents of your credentials.json
   - `GOOGLE_SHEET_ID` — your Sheet ID
2. Push to GitHub — the workflow runs automatically

### Cron (alternative)

```bash
# Add to crontab (run daily at 6am)
0 6 * * * cd /path/to/project && python -m demo.crm_extractor.main --sheet-id SHEET_ID
```

## Error Handling

- Failed records are **skipped** and logged (scraper continues)
- Log file: `scraper.log` with timestamp, claim ID, and error description
- CSV backup is always written, even if Google Sheets fails
- Retry logic for page loads and intermittent failures

## Architecture

```
main.py          → Entry point, CLI args, orchestration
scraper.py       → Playwright: login → paginate → extract
sheets_writer.py → gspread: flatten → write to Google Sheets
models.py        → Pydantic: Claim, ScheduleOfWork, FlatRow
config.py        → Settings (URLs, credentials, timeouts)
```
