"""Local SQLite price observation history, watchlist management, and privacy deletion."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from nz_savings.fetching import get_home_dir
from nz_savings.models import Deal


class HistoryStore:
    """Manages local observations SQLite DB and watchlist.json under ~/.nz-savings."""

    def __init__(self, home_dir: Optional[Path] = None) -> None:
        self.home_dir = home_dir or get_home_dir()
        self.db_path = self.home_dir / "observations.db"
        self.watchlist_path = self.home_dir / "watchlist.json"

    def _ensure_home_dir(self) -> None:
        existed = self.home_dir.exists()
        self.home_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not existed:
            os.chmod(self.home_dir, 0o700)

    def _ensure_db(self) -> sqlite3.Connection:
        self._ensure_home_dir()
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_key TEXT NOT NULL,
                title TEXT NOT NULL,
                price_nzd REAL NOT NULL,
                source TEXT NOT NULL,
                observed_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_obs_key_time ON observations (item_key, observed_at)"
        )
        conn.commit()
        return conn

    def record_observation(
        self,
        item_key: str,
        title: str,
        price_nzd: float,
        source: str,
        observed_at: Optional[str] = None,
    ) -> None:
        """Record a price observation for an item_key."""
        ts = observed_at or datetime.now(timezone.utc).isoformat()
        with self._ensure_db() as conn:
            conn.execute(
                "INSERT INTO observations (item_key, title, price_nzd, source, observed_at) VALUES (?, ?, ?, ?, ?)",
                (item_key.lower().strip(), title, float(price_nzd), source, ts),
            )
            conn.commit()

    def observed_low(self, item_key: str, days: int = 30) -> Optional[dict[str, Any]]:
        """Return lowest observed price in the last N days, labeled accurately."""
        if not self.db_path.exists():
            return None
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        with self._ensure_db() as conn:
            row = conn.execute(
                """
                SELECT MIN(price_nzd), COUNT(*)
                FROM observations
                WHERE item_key = ? AND observed_at >= ?
                """,
                (item_key.lower().strip(), cutoff),
            ).fetchone()
        if not row or row[0] is None:
            return None
        return {
            "label": f"lowest observed in last {days} days",
            "lowest_price_nzd": round(float(row[0]), 2),
            "observations": int(row[1]),
        }

    def same_price_days(
        self, item_key: str, days: int = 30, price_nzd: Optional[float] = None,
    ) -> int:
        """Count matching UTC dates in the N complete days before today.

        Compare the candidate price when supplied, otherwise the latest prior
        price. Today's observations never contribute, including repeat runs.
        """
        if not self.db_path.exists():
            return 0
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        cutoff = (today - timedelta(days=days)).isoformat()
        with self._ensure_db() as conn:
            rows = conn.execute(
                """
                SELECT price_nzd, substr(observed_at, 1, 10) as day
                FROM observations
                WHERE item_key = ? AND observed_at >= ? AND observed_at < ?
                ORDER BY observed_at DESC
                """,
                (item_key.lower().strip(), cutoff, today.isoformat()),
            ).fetchall()
        if not rows:
            return 0
        latest_price = round(float(rows[0][0] if price_nzd is None else price_nzd), 2)
        matching_days = {day for price, day in rows if round(float(price), 2) == latest_price}
        return len(matching_days)

    def is_evergreen(
        self, item_key: str, days: int = 30, threshold_days: int = 14,
        price_nzd: Optional[float] = None,
    ) -> bool:
        """Return whether the price matches >=14 of the 30 prior UTC dates."""
        return self.same_price_days(item_key, days=days, price_nzd=price_nzd) >= threshold_days

    # --- Watchlist management ---

    def _load_watchlist(self) -> list[dict[str, Any]]:
        if not self.watchlist_path.exists():
            return []
        try:
            data = json.loads(self.watchlist_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return list(data.get("items", []))
            if isinstance(data, list):
                return data
            return []
        except (OSError, json.JSONDecodeError):
            return []

    def _save_watchlist(self, items: list[dict[str, Any]]) -> None:
        self._ensure_home_dir()
        self.watchlist_path.write_text(
            json.dumps({"items": items}, indent=2),
            encoding="utf-8",
        )

    def watch_add(
        self,
        name: str,
        keywords: list[str],
        target_price_nzd: Optional[float] = None,
        category: Optional[str] = None,
    ) -> dict[str, Any]:
        """Add or update a watchlist entry."""
        items = self._load_watchlist()
        entry = {
            "name": name,
            "keywords": [k.lower().strip() for k in keywords if k.strip()],
            "target_price_nzd": target_price_nzd,
            "category": category,
        }
        items = [i for i in items if i.get("name", "").lower() != name.lower()]
        items.append(entry)
        self._save_watchlist(items)
        return entry

    def watch_remove(self, name: str) -> bool:
        """Remove a watchlist entry by name. Returns True if removed."""
        items = self._load_watchlist()
        new_items = [i for i in items if i.get("name", "").lower() != name.lower()]
        if len(new_items) == len(items):
            return False
        self._save_watchlist(new_items)
        return True

    def watch_list(self) -> list[dict[str, Any]]:
        """List all watchlist entries."""
        return self._load_watchlist()

    def watch_matches(self, deals: list[Deal]) -> list[dict[str, Any]]:
        """Return watchlist entries matched against non-expired deals."""
        items = self._load_watchlist()
        matches: list[dict[str, Any]] = []
        for entry in items:
            kws = [k.lower() for k in entry.get("keywords", []) if k]
            target = entry.get("target_price_nzd")
            for deal in deals:
                if deal.is_expired:
                    continue
                title_lower = deal.title.lower()
                if kws and all(kw in title_lower for kw in kws):
                    if target is not None and deal.price_nzd is not None and deal.price_nzd > float(target):
                        continue
                    matches.append({"watch": entry["name"], "deal": deal})
        return matches

    def delete_all(self) -> bool:
        """Delete all local NZ Savings data (DB, watchlist, cache, state)."""
        if self.home_dir.exists():
            shutil.rmtree(self.home_dir)
            return True
        return False
