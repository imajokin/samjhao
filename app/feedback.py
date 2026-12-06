"""Ratings from friends who test Samjhao before the finale.

Only what a person types into the feedback box is kept: a rating from 1 to
5, an optional comment, the app language and the time. Nothing they said to
Samjhao, no address, no session. The list is shown on a private page that
needs FEEDBACK_KEY; with no key set, that page does not exist.
"""

import sqlite3
import threading
import time
from html import escape
from pathlib import Path

MAX_COMMENT = 1000


class FeedbackStore:
    def __init__(self, path: str):
        self.path = Path(path)
        self._lock = threading.Lock()
        self._ready = False

    def _connect(self) -> sqlite3.Connection:
        if not self._ready:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path)
        if not self._ready:
            db.execute(
                "CREATE TABLE IF NOT EXISTS feedback ("
                "id INTEGER PRIMARY KEY, rating INTEGER NOT NULL, comment TEXT NOT NULL, "
                "lang TEXT NOT NULL, created_at INTEGER NOT NULL)"
            )
            self._ready = True
        return db

    def add(self, rating: int, comment: str, lang: str) -> None:
        with self._lock:
            db = self._connect()
            try:
                db.execute(
                    "INSERT INTO feedback (rating, comment, lang, created_at) VALUES (?, ?, ?, ?)",
                    (rating, comment[:MAX_COMMENT], lang[:12], int(time.time())),
                )
                db.commit()
            finally:
                db.close()

    def all(self) -> list[dict]:
        with self._lock:
            db = self._connect()
            try:
                rows = db.execute(
                    "SELECT rating, comment, lang, created_at FROM feedback ORDER BY id DESC"
                ).fetchall()
            finally:
                db.close()
        return [{"rating": r, "comment": c, "lang": l, "at": t} for r, c, l, t in rows]


def results_page(rows: list[dict]) -> str:
    """The private page: the average, the spread, then every comment, newest first."""
    count = len(rows)
    average = sum(r["rating"] for r in rows) / count if count else 0
    spread = "".join(
        f"<li><span>{n}</span><span class='bar'><span style='width:{(100 * sum(1 for r in rows if r['rating'] == n) / count) if count else 0:.0f}%'></span></span>"
        f"<span>{sum(1 for r in rows if r['rating'] == n)}</span></li>"
        for n in (5, 4, 3, 2, 1)
    )
    items = "".join(
        f"<li><b>{r['rating']}/5</b> <small>{time.strftime('%d %b %H:%M', time.gmtime(r['at'] + 19800))} IST · {escape(r['lang'])}</small>"
        f"{'<p>' + escape(r['comment']) + '</p>' if r['comment'] else ''}</li>"
        for r in rows
    )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<meta http-equiv="refresh" content="30"><title>Samjhao feedback</title>
<style>
body{{margin:0;background:#eef4ff;color:#1f2d4d;font:16px/1.5 system-ui,-apple-system,sans-serif}}
main{{max-width:640px;margin:0 auto;padding:28px 16px}}h1{{margin:0 0 4px;font-size:24px}}
p.sum{{margin:0 0 18px;color:#56658a}}ul{{list-style:none;padding:0;margin:0}}
.spread li{{display:grid;grid-template-columns:20px 1fr 32px;gap:10px;align-items:center;margin:4px 0}}
.bar{{height:10px;background:#d8e3fb;border-radius:5px;overflow:hidden}}.bar span{{display:block;height:100%;background:#4f7fe8}}
.list li{{background:#fff;border:1px solid #d8e3fb;border-radius:14px;padding:12px 14px;margin:10px 0}}
.list p{{margin:6px 0 0;white-space:pre-wrap}}small{{color:#56658a}}
</style></head><body><main>
<h1>Samjhao feedback</h1>
<p class="sum">{count} {'rating' if count == 1 else 'ratings'}{f', average {average:.1f} out of 5' if count else ''}. Only you have this link. It refreshes every 30 seconds.</p>
<ul class="spread">{spread}</ul>
<ul class="list">{items or '<li>No feedback yet.</li>'}</ul>
</main></body></html>"""
