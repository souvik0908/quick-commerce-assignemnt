"""Turn stored rows into numbers a brand manager can trust."""

BRAND = "Peakfuel"


def _share(hits: int, measured_weight: int):
    if measured_weight == 0:
        return None
    return round(100 * hits / measured_weight, 1)


def _best(rows: list[dict], sponsored: int):
    ranks = [row["position"] for row in rows if row["brand"] == BRAND and row["sponsored"] == sponsored]
    return min(ranks) if ranks else None


def _reason(yesterday: list[dict], previous: list[dict], organic_now, organic_before) -> str:
    ours = [row for row in yesterday if row["brand"] == BRAND and row["sponsored"] == 0]
    if ours and all(row["in_stock"] == 0 for row in ours):
        return "stock"
    if organic_before is not None and (organic_now is None or organic_now > organic_before):
        ads = [row for row in yesterday if row["sponsored"] == 1 and row["brand"] != BRAND and row["position"] == 1]
        if ads:
            return "ads"
        return "competitor"
    return ""


def morning(conn, yesterday: str, previous: str) -> dict:
    keywords = {
        row["keyword"]: row["monthly_searches"]
        for row in conn.execute("SELECT keyword, monthly_searches FROM keywords")
    }
    stores = {row["store_id"]: row["name"] for row in conn.execute("SELECT store_id, name FROM stores")}
    measured = {
        (row["store_id"], row["keyword"], row["day"])
        for row in conn.execute("SELECT store_id, keyword, day FROM fetches WHERE page = 1 AND status = 'ok'")
    }
    failed = conn.execute(
        """
        SELECT COUNT(*) AS n FROM fetches
        WHERE page = 1 AND day = ? AND status != 'ok'
        """,
        (yesterday,),
    ).fetchone()["n"]
    rows = [dict(row) for row in conn.execute("SELECT * FROM results WHERE page = 1 AND day IN (?, ?)", (yesterday, previous))]
    by_key = {}
    for row in rows:
        by_key.setdefault((row["store_id"], row["keyword"], row["day"]), []).append(row)

    def weight_for(day: str, sponsored: int) -> tuple[int, int]:
        hits = 0
        total = 0
        for (store_id, keyword, row_day) in measured:
            if row_day != day:
                continue
            weight = keywords.get(keyword, 0)
            total += weight
            group = by_key.get((store_id, keyword, day), [])
            rank = _best(group, sponsored)
            if rank is not None and rank <= 8:
                hits += weight
        return hits, total

    organic_now, weight_now = weight_for(yesterday, 0)
    organic_before, weight_before = weight_for(previous, 0)
    sponsored_now, _ = weight_for(yesterday, 1)
    share_now = _share(organic_now, weight_now)
    share_before = _share(organic_before, weight_before)
    if share_now is None or share_before is None:
        change = None
    else:
        change = round(share_now - share_before, 1)

    losses = []
    for store_id, keyword in {(store, kw) for store, kw, day in measured if day == yesterday}:
        if (store_id, keyword, previous) not in measured:
            continue
        now_rows = by_key.get((store_id, keyword, yesterday), [])
        then_rows = by_key.get((store_id, keyword, previous), [])
        organic_now_rank = _best(now_rows, 0)
        organic_then_rank = _best(then_rows, 0)
        worsened = organic_then_rank is not None and (organic_now_rank is None or organic_now_rank > organic_then_rank)
        if not worsened:
            continue
        losses.append(
            {
                "store": stores.get(store_id, store_id),
                "store_id": store_id,
                "keyword": keyword,
                "searches": keywords.get(keyword, 0),
                "before": organic_then_rank,
                "after": organic_now_rank if organic_now_rank is not None else "off screen",
                "reason": _reason(now_rows, then_rows, organic_now_rank, organic_then_rank),
            }
        )
    losses.sort(key=lambda item: item["searches"], reverse=True)

    oos = []
    seen = set()
    for row in rows:
        if row["day"] != yesterday or row["brand"] != BRAND or row["in_stock"] != 0:
            continue
        identity = (row["store_id"], row["product_id"])
        if identity in seen:
            continue
        was_stocked = any(
            earlier["store_id"] == row["store_id"]
            and earlier["product_id"] == row["product_id"]
            and earlier["day"] == previous
            and earlier["in_stock"] == 1
            for earlier in rows
        )
        if not was_stocked:
            continue
        seen.add(identity)
        oos.append({"store": stores.get(row["store_id"], row["store_id"]), "keyword": row["keyword"], "title": row["title"]})

    return {
        "yesterday": yesterday,
        "previous": previous,
        "organic_share": share_now,
        "organic_share_before": share_before,
        "change": change,
        "sponsored_share": _share(sponsored_now, weight_now),
        "measured_weight": weight_now,
        "unknown_searches": failed,
        "losses": losses[:8],
        "out_of_stock": oos[:8],
    }


def answer(conn, question: str) -> dict:
    text = question.lower()
    keywords = [row["keyword"] for row in conn.execute("SELECT keyword FROM keywords ORDER BY monthly_searches DESC")]
    matched = next((keyword for keyword in keywords if keyword in text), None)
    days = [row["day"] for row in conn.execute("SELECT DISTINCT day FROM fetches WHERE status = 'ok' ORDER BY day")]
    if not days:
        return {"answer": "Nothing has been measured yet.", "facts": [], "checked": "no finished page-1 fetches"}
    window = days[-7:]
    clauses = ["r.page = 1", "f.status = 'ok'", "r.day >= ?"]
    params = [window[0]]
    if matched:
        clauses.append("r.keyword = ?")
        params.append(matched)
    query = f"""
        SELECT r.day, r.store_id, r.keyword, r.position, r.brand, r.sponsored, r.in_stock, r.title
        FROM results r
        JOIN fetches f ON f.store_id = r.store_id AND f.keyword = r.keyword AND f.day = r.day AND f.page = 1
        WHERE {' AND '.join(clauses)}
        ORDER BY r.day, r.keyword, r.position
    """
    facts = [dict(row) for row in conn.execute(query, params)]
    organic = [row for row in facts if row["brand"] == BRAND and row["sponsored"] == 0]
    sponsored = [row for row in facts if row["brand"] == BRAND and row["sponsored"] == 1]
    stockouts = [row for row in organic if row["in_stock"] == 0]
    scope = matched or "all keywords"
    summary = (
        f"From {window[0]} to {days[-1]}, on {scope}: "
        f"Peakfuel had {len(organic)} organic placements and {len(sponsored)} sponsored placements "
        f"on measured first screens. {len(stockouts)} of the organic placements were out of stock. "
        f"Sponsored rows are not included in the organic count."
    )
    return {"answer": summary, "facts": facts[:12], "checked": query.strip(), "scope": scope}
