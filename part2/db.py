import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS stores (
    store_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    lat REAL,
    lng REAL
);

CREATE TABLE IF NOT EXISTS keywords (
    keyword TEXT PRIMARY KEY,
    monthly_searches INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS fetches (
    store_id TEXT NOT NULL,
    keyword TEXT NOT NULL,
    day TEXT NOT NULL,
    page INTEGER NOT NULL,
    status TEXT NOT NULL,
    http_status INTEGER,
    body_store_id TEXT,
    total INTEGER,
    has_next INTEGER,
    attempts INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    fetched_at TEXT,
    PRIMARY KEY (store_id, keyword, day, page)
);

CREATE TABLE IF NOT EXISTS results (
    store_id TEXT NOT NULL,
    body_store_id TEXT,
    keyword TEXT NOT NULL,
    day TEXT NOT NULL,
    page INTEGER NOT NULL,
    position INTEGER NOT NULL,
    product_id TEXT,
    title TEXT,
    brand TEXT,
    price INTEGER,
    mrp INTEGER,
    in_stock INTEGER,
    sponsored INTEGER,
    store_mismatch INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (store_id, keyword, day, page, position)
);
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def save_dimensions(conn: sqlite3.Connection, stores: list[dict], keywords: list[dict]) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO stores (store_id, name, city, lat, lng) VALUES (?, ?, ?, ?, ?)",
        [(s["store_id"], s["name"], s["city"], s.get("lat"), s.get("lng")) for s in stores],
    )
    conn.executemany(
        "INSERT OR REPLACE INTO keywords (keyword, monthly_searches) VALUES (?, ?)",
        [(k["keyword"], k["monthly_searches"]) for k in keywords],
    )
    conn.commit()


def finished_keys(conn: sqlite3.Connection) -> set[tuple]:
    rows = conn.execute("SELECT store_id, keyword, day, page FROM fetches WHERE status = 'ok'")
    return {(row["store_id"], row["keyword"], row["day"], row["page"]) for row in rows}


def save_fetch(conn: sqlite3.Connection, record: dict, products: list[dict]) -> None:
    key = (record["store_id"], record["keyword"], record["day"], record["page"])
    conn.execute("DELETE FROM results WHERE store_id = ? AND keyword = ? AND day = ? AND page = ?", key)
    conn.execute(
        """
        INSERT OR REPLACE INTO fetches (
            store_id, keyword, day, page, status, http_status, body_store_id,
            total, has_next, attempts, error, fetched_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["store_id"],
            record["keyword"],
            record["day"],
            record["page"],
            record["status"],
            record["http_status"],
            record.get("body_store_id"),
            record.get("total"),
            record.get("has_next"),
            record["attempts"],
            record.get("error"),
            record["fetched_at"],
        ),
    )
    conn.executemany(
        """
        INSERT INTO results (
            store_id, body_store_id, keyword, day, page, position, product_id,
            title, brand, price, mrp, in_stock, sponsored, store_mismatch
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                item["store_id"],
                item["body_store_id"],
                item["keyword"],
                item["day"],
                item["page"],
                item["position"],
                item["product_id"],
                item["title"],
                item["brand"],
                item["price"],
                item["mrp"],
                item["in_stock"],
                item["sponsored"],
                item["store_mismatch"],
            )
            for item in products
        ],
    )
    conn.commit()
