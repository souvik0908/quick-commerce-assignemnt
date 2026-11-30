import asyncio
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, urlparse

from playwright.async_api import Response, async_playwright

from helper_function import set_location, search_products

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

def products_in(node, rows: list[dict]) -> None:
    if isinstance(node, dict):
        info = node.get("product") if isinstance(node.get("product"), dict) else {}
        name = info.get("name") or node.get("productName")
        price = node.get("discountedSellingPrice")
        if name and isinstance(price, int):
            rows.append({
                "product": name,
                "brand": info.get("brand") or "",
                "sponsored": "yes" if node.get("isSponsored") or node.get("sponsored") else "no",
                "price": round(price / 100, 2),
                "in stock": "no" if node.get("outOfStock") else "yes",
                "units available": node.get("availableQuantity") or "",
                "store_id": node.get("storeId") or "",
            })
            return
        for value in node.values():
            products_in(value, rows)
    elif isinstance(node, list):
        for item in node:
            products_in(item, rows)


def append_csv(locality: str, keyword: str, rows: list[dict]) -> None:
    crawled_at = datetime.now().astimezone().isoformat(timespec="seconds")
    with CSV_PATH.open("a", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        for position, row in enumerate(rows, start=1):
            writer.writerow({
                "locality": locality,
                "keyword": keyword,
                "position": position,
                "crawled_at": crawled_at,
                **row,
            })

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
        for location in LOCATIONS:
            await set_location(page, location)
            for product in PRODUCTS:
                found = await search_products(page, product)
                rows = []
                for payload in found:
                    products_in(payload, rows)
                append_csv(location["area"], product, rows)
                print(f"{location['area']} / {product}: wrote {len(rows)} rows")
        await context.close()

if __name__ == "__main__":
    asyncio.run(main())