import asyncio
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, urlparse

from playwright.async_api import Response, async_playwright

from helper_function import set_location

PROFILE = Path(__file__).resolve().parent / "zepto-profile"
OUT = Path(__file__).resolve().parent / "results"
CSV_PATH = OUT / "products.csv"

COLUMNS = [
    "locality",
    "keyword",
    "position",
    "product",
    "brand",
    "sponsored",
    "price",
    "in stock",
    "units available",
    "store_id",
    "crawled_at",
]

LOCATIONS = [
    {
        "area": "Koramangala 5th Block",
        "search": "Koramangala 5th Block, 560095",
    },
    {
        "area": "Whitefield",
        "search": "Whitefield (ITPL Main Road), 560066",
    },
    {
        "area": "Yelahanka New Town",
        "search": "Yelahanka New Town, 560064",
    },
]

PRODUCTS = [
    "protein bar",
    "peanut butter",
    "greek yogurt",
    "cold coffee",
    "energy drink",
    "dark chocolate",
    "muesli",
    "ice cream",
    "chips",
    "paneer",
]

SEARCH_ENDPOINTS = (
    "search-federator-service/api/v1/search",
    "user-search-service/api/v3/search",
)
    


async def main() -> None:

    OUT.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", newline="", encoding="utf-8-sig") as handle:
        csv.DictWriter(handle, fieldnames=COLUMNS).writeheader()
    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            str(PROFILE),
            channel="chrome",
            headless=False,
            ignore_default_args=["--enable-automation"],
            viewport={"width": 1366, "height": 768},
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.zepto.com/", wait_until="domcontentloaded", timeout=60_000)
        await set_location(page, LOCATIONS[0])
        await context.close()




if __name__ == "__main__":
    asyncio.run(main())