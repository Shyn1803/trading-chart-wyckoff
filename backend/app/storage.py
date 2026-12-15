import json
import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from app.models import Candle, INTERVALS, SYMBOL_META


class Storage:
    def __init__(self, path: str | None = None):
        path = path or os.getenv("DATABASE_PATH", "data/wyckoff.db")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS candles(source TEXT,symbol TEXT,timeframe TEXT,time INTEGER,payload TEXT,
              PRIMARY KEY(source,symbol,timeframe,time));
            CREATE TABLE IF NOT EXISTS signals(id TEXT PRIMARY KEY,symbol TEXT,timeframe TEXT,source TEXT,
              created INTEGER,updated INTEGER,payload TEXT);
            CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY,signal_id TEXT,created INTEGER,payload TEXT);
            CREATE TABLE IF NOT EXISTS alerts(id TEXT PRIMARY KEY,symbol TEXT,price REAL,condition TEXT,note TEXT,
              created INTEGER,triggered INTEGER);
            CREATE TABLE IF NOT EXISTS observations(symbol TEXT PRIMARY KEY,price REAL,updated INTEGER);
        """)
        self.db.commit()
        if "source" not in {
            r["name"] for r in self.db.execute("PRAGMA table_info(alerts)")
        }:
            self.db.execute(
                "ALTER TABLE alerts ADD COLUMN source TEXT NOT NULL DEFAULT ''"
            )
            self.db.execute(
                "UPDATE alerts SET source=CASE WHEN symbol='BTCUSDT' THEN 'binance' ELSE 'deriv' END"
            )
            self.db.commit()

    def save_bars(self, source: str, symbol: str, timeframe: str, bars: list[Candle]):
        with self.lock, self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO candles VALUES(?,?,?,?,?)",
                [
                    (source, symbol, timeframe, b.time, b.model_dump_json())
                    for b in bars
                ],
            )

    def load_bars(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 1000,
        source: str | None = None,
        end: int | None = None,
    ) -> tuple[str, list[Candle]]:
        with self.lock:
            if source is None:
                row = self.db.execute(
                    "SELECT source FROM candles WHERE symbol=? AND timeframe=? ORDER BY time DESC LIMIT 1",
                    (symbol, timeframe),
                ).fetchone()
                if not row:
                    return "", []
                source = row["source"]
            # Older Deriv history requests persisted a partial first candle at
            # an off-grid timestamp. Filter before LIMIT so chart and analysis
            # receive the requested number of complete timeframe slots.
            grid_clause = " AND time % ? = 0" if source == "deriv" and timeframe in INTERVALS else ""
            params = [symbol, timeframe, source, end or 2**62]
            if grid_clause:
                params.append(INTERVALS[timeframe])
            params.append(limit)
            rows = self.db.execute(
                "SELECT payload FROM candles WHERE symbol=? AND timeframe=? AND source=? AND time < ?"
                + grid_clause + " ORDER BY time DESC LIMIT ?",
                params,
            ).fetchall()
        return source, [
            Candle.model_validate_json(r["payload"]) for r in reversed(rows)
        ]

    def record_signals(self, plans: list[dict]):
        now = int(time.time())
        with self.lock, self.db:
            for p in plans:
                payload = json.dumps(p, ensure_ascii=False)
                old = self.db.execute(
                    "SELECT payload FROM signals WHERE id=?", (p["id"],)
                ).fetchone()
                if old and old["payload"] == payload:
                    continue
                self.db.execute(
                    "INSERT INTO revisions(signal_id,created,payload) VALUES(?,?,?)",
                    (p["id"], now, payload),
                )
                self.db.execute(
                    "INSERT INTO signals VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET updated=excluded.updated,payload=excluded.payload",
                    (
                        p["id"],
                        p["symbol"],
                        p["timeframe"],
                        p["source"],
                        now,
                        now,
                        payload,
                    ),
                )

    def signals(self, symbol: str | None = None, strategy: str | None = None):
        with self.lock:
            predicates, params = [], []
            if symbol:
                predicates.append("symbol=?"); params.append(symbol)
            if strategy:
                predicates.append("COALESCE(json_extract(payload,'$.strategy'),'legacy')=?"); params.append(strategy)
            query = "SELECT * FROM signals" + (" WHERE " + " AND ".join(predicates) if predicates else "") + " ORDER BY updated DESC LIMIT 200"
            rows = self.db.execute(query, params).fetchall()
        return [
            json.loads(r["payload"])
            | {"recorded_at": r["created"], "updated_at": r["updated"]}
            for r in rows
        ]

    def add_alert(self, data: dict):
        row = data | {
            "id": uuid.uuid4().hex,
            "created": int(time.time()),
            "triggered": None,
            "source": data.get("source")
            or SYMBOL_META.get(data["symbol"], {}).get("source", "deriv"),
        }
        with self.lock, self.db:
            self.db.execute(
                "INSERT INTO alerts(id,symbol,price,condition,note,created,triggered,source) VALUES(:id,:symbol,:price,:condition,:note,:created,:triggered,:source)",
                row,
            )
        return row

    def alerts(self):
        with self.lock:
            return [
                dict(r)
                for r in self.db.execute(
                    "SELECT * FROM alerts ORDER BY created DESC LIMIT 200"
                )
            ]

    def delete_alert(self, alert_id: str):
        with self.lock, self.db:
            self.db.execute("DELETE FROM alerts WHERE id=?", (alert_id,))

    def observe(self, symbol: str, price: float, source: str | None = None):
        now = int(time.time())
        source = source or SYMBOL_META.get(symbol, {}).get("source", "deriv")
        with self.lock, self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO observations VALUES(?,?,?)",
                (symbol, price, now),
            )
            self.db.execute(
                'UPDATE alerts SET triggered=? WHERE symbol=? AND source=? AND triggered IS NULL AND ((condition="above" AND price<=?) OR (condition="below" AND price>=?))',
                (now, symbol, source, price, price),
            )

    def close(self):
        with self.lock:
            self.db.close()
