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

