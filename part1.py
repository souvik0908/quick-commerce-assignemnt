import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

PROFILE = Path(__file__).resolve().parent / "zepto"
NEEDED = ("aws-waf-token", "XSRF-TOKEN", "csrfSecret", "device_id", "session_id")
# cookies that we want to actually capture and store to later send request to zepto server.

storeIds = ["796c71f3-568e-4d6d-8767-87285ad4f23a" , "93891814-819c-4e05-95a9-48ba1696f039" , "3123bc8b-6f8b-4eab-828e-5715162320e5"]
# storeIds are the ids of the stores to be scraped. store ids are in this order [ Koramangala 5th Block , Whitefield , Yelhanka Newtown ]
# Got these store ids from analyzing the network requests and finding the store ids in the url.

products = ["protein bar", "peanut butter", "greek yogurt", "cold coffee", "energy drink", "dark chocolate", "muesli", "ice cream", "chips", "paneer"]
# products are the products to be scraped. products are in this order [protein bar, peanut butter, greek yogurt, cold coffee, energy drink, dark chocolate, muesli, ice cream, chips, paneer]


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

        
        found = set()
        for _ in range(10): # 10 because we want to wait for all the cookies to be set .
            found = {cookie["name"] for cookie in await context.cookies()}
            print(found)  # prints all cookies present in the browser  contains "aws-waf-token", "XSRF-TOKEN", "csrfSecret", "device_id", "session_id".
            #if all the cookies are present in the browser, then break the loop
            
            if all(name in found for name in NEEDED):
                break
            await page.wait_for_timeout(500)
        
        for name in NEEDED:
            print(f"  {name}: {'present' if name in found else 'MISSING'}")
        print("Chrome is open. Close the window when you are done.")
        await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())