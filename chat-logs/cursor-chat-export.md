# Send request parameters

_Exported on 28/11/2026 at 19:20:00 GMT+5:30 from Cursor_

---

**User**

@www.zepto.com.har analyse this and what type of network requests are going in and going out give me a detailed result and also what I need from this

---

**Cursor**

This HAR is only the JavaScript that paints the search page. It does not contain the product data, and there is nothing in it you can send to Postman to get search results.

The page recorded is https://www.zepto.com/search?query=protien+bar, saved at 7:09 PM IST on 27 Nov 2026. The query is spelled protien. There are 65 requests, every one a GET that returned 200, and every one is text/javascript from cdn.zeptonow.com, build 18.2.11.

| What went out | What came back | Count |
| --- | --- | --- |
| Browser asks the CDN for a Next.js script | The script file | 65 |
| Calls to www.zepto.com | Not in this file | 0 |
| Calls to bff-gateway.zepto.com | Not in this file | 0 |
| POST requests | None | 0 |

They arrive in two waves. The first wave, about 1.1–1.4 seconds, is the page boot: webpack, the app layout, the home page chunk, and the search page chunks (app/(main)/search/... and search/error-...). The second wave, about 10–76 ms, is extra chunks loaded after the page is up, mostly from cache. No prices, no product names, no store id, and no session cookies are in these responses. Those scripts only teach the browser how to call the API later.

What you need is a second HAR taken with the Network filter set to All, not JS. In Chrome, open DevTools, Network, click All, tick Preserve log, then reload https://www.zepto.com/search?query=protein+bar and save the HAR again.

The entries that matter are on bff-gateway.zepto.com:

POST /user-search-service/api/v3/search is the one with the products. Its response has layout, totalProductCount, and hasReachedEnd. Each card has product.name, product.brand, discountedSellingPrice in paise, availableQuantity, outOfStock, and uclId when the card is sponsored.
GET /lms/api/v2/get_page is the store for the address. Read storeServiceableResponse.storeId.
GET /api/v1/maps/place/autocomplete/ and GET /api/v1/maps/place/details/ are only needed when the address is being chosen.
From the search request, keep the response body. That is the incoming data. The Cookie header, x-xsrf-token, x-csrf-secret, device_id, session_id, compatible_components, and store_id are what a replay needs, and they belong in your local Postman variables, not in a file you share.

---

**User**

@www.zepto.com.har what about this one

---

**Cursor**

This HAR is the useful one. It was captured at 7:16–7:17 PM IST on 27 Nov 2026 and contains 696 requests. The product data is in one of them.

| Traffic | Count | What it is |
| --- | --- | --- |
| POST www.zepto.com/~partytown/proxytown | 675 | The browser forwarding third-party scripts through the site. No products. |
| POST events.zepto.co.in/api/v1 and v2/publish-events | 8 | Zepto’s own click and view analytics. |
| POST analytics.google.com/g/collect | 4 | Google Analytics. These are the four 204 responses. |
| GET www.facebook.com/tr/ | 2 | Facebook’s tracking pixel. |
| GET www.zepto.com/search?_rsc=... | 1 | The search page shell, 84 KB of Next.js payload, not the product list. |
| POST bff-gateway.zepto.com/cfs/api/v1/bulk-widget-data | 2 | Small offer and widget calls, about 1 KB. |
| POST bff-gateway.zepto.com/user-search-service/api/v3/search | 4 | The search API. |

The four search calls are you typing, then choosing a suggestion:

7:16:31 PM — query pro, mode TYPED. Suggestions only. totalProductCount is 0.
7:16:31 PM — query prot, mode TYPED. Suggestions only.
7:16:32 PM — query proti, mode TYPED. Suggestions only.
7:16:35 PM — query Protein bar, mode AUTOSUGGEST. This is the results page. 200, about 364 KB.
That fourth response is the one you need. It reports totalProductCount 320, pageProductCount 30, currentPage 0, and hasReachedEnd false, so this is only the first page. The layout has 15 widgets, including sponsored shelves (PREMIUM_CONTEXTUAL_ADS_V2), product grids, and a horizontal list. Parsed as cards, that is 51 products, 21 sponsored. The first card is Stroom Cookie Crunch Delight 10G Protein Bars, brand Stroom, discountedSellingPrice 5600 paise (₹56.00), availableQuantity 11, outOfStock false, and a uclId, so it is sponsored.

The request was sent as the site does: platform: WEB, app_version: 18.2.11, marketplace_type: SUPER_SAVER, with store_id 5ec071fd-78df-41f6-b3ae-7298d9f96a3d and a second store in store_ids. That store is the address already selected in your browser. It is not one of the three stores from the earlier crawl.

Chrome left the Cookie header out of this HAR, so the file is enough to read the products and not enough to replay the call in Postman. The signature on that request matches the body Protein bar / AUTOSUGGEST only. For the assignment sheet, keep this response shape and send the same endpoint with mode: SHOW_ALL_RESULTS once per keyword, after get_page has set the store for each of the three addresses.
