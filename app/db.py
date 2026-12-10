import sqlite3
from datetime import datetime, timezone

from . import config


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS searches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                search_id INTEGER NOT NULL REFERENCES searches(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                price REAL NOT NULL,
                site TEXT NOT NULL,
                condition TEXT NOT NULL,
                url TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                last_checked_at TEXT,
                last_best_new REAL,
                last_best_used REAL
            );

            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
                checked_at TEXT NOT NULL,
                best_new REAL,
                best_used REAL
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
                condition TEXT NOT NULL,
                old_price REAL NOT NULL,
                new_price REAL NOT NULL,
                created_at TEXT NOT NULL,
                read INTEGER NOT NULL DEFAULT 0
            );
            """
        )


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_search(query: str, new_offers: list[dict], used_offers: list[dict]) -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO searches (query, created_at) VALUES (?, ?)",
            (query, now()),
        )
        search_id = cur.lastrowid
        rows = [
            (
                search_id,
                o["title"],
                o["price"],
                o["site"],
                o["condition"],
                o["url"],
                now(),
            )
            for o in new_offers + used_offers
        ]
        conn.executemany(
            "INSERT INTO offers (search_id, title, price, site, condition, url, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
    return search_id


def recent_searches(limit: int = 10) -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM searches ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()


def track_item(name: str) -> sqlite3.Row:
    name = name.strip()
    with connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO items (name, created_at) VALUES (?, ?)",
            (name, now()),
        )
        return conn.execute(
            "SELECT * FROM items WHERE name = ?", (name,)
        ).fetchone()


def list_items() -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute("SELECT * FROM items ORDER BY name").fetchall()


def get_item(item_id: int) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()


def record_check(
    item_id: int, best_new: float | None, best_used: float | None
) -> list[tuple[str, float, float]]:
    alerts: list[tuple[str, float, float]] = []
    with connect() as conn:
        item = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if item is None:
            return alerts
        conn.execute(
            "INSERT INTO price_history (item_id, checked_at, best_new, best_used)"
            " VALUES (?, ?, ?, ?)",
            (item_id, now(), best_new, best_used),
        )
        for condition, old_col in (("neuf", "last_best_new"), ("occasion", "last_best_used")):
            new_price = best_new if condition == "neuf" else best_used
            old_price = item[old_col]
            if new_price is None or old_price is None:
                continue
            if new_price < old_price * 0.995:
                conn.execute(
                    "INSERT INTO alerts (item_id, condition, old_price, new_price, created_at)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (item_id, condition, old_price, new_price, now()),
                )
                alerts.append((condition, old_price, new_price))
        conn.execute(
            "UPDATE items SET last_checked_at = ?, last_best_new = ?, last_best_used = ?"
            " WHERE id = ?",
            (now(), best_new, best_used, item_id),
        )
    return alerts


def item_history(item_id: int, limit: int = 30) -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM price_history WHERE item_id = ? ORDER BY id DESC LIMIT ?",
            (item_id, limit),
        ).fetchall()


def delete_item(item_id: int) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))


def list_alerts(unread_only: bool = False, limit: int = 20) -> list[sqlite3.Row]:
    query = (
        "SELECT a.*, i.name AS item_name FROM alerts a JOIN items i ON i.id = a.item_id"
    )
    if unread_only:
        query += " WHERE a.read = 0"
    query += " ORDER BY a.id DESC LIMIT ?"
    with connect() as conn:
        return conn.execute(query, (limit,)).fetchall()


def mark_alerts_read() -> None:
    with connect() as conn:
        conn.execute("UPDATE alerts SET read = 1 WHERE read = 0")


def unread_alert_count() -> int:
    with connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM alerts WHERE read = 0").fetchone()
        return row["n"]
