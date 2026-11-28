import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

PROFILE = Path(__file__).resolve().parent / "zepto"

async def main() -> None:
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

        
        await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())