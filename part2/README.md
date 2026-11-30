# Part 2 — QuickShelf pipeline

Part 1 (the Zepto CSV) is separate and is not read by this pipeline.

## Run

From `assignment`, in one terminal:

```powershell
python quick_commerce.py
```

In a second terminal:

```powershell
cd part2
python crawler.py
python app.py
```

The crawler calls `http://127.0.0.1:8765` and writes `part2/data/shelf.db`. Stop it and start it again; pages already saved as `ok` are not requested again. The morning page is `http://127.0.0.1:8001`.

## Choices

- SQLite, one file, so the page and the ask-box read the same crawl the crawler writes.
- A page is finished only when the response is HTTP 200 and includes `total`. A 200 with no `total` is stored as `bad` and retried. It is not treated as an empty shelf.
- If the `store_id` in the body is not the store that was requested, the rows are kept and marked `store_mismatch`.
- Organic rank and sponsored slots are counted separately. Keyword weights are the monthly search counts from `/v1/keywords`.
- The ask-box sends the question and the counted rows to OpenRouter. The model is told to use only those rows. The page still prints the count and the rows, which is how the wording is checked.
- The key is `OPENROUTER_API_KEY`, in the environment or in `part2/.env`. The ask-box uses NVIDIA Nemotron 3 Ultra (`nvidia/nemotron-3-ultra-550b-a55b`). `OPENROUTER_MODEL` overrides that.

## Left out

- Days are the 14 dates in the brief (1–14 November 2026). The mock has no endpoint that lists days.

## Running every night

40 stores, 150 keywords, and 4 crawls a day is about 72,000 pages per day at 3 pages each. Keep the same resume key `(store, keyword, day, page)`, raise the worker count only until 429s stay rare, and shard the database by day. The morning page should keep refusing to draw a share when the crawl for that morning is incomplete.
