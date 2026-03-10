"""CRM Data Extraction Script -- main entry point with Rich UI.

Usage:
    python -m demo.crm_extractor.main
    python -m demo.crm_extractor.main --sheet-id YOUR_SHEET_ID
    python -m demo.crm_extractor.main --no-headless
"""

import argparse
import asyncio
import logging
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.table import Table

try:
    from .config import settings
    from .scraper import run_scraper
    from .sheets_writer import write_to_csv, write_to_google_sheets
except ImportError:
    from config import settings
    from scraper import run_scraper
    from sheets_writer import write_to_csv, write_to_google_sheets

# Quiet logging — Rich handles display
logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.FileHandler(settings.log_file, encoding="utf-8")],
)

console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="CRM Data Extraction Script -- scrape claims, write to Google Sheets"
    )
    parser.add_argument("--sheet-id", type=str, default="")
    parser.add_argument("--credentials", type=str, default="credentials.json")
    parser.add_argument("--csv", type=str, default="output.csv")
    parser.add_argument("--no-headless", action="store_true")
    parser.add_argument("--crm-url", type=str, default="")
    return parser.parse_args()


def _header_panel(target: str, headless: bool) -> Panel:
    mode = "Headless" if headless else "Visible Browser"
    return Panel(
        f"[bold white]Target:[/] {target}\n"
        f"[bold white]Mode:[/] {mode}\n"
        f"[bold white]Output:[/] Google Sheets + CSV backup",
        title="[bold cyan]CRM Data Extraction Script[/]",
        border_style="cyan",
        padding=(0, 2),
    )


def _summary_table(
    claims_count: int,
    sow_count: int,
    rows_written: int,
    pages: int,
    errors: int,
    elapsed: float,
    csv_path: str,
    sheet_written: bool,
) -> Table:
    table = Table(
        title="Extraction Summary",
        title_style="bold green",
        show_lines=True,
        padding=(0, 2),
    )
    table.add_column("Metric", style="bold", width=22)
    table.add_column("Value", width=30)

    table.add_row("Claims extracted", f"[bold green]{claims_count}[/]")
    table.add_row("SOW records", f"[bold green]{sow_count}[/]")
    table.add_row("Flattened rows", f"[bold green]{rows_written}[/]")
    table.add_row("Pages processed", str(pages))
    table.add_row("Errors (skipped)", f"[red]{errors}[/]" if errors else "[green]0[/]")
    table.add_row("Time elapsed", f"{elapsed:.1f}s")
    table.add_row("CSV output", csv_path)
    table.add_row(
        "Google Sheets",
        "[bold green]Written[/]" if sheet_written else "[dim]Not configured[/]",
    )

    return table


async def main() -> int:
    args = parse_args()

    if args.no_headless:
        settings.headless = False
    if args.crm_url:
        settings.crm_url = args.crm_url
        settings.login_url = args.crm_url + "/login"
    if args.credentials:
        settings.credentials_file = Path(args.credentials)

    # Header
    console.print()
    console.print(_header_panel(settings.crm_url, settings.headless))
    console.print()

    start = time.time()
    total_pages = 0
    total_errors = 0

    # Progress display
    progress = Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(bar_width=30),
        TextColumn("[green]{task.completed}/{task.total}"),
        TimeElapsedColumn(),
        console=console,
    )

    login_task = progress.add_task("Logging in...", total=1)
    scrape_task = progress.add_task("Extracting claims...", total=100)  # estimate

    # Callbacks for Rich UI
    def on_login(success: bool) -> None:
        progress.update(login_task, completed=1)
        if success:
            progress.update(login_task, description="[green]Login successful")
        else:
            progress.update(login_task, description="[red]Login failed!")

    def on_page_start(page_num: int) -> None:
        progress.update(scrape_task, description=f"Page {page_num} -- extracting claims...")

    def on_page_done(page_num: int, count: int) -> None:
        nonlocal total_pages
        total_pages = page_num
        progress.update(scrape_task, completed=page_num * 10)  # ~10 per page
        progress.update(
            scrape_task,
            description=f"Page {page_num} done -- {count} claims",
        )

    def on_claim(claim_id: str, success: bool) -> None:
        nonlocal total_errors
        if not success:
            total_errors += 1

    # Run scraper with progress
    with progress:
        try:
            claims = await run_scraper(
                on_login=on_login,
                on_page_start=on_page_start,
                on_page_done=on_page_done,
                on_claim=on_claim,
            )
            progress.update(scrape_task, completed=100, description="[green]Extraction complete!")
        except Exception as e:
            console.print(f"\n[bold red]Scraper failed:[/] {e}")
            return 1

    if not claims:
        console.print("[yellow]No claims extracted[/]")
        return 0

    total_sow = sum(len(c.schedules) for c in claims)
    console.print()

    # Write CSV
    csv_path = Path(args.csv)
    with console.status("[bold blue]Writing CSV backup..."):
        csv_rows = write_to_csv(claims, csv_path)

    # Write Google Sheets
    sheet_written = False
    if args.sheet_id:
        with console.status("[bold blue]Writing to Google Sheets..."):
            try:
                write_to_google_sheets(claims, args.sheet_id)
                sheet_written = True
            except Exception as e:
                console.print(f"[red]Google Sheets error:[/] {e}")

    elapsed = time.time() - start

    # Summary
    console.print()
    console.print(
        _summary_table(
            claims_count=len(claims),
            sow_count=total_sow,
            rows_written=csv_rows,
            pages=total_pages,
            errors=total_errors,
            elapsed=elapsed,
            csv_path=str(csv_path),
            sheet_written=sheet_written,
        )
    )

    if sheet_written:
        console.print(
            f"\n[bold green]Google Sheet updated:[/] "
            f"https://docs.google.com/spreadsheets/d/{args.sheet_id}/edit"
        )
    console.print()

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
