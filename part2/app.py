"""Morning page and ask-box for the Peakfuel brand manager."""

import sqlite3
from pathlib import Path

from flask import Flask, render_template, request

from checks import answer, morning
from openrouter import ask_openrouter, load_env

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "shelf.db"
app = Flask(__name__)
load_env()


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _latest_days(conn) -> tuple[str, str]:
    days = [row["day"] for row in conn.execute("SELECT DISTINCT day FROM fetches WHERE status = 'ok' ORDER BY day")]
    if not days:
        return "", ""
    yesterday = days[-1]
    previous = days[-2] if len(days) > 1 else days[-1]
    return yesterday, previous


@app.get("/")
def home():
    if not DB_PATH.exists():
        return render_template("morning.html", report=None, reply=None, question="")
    conn = _conn()
    yesterday, previous = _latest_days(conn)
    report = morning(conn, yesterday, previous) if yesterday else None
    conn.close()
    return render_template("morning.html", report=report, reply=None, question="")


@app.post("/ask")
def ask():
    question = request.form.get("question", "").strip()
    conn = _conn()
    yesterday, previous = _latest_days(conn)
    report = morning(conn, yesterday, previous) if yesterday else None
    reply = answer(conn, question) if question else None
    conn.close()
    model = None
    if reply:
        model = ask_openrouter(question, reply["answer"], reply["facts"])
        reply["model"] = model
    note = "The table is the check. The paragraph above it is OpenRouter, and it is only allowed to use these rows."
    if model and model.get("error"):
        note = model["error"]
    return render_template("morning.html", report=report, reply=reply, question=question, note=note)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8001, debug=False)
