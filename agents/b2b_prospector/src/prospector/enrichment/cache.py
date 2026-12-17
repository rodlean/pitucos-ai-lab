from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from prospector.schemas import WebsiteSnapshot


class EnrichmentCache:
    """Cache local em SQLite com TTL para respostas de enriquecimento web."""

    def __init__(self, db_path: str | Path = "data/enrichment_cache.sqlite3", ttl_seconds: int = 7 * 86400) -> None:
        self.db_path = Path(db_path)
        self.ttl_seconds = ttl_seconds
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS website_cache (
                    url TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    cached_at REAL NOT NULL
                )
                """
            )
            conn.commit()

    def get(self, url: str) -> WebsiteSnapshot | None:
        now = time.time()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json, cached_at FROM website_cache WHERE url = ?",
                (url,),
            ).fetchone()

        if row is None:
            return None

        payload_json, cached_at = row
        if (now - float(cached_at)) > self.ttl_seconds:
            self.delete(url)
            return None

        data = json.loads(payload_json)
        return WebsiteSnapshot.model_validate(data)

    def set(self, url: str, snapshot: WebsiteSnapshot) -> None:
        now = time.time()
        payload_json = snapshot.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO website_cache (url, payload_json, cached_at)
                VALUES (?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    cached_at = excluded.cached_at
                """,
                (url, payload_json, now),
            )
            conn.commit()

    def delete(self, url: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM website_cache WHERE url = ?", (url,))
            conn.commit()