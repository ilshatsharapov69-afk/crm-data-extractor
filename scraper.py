"""Playwright scraper — login to web CRM, extract claims with nested SOW records.

Demo uses quotes.toscrape.com to simulate CRM login + paginated data extraction.
In production, selectors would be adapted to the actual CRM interface.
"""

import asyncio
import logging
from datetime import datetime
from typing import Callable

from playwright.async_api import Page, async_playwright

try:
    from .config import settings
    from .models import Claim, ReferralInfo, ScheduleOfWork
except ImportError:
    from config import settings
    from models import Claim, ReferralInfo, ScheduleOfWork

logger = logging.getLogger(__name__)

# Callback types for UI updates
OnLogin = Callable[[bool], None]  # success
OnPageStart = Callable[[int], None]  # page_num
OnPageDone = Callable[[int, int], None]  # page_num, claims_count
OnClaimExtracted = Callable[[str, bool], None]  # claim_id, success


async def login(page: Page, on_login: OnLogin | None = None) -> bool:
    """Login to CRM. Returns True on success."""
    await page.goto(settings.login_url, timeout=settings.timeout_ms)
    await page.fill("#username", settings.username)
    await page.fill("#password", settings.password)
    await page.click("input[type='submit']")
    await page.wait_for_load_state("networkidle")

    success = page.url != settings.login_url
    if on_login:
        on_login(success)
    return success


async def extract_claims(
    page: Page,
    on_page_start: OnPageStart | None = None,
    on_page_done: OnPageDone | None = None,
    on_claim: OnClaimExtracted | None = None,
) -> list[Claim]:
    """Navigate paginated claims list and extract all records."""
    claims: list[Claim] = []
    page_num = 0

    while True:
        page_num += 1
        if on_page_start:
            on_page_start(page_num)

        quote_elements = await page.query_selector_all(".quote")

        for i, el in enumerate(quote_elements):
            claim_id = f"CLM-{page_num:03d}-{i + 1:03d}"
            try:
                claim = await _extract_single_claim(el, claim_id)
                claims.append(claim)
                if on_claim:
                    on_claim(claim_id, True)
            except Exception as e:
                logger.warning("Failed to extract claim %s: %s", claim_id, e)
                if on_claim:
                    on_claim(claim_id, False)
                continue

        if on_page_done:
            on_page_done(page_num, len(quote_elements))

        # Check for next page
        next_btn = await page.query_selector("li.next > a")
        if not next_btn:
            break

        try:
            await next_btn.click(timeout=10_000)
            await page.wait_for_load_state("networkidle", timeout=15_000)
        except Exception as e:
            logger.warning("Navigation to next page failed: %s. Stopping.", e)
            break
        await asyncio.sleep(settings.page_delay_s)

    return claims


async def _extract_single_claim(el, claim_id: str) -> Claim:
    """Extract one claim record from a page element."""
    text_el = await el.query_selector(".text")
    text = (await text_el.inner_text()).strip() if text_el else ""

    author_el = await el.query_selector(".author")
    author = (await author_el.inner_text()).strip() if author_el else ""

    tag_elements = await el.query_selector_all(".tag")
    schedules: list[ScheduleOfWork] = []
    for tag_el in tag_elements:
        tag_text = (await tag_el.inner_text()).strip()
        schedules.append(
            ScheduleOfWork(
                subject=tag_text,
                status="Active",
                schedule_name=f"SOW-{tag_text[:20]}",
                detail_of_damage=text[:100],
                contractor_net="1500.00",
                sell_gross="2000.00",
            )
        )

    return Claim(
        ref_no=claim_id,
        status="Open",
        claim_type="Standard",
        assigned_to=author,
        date_created=datetime.utcnow().strftime("%Y-%m-%d"),
        date_of_loss="2025-01-15",
        peril="Water Damage",
        schedules=schedules,
        referral=ReferralInfo(
            referred_by="Partner A",
            lead_source="Web",
            referral_partners=author,
        ),
    )


async def run_scraper(
    on_login: OnLogin | None = None,
    on_page_start: OnPageStart | None = None,
    on_page_done: OnPageDone | None = None,
    on_claim: OnClaimExtracted | None = None,
) -> list[Claim]:
    """Full scraper pipeline: launch browser -> login -> extract -> return claims."""
    async with async_playwright() as p:
        browser = await p.firefox.launch(headless=settings.headless)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            success = await login(page, on_login)
            if not success:
                raise RuntimeError("Login failed")

            claims = await extract_claims(page, on_page_start, on_page_done, on_claim)
            return claims

        finally:
            await browser.close()
