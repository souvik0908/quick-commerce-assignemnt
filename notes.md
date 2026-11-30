# How the Zepto data was collected

I opened Zepto in Chrome with Playwright, typed each locality, and clicked the first address suggestion. For each keyword the script keeps the JSON from the page's own call to `search-federator-service/api/v1/search`. The similar `.../search/filters` response is the filter panel and is ignored.

Each product row uses the name, brand, sponsored flag, stock, available units, and `storeId`. Price is `discountedSellingPrice` divided by 100, because that field is in paise. The rows are in `results/products.csv`.

I checked one protein-bar search against the open page. SuperYou, RiteBite, and Yoga Bar matched, including the rupee prices. The `store_id` on those rows was not the Koramangala 5th Block id I had noted earlier: the first suggestion was a different Koramangala pin. On the full run the header showed Garudachar Palya before the third address, while the CSV still said Whitefield, because that label comes from my list.

Koramangala "energy drink" returned three responses, so those products were written more than once. A request that only replayed saved cookies did not return the product list. The script also does not save raw JSON yet. `results.json` is an older filters payload, not the product data.
