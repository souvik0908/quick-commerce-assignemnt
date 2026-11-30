# My first approach

At first I tried to do this the way the assignment describes, by calling Zepto's API directly. For that I went through the network tab and watched the traffic while I browsed products and set a location. I found that the browser sends two or three APIs I would need to do the same thing. The problem is that those APIs have several layers of security: a session id, an aws-waf token, an XSRF token, and a request signature that is sent on every request. The signature changes every request. It is generated in the browser, so it cannot be reused. The other tokens, like the session id, can be used for about 30 minutes. That is why I could not keep calling the API myself.

The product data comes from `GET https://bff-gateway.zepto.com/search-federator-service/api/v1/search`. Because of the signature, I used Playwright to let the page make that call and then read the response. That is explained below.

# How the Zepto data was collected

I collected search results for three Bengaluru addresses and ten keywords: Koramangala 5th Block 560095, Whitefield (ITPL Main Road) 560066, and Yelahanka New Town 560064, and the keywords protein bar, peanut butter, greek yogurt, cold coffee, energy drink, dark chocolate, muesli, ice cream, chips, and paneer. The code pulls the rows. They were not copied by hand.

I opened Zepto in Chrome with Playwright, typed each locality, and clicked the first address suggestion. For each keyword the script keeps the JSON from the page's own call to `search-federator-service/api/v1/search`. The similar `.../search/filters` response is the filter panel and is ignored. I did not log in as a separate step. The Chrome profile already held the session, and the page attached it to its own request. There is no retry if a keyword comes back empty. The script only waits between searches, so this is not yet a crawl I would run every day.

Each product row uses the name, brand, sponsored flag, stock, available units, and `storeId`. Price is `discountedSellingPrice` divided by 100, because that field is in paise. `crawled_at` is the time the rows were written. The file is `results/products.csv`, with the columns locality, keyword, position, product, brand, sponsored, price, in stock, units available, store_id, and crawled_at. Every product keeps its own brand, so one brand can be compared with the rest of the results.

I checked one protein-bar search against the open page. SuperYou, RiteBite, and Yoga Bar matched, including the rupee prices. The `store_id` on those rows was not the Koramangala 5th Block id I had noted earlier: the first suggestion was a different Koramangala pin. On the full run the header showed Garudachar Palya before the third address, while the CSV still said Whitefield, because that label comes from my list.

What I could not get: the exact pin for each address, because the first suggestion was accepted as-is. A clean single page for Koramangala energy drink, because three responses were saved and those products were written more than once. A direct call with only the saved cookies, because that did not return the product list. Raw JSON files next to the CSV. `results.json` is an older filters payload, not the product data.
