async def set_location(page, location: dict[str,str]) -> None:
    address_button = page.locator("button:has([data-testid='user-address'])")
    await address_button.wait_for(state="visible", timeout=15000)
    print((await address_button.inner_text()).strip())
    await address_button.click()
    print("clicked address button")
    await page.wait_for_timeout(3000)
    field = page.locator("[role='dialog'] input[placeholder='Search a new address']")
    
    await field.wait_for(state="visible", timeout=8000)
    await field.fill(location["search"])
    print("filled search a new address")
    await page.wait_for_timeout(3000)
    suggestion = page.locator("[role='dialog'] [data-testid= 'address-search-item']")
    await suggestion.first.wait_for(state="visible", timeout=8000)
    await suggestion.first.click()
    print("clicked first suggestion")
    await page.wait_for_timeout(3000)

async def search_products(page, product: str) -> list:
    found = []

    async def on_response(response) -> None:
        path = response.url.split("?", 1)[0].rstrip("/")
        if response.status != 200 or not path.endswith("/search-federator-service/api/v1/search"):
            return
        data = await response.json()
        found.append(data)
        print(path)

    page.on("response", on_response)
    query = product.replace(" ", "+")
    await page.goto(
        f"https://www.zepto.com/search?query={query}",
        wait_until="domcontentloaded",
        timeout=60_000,
    )
    await page.wait_for_timeout(10_000)
    page.remove_listener("response", on_response)
    print(f"{product}: {len(found)} product responses")
    return found