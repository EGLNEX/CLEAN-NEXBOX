"""Playwright-based crawler for the Meta Ads Library.

Approach
--------
The Ads Library web app calls Meta's GraphQL endpoint
(`/api/graphql/`) to fetch ads as the user scrolls. Rather than parsing the
rendered HTML — which uses obfuscated CSS classes that change weekly — we attach
a `response` listener, JSON-decode every text response, and feed it to
`extractor.parse_payload`. This is robust to almost every Ads Library
re-design: as long as the back-end returns ad nodes with `ad_archive_id` +
`snapshot`, we capture them.

We then auto-scroll the results column until N consecutive scrolls produce no
new ad IDs.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from typing import Awaitable, Callable
from urllib.parse import urlencode

from playwright.async_api import (
    BrowserContext,
    Page,
    Response,
    async_playwright,
)

from .extractor import parse_payload
from .models import Ad

log = logging.getLogger(__name__)

ADS_LIBRARY_BASE = "https://www.facebook.com/ads/library/"
DEFAULT_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


@dataclass
class TargetSpec:
    slug: str
    label: str
    page_id: str = ""
    query: str = ""
    country: str = "FR"
    active_status: str = "all"
    ad_type: str = "all"
    max_scrolls: int = 50
    scroll_delay: float = 1.5

    def url(self) -> str:
        params: dict[str, str] = {
            "active_status": self.active_status,
            "ad_type": self.ad_type,
            "country": self.country,
        }
        if self.page_id:
            params["view_all_page_id"] = self.page_id
        else:
            params["q"] = self.query
            params["search_type"] = "keyword_unordered"
        return ADS_LIBRARY_BASE + "?" + urlencode(params)


def _accept_cookie_banner_js() -> str:
    # Click any "Allow all" / "Tout autoriser" button if Meta shows the banner.
    return r"""
    () => {
      const labels = ['Allow all','Tout autoriser','Autoriser','Accept all','Tout accepter'];
      for (const btn of document.querySelectorAll('button, [role="button"]')) {
        const t = (btn.innerText || '').trim();
        if (labels.some(l => t.toLowerCase().startsWith(l.toLowerCase()))) {
          btn.click();
          return true;
        }
      }
      return false;
    }
    """


class _AdCollector:
    """Aggregates every ad seen across response callbacks for one target."""

    def __init__(self) -> None:
        self.ads: dict[str, Ad] = {}

    def __len__(self) -> int:
        return len(self.ads)

    async def on_response(self, response: Response) -> None:
        url = response.url
        if "/api/graphql/" not in url and "/ads/library/async/" not in url:
            return
        try:
            text = await response.text()
        except Exception:
            return
        if not text:
            return
        # Meta sometimes prefixes responses with `for (;;);` to break naive JSON parsing.
        if text.startswith("for (;;);"):
            text = text[len("for (;;);"):]
        # Some endpoints return concatenated JSON objects (newline-delimited).
        for chunk in text.splitlines() if "\n" in text else [text]:
            chunk = chunk.strip()
            if not chunk or chunk[0] not in "{[":
                continue
            try:
                payload = json.loads(chunk)
            except json.JSONDecodeError:
                continue
            for ad in parse_payload(payload):
                self.ads.setdefault(ad.library_id, ad)


async def _autoscroll(page: Page, collector: _AdCollector, target: TargetSpec) -> None:
    last_count = -1
    stagnant_rounds = 0
    rounds = 0
    while True:
        rounds += 1
        await page.mouse.wheel(0, 8000)
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(target.scroll_delay)

        cur = len(collector)
        log.info("[%s] scroll #%d — %d ads collected", target.slug, rounds, cur)
        if cur == last_count:
            stagnant_rounds += 1
        else:
            stagnant_rounds = 0
        last_count = cur

        # 4 consecutive scrolls with no new ads = end of feed.
        if stagnant_rounds >= 4:
            break
        if target.max_scrolls and rounds >= target.max_scrolls:
            log.info("[%s] hit max_scrolls=%d", target.slug, target.max_scrolls)
            break


async def crawl_target(
    context: BrowserContext,
    target: TargetSpec,
    on_progress: Callable[[str, int], Awaitable[None]] | None = None,
) -> list[Ad]:
    page = await context.new_page()
    collector = _AdCollector()
    page.on("response", lambda r: asyncio.create_task(collector.on_response(r)))

    log.info("[%s] navigating to %s", target.slug, target.url())
    try:
        await page.goto(target.url(), wait_until="domcontentloaded", timeout=60_000)
    except Exception as e:
        log.error("[%s] navigation failed: %s", target.slug, e)
        await page.close()
        return []

    # Best-effort cookie banner dismissal.
    try:
        await page.wait_for_timeout(2000)
        await page.evaluate(_accept_cookie_banner_js())
    except Exception:
        pass

    # Give the first batch time to load, then scroll.
    await page.wait_for_timeout(3000)
    await _autoscroll(page, collector, target)

    if on_progress is not None:
        await on_progress(target.slug, len(collector))

    await page.close()
    return list(collector.ads.values())


async def crawl(
    targets: list[TargetSpec],
    *,
    headless: bool = True,
    storage_state: str | None = None,
) -> dict[str, list[Ad]]:
    """Crawl all targets sequentially within one browser context."""
    results: dict[str, list[Ad]] = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        ctx = await browser.new_context(
            locale="fr-FR",
            user_agent=DEFAULT_UA,
            viewport={"width": 1366, "height": 900},
            storage_state=storage_state,
        )
        try:
            for t in targets:
                ads = await crawl_target(ctx, t)
                results[t.slug] = ads
                log.info("[%s] DONE — %d unique ads", t.slug, len(ads))
        finally:
            await ctx.close()
            await browser.close()
    return results
