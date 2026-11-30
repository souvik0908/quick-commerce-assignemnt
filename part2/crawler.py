"""Crawl the local QuickShelf server. A finished page is not requested again."""

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from db import connect, finished_keys, init, save_dimensions, save_fetch

DAYS = ["2026-11-%02d" % day for day in range(1, 15)]
ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "shelf.db"
BRAND = "Peakfuel"


def classify(http_status: int, body: dict) -> str:
    """A 200 without total is a failed measurement, not an empty shelf."""
    if http_status != 200 or not isinstance(body, dict):
        return "failed"
    if "total" not in body:
        return "bad"
    return "ok"


def fetch_json(url: str, timeout: float = 30):
    request = Request(url)
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode()), None
    except HTTPError as error:
        raw = error.read().decode()
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {"error": raw}
        return error.code, body, error.headers.get("Retry-After")
    except URLError as error:
        return 0, {"error": str(error.reason)}, None


def fetch_page(base: str, store: str, keyword: str, day: str, page: int) -> dict:
    url = (
        f"{base}/v1/search?store={quote(store)}&keyword={quote(keyword)}"
        f"&day={day}&page={page}"
    )
    attempts = 0
    status, body, retry_after = 0, {}, None
    for attempt in range(1, 7):
        attempts = attempt
        status, body, retry_after = fetch_json(url)
        if status == 429:
            time.sleep(int(retry_after or 1))
            continue
        if status in (0, 500, 502):
            time.sleep(0.4 * attempt)
            continue
        break
    kind = classify(status, body)
    body_store = body.get("store_id") if isinstance(body, dict) else None
    mismatch = bool(kind == "ok" and body_store and body_store != store)
    products = []
    if kind == "ok":
        products = [
            {
                "store_id": store,
                "body_store_id": body_store,
                "keyword": keyword,
                "day": day,
                "page": page,
                "position": item.get("position"),
                "product_id": item.get("product_id"),
                "title": item.get("title"),
                "brand": item.get("brand"),
                "price": item.get("price"),
                "mrp": item.get("mrp"),
                "in_stock": 1 if item.get("in_stock") else 0,
                "sponsored": 1 if item.get("sponsored") else 0,
                "store_mismatch": 1 if mismatch else 0,
            }
            for item in body.get("results") or []
        ]
    error = None if kind == "ok" else (body.get("error") if isinstance(body, dict) else "bad response")
    if mismatch:
        error = f"body store_id was {body_store}"
    return {
        "record": {
            "store_id": store,
            "keyword": keyword,
            "day": day,
            "page": page,
            "status": kind,
            "http_status": status,
            "body_store_id": body_store,
            "total": body.get("total") if kind == "ok" and isinstance(body, dict) else None,
            "has_next": 1 if isinstance(body, dict) and body.get("has_next") else 0,
            "attempts": attempts,
            "error": error,
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        },
        "products": products,
    }

def crawl(base: str = "http://127.0.0.1:8765", db_path: Path = DB_PATH, workers: int = 4) -> None:
    conn = connect(db_path)
    init(conn)
    _, stores_body, _ = fetch_json(f"{base}/v1/stores")
    _, keywords_body, _ = fetch_json(f"{base}/v1/keywords")
    if "stores" not in stores_body or "keywords" not in keywords_body:
        raise SystemExit(f"QuickShelf is not answering at {base}. Start quick_commerce.py first.")
    save_dimensions(conn, stores_body["stores"], keywords_body["keywords"])
    tasks = [
        (store["store_id"], keyword["keyword"], day, page)
        for store in stores_body["stores"]
        for keyword in keywords_body["keywords"]
        for day in DAYS
        for page in (1, 2, 3)
    ]
    done = finished_keys(conn)
    pending = [task for task in tasks if task not in done]
    print(f"{len(pending)} pages left of {len(tasks)}")
    lock = threading.Lock()

    def one(task: tuple) -> str:
        saved = fetch_page(base, *task)
        with lock:
            save_fetch(conn, saved["record"], saved["products"])
        return saved["record"]["status"]

    counts = {"ok": 0, "bad": 0, "failed": 0}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, task) for task in pending]
        for index, future in enumerate(as_completed(futures), start=1):
            counts[future.result()] = counts.get(future.result(), 0) + 1
            if index % 200 == 0 or index == len(futures):
                print(f"{index}/{len(pending)}  {counts}")
    print("crawl finished", counts)
if __name__ == "__main__":
    crawl()
