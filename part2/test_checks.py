import sqlite3
import unittest

from checks import answer, morning
from crawler import classify
from db import init, save_fetch
from openrouter import ask_openrouter


def memory_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init(conn)
    conn.execute("INSERT INTO stores (store_id, name, city) VALUES ('S01', 'Indiranagar', 'Bengaluru')")
    conn.execute("INSERT INTO keywords (keyword, monthly_searches) VALUES ('protein bar', 100)")
    conn.commit()
    return conn


def page(day, position, brand, sponsored, in_stock, product_id="P1", title="Peakfuel bar"):
    return {
        "store_id": "S01",
        "body_store_id": "S01",
        "keyword": "protein bar",
        "day": day,
        "page": 1,
        "position": position,
        "product_id": product_id,
        "title": title,
        "brand": brand,
        "price": 100,
        "mrp": 120,
        "in_stock": in_stock,
        "sponsored": sponsored,
        "store_mismatch": 0,
    }


class ClassifyTests(unittest.TestCase):
    def test_missing_total_is_not_an_empty_shelf(self):
        self.assertEqual(classify(200, {"results": [], "has_next": False}), "bad")

    def test_real_empty_search_is_ok(self):
        self.assertEqual(classify(200, {"total": 0, "results": []}), "ok")

    def test_server_error_is_failed(self):
        self.assertEqual(classify(502, {"error": "upstream_unavailable"}), "failed")


class MorningTests(unittest.TestCase):
    def test_rank_drop_and_stockout_are_separate_from_unmeasured(self):
        conn = memory_db()
        for day, status in (("2026-11-13", "ok"), ("2026-11-14", "ok")):
            save_fetch(
                conn,
                {
                    "store_id": "S01",
                    "keyword": "protein bar",
                    "day": day,
                    "page": 1,
                    "status": status,
                    "http_status": 200,
                    "body_store_id": "S01",
                    "total": 8,
                    "has_next": 1,
                    "attempts": 1,
                    "error": None,
                    "fetched_at": "2026-11-30T00:00:00+00:00",
                },
                [
                    page(day, 1, "Other", 1, 1, "A", "Other bar"),
                    page(day, 2 if day == "2026-11-13" else 6, "Peakfuel", 0, 0 if day == "2026-11-14" else 1),
                ],
            )
        report = morning(conn, "2026-11-14", "2026-11-13")
        self.assertEqual(report["organic_share"], 100.0)
        self.assertEqual(report["losses"][0]["before"], 2)
        self.assertEqual(report["losses"][0]["after"], 6)
        self.assertEqual(report["losses"][0]["reason"], "stock")
        self.assertEqual(len(report["out_of_stock"]), 1)
        self.assertEqual(report["change"], 0.0)

    def test_ask_counts_only_peakfuel_rows_it_can_show(self):
        conn = memory_db()
        save_fetch(
            conn,
            {
                "store_id": "S01",
                "keyword": "protein bar",
                "day": "2026-11-14",
                "page": 1,
                "status": "ok",
                "http_status": 200,
                "body_store_id": "S01",
                "total": 2,
                "has_next": 0,
                "attempts": 1,
                "error": None,
                "fetched_at": "2026-11-30T00:00:00+00:00",
            },
            [page("2026-11-14", 2, "Peakfuel", 0, 1), page("2026-11-14", 1, "Other", 1, 1, "A", "Ad")],
        )
        reply = answer(conn, "how did we do on protein bar this week?")
        self.assertIn("1 organic", reply["answer"])
        self.assertIn("0 sponsored", reply["answer"])
        self.assertEqual(reply["scope"], "protein bar")


class OpenRouterTests(unittest.TestCase):
    def test_missing_key_does_not_call_the_network(self):
        import os

        os.environ.pop("OPENROUTER_API_KEY", None)
        result = ask_openrouter("how did we do?", "1 organic", [])
        self.assertIn("OPENROUTER_API_KEY", result["error"])
        self.assertEqual(result["text"], "")


if __name__ == "__main__":
    unittest.main()
