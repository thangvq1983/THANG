# -*- coding: utf-8 -*-
"""
Lưu trữ SQLite cho module thu thập dữ liệu.
- Mỗi loại dữ liệu một bảng; khóa chính luôn gồm (symbol, interval, ts) – ghi kiểu upsert nên chạy lại không trùng.
- Mọi thời gian là UTC, mili giây. Mỗi dòng có fetched_at (lúc lấy về).
- Bảng liq cộng dồn (upsert cộng thêm) vì luồng thanh lý ghi phần chênh lệch mỗi phút.
"""
import os
import sqlite3
import threading
import time

SCHEMA = {
    "symbols": """symbol TEXT PRIMARY KEY, base TEXT, status TEXT, contract_type TEXT, tick_size REAL, step_size REAL,
                  onboard_date INTEGER, funding_interval_h REAL, fetched_at INTEGER""",
    "klines": """symbol TEXT, interval TEXT, ts INTEGER, o REAL, h REAL, l REAL, c REAL, v REAL, qv REAL, trades INTEGER,
                 taker_buy_v REAL, taker_buy_qv REAL, close_time INTEGER, fetched_at INTEGER,
                 PRIMARY KEY (symbol, interval, ts)""",
    "ticker": """symbol TEXT, interval TEXT, ts INTEGER, last REAL, open REAL, high REAL, low REAL, pct REAL, volume REAL,
                 quote_volume REAL, fetched_at INTEGER, PRIMARY KEY (symbol, interval, ts)""",
    "premium": """symbol TEXT, interval TEXT, ts INTEGER, mark REAL, index_price REAL, funding REAL, next_funding INTEGER,
                  interest REAL, fetched_at INTEGER, PRIMARY KEY (symbol, interval, ts)""",
    "funding": """symbol TEXT, interval TEXT, ts INTEGER, rate REAL, mark REAL, fetched_at INTEGER,
                  PRIMARY KEY (symbol, interval, ts)""",
    "oi": """symbol TEXT, interval TEXT, ts INTEGER, oi REAL, fetched_at INTEGER, PRIMARY KEY (symbol, interval, ts)""",
    "oi_hist": """symbol TEXT, interval TEXT, ts INTEGER, oi REAL, oi_value REAL, fetched_at INTEGER,
                  PRIMARY KEY (symbol, interval, ts)""",
    "ratio": """symbol TEXT, kind TEXT, interval TEXT, ts INTEGER, long_pct REAL, short_pct REAL, ratio REAL,
                fetched_at INTEGER, PRIMARY KEY (symbol, kind, interval, ts)""",
    "taker": """symbol TEXT, interval TEXT, ts INTEGER, buy_vol REAL, sell_vol REAL, ratio REAL, fetched_at INTEGER,
                PRIMARY KEY (symbol, interval, ts)""",
    "depth": """symbol TEXT, interval TEXT, ts INTEGER, mid REAL, spread_pct REAL, bid_1 REAL, ask_1 REAL, bid_2 REAL,
                ask_2 REAL, phu_bid_pct REAL, phu_ask_pct REAL, fetched_at INTEGER, PRIMARY KEY (symbol, interval, ts)""",
    "liq": """symbol TEXT, interval TEXT, ts INTEGER, long_usd REAL, short_usd REAL, long_n INTEGER, short_n INTEGER,
              fetched_at INTEGER, PRIMARY KEY (symbol, interval, ts)""",
    "market": """symbol TEXT, interval TEXT, ts INTEGER, value REAL, fetched_at INTEGER, PRIMARY KEY (symbol, interval, ts)""",
    "runs": """kind TEXT, interval TEXT, ts INTEGER, seconds REAL, ok INTEGER, errors INTEGER, note TEXT,
               PRIMARY KEY (kind, interval, ts)""",
}
INDEXES = ["CREATE INDEX IF NOT EXISTS ix_liq_ts ON liq(interval, ts)"]


def now_ms():
    return int(time.time() * 1000)


class DB:
    def __init__(self, path):
        d = os.path.dirname(os.path.abspath(path))
        os.makedirs(d, exist_ok=True)
        self.path = path
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        for t, cols in SCHEMA.items():
            self.conn.execute(f"CREATE TABLE IF NOT EXISTS {t} ({cols})")
        for ix in INDEXES:
            self.conn.execute(ix)
        self.conn.commit()

    def close(self):
        with self.lock:
            self.conn.close()

    # ---------------------------------------------------------------- ghi
    def upsert(self, table, rows, add_cols=()):
        """Ghi nhiều dòng (list dict, cùng khóa). Trùng khóa chính: ghi đè (hoặc cộng thêm với cột trong add_cols)."""
        if not rows:
            return 0
        cols = list(rows[0].keys())
        pk = self._pk(table)
        upd = [c for c in cols if c not in pk]
        sets = ", ".join(f"{c}={table}.{c}+excluded.{c}" if c in add_cols else f"{c}=excluded.{c}" for c in upd)
        sql = (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) "
               f"ON CONFLICT ({', '.join(pk)}) DO " + (f"UPDATE SET {sets}" if sets else "NOTHING"))
        with self.lock:
            self.conn.executemany(sql, [tuple(r[c] for c in cols) for r in rows])
            self.conn.commit()
        return len(rows)

    _PK = {}

    def _pk(self, table):
        if table not in self._PK:
            info = self.conn.execute(f"PRAGMA table_info({table})").fetchall()
            self._PK[table] = [r["name"] for r in sorted((r for r in info if r["pk"]), key=lambda r: r["pk"])]
        return self._PK[table]

    def prune(self, days_by_table):
        n = 0
        with self.lock:
            for t, days in (days_by_table or {}).items():
                if days and t in SCHEMA and t != "symbols":
                    cur = self.conn.execute(f"DELETE FROM {t} WHERE ts < ?", (now_ms() - int(days) * 86_400_000,))
                    n += cur.rowcount
            self.conn.commit()
        return n

    def log_run(self, kind, seconds, ok, errors, note=""):
        self.upsert("runs", [{"kind": kind, "interval": "-", "ts": now_ms(), "seconds": round(seconds, 2), "ok": ok,
                              "errors": errors, "note": note[:2000]}])

    def execute(self, sql, args=()):
        with self.lock:
            cur = self.conn.execute(sql, args)
            self.conn.commit()
            return cur.rowcount

    # ---------------------------------------------------------------- đọc
    def q(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def one(self, sql, args=()):
        r = self.q(sql, args)
        return r[0] if r else None

    def last_ts(self, table, symbol, interval, kind=None):
        if kind is None:
            r = self.one(f"SELECT MAX(ts) t FROM {table} WHERE symbol=? AND interval=?", (symbol, interval))
        else:
            r = self.one(f"SELECT MAX(ts) t FROM {table} WHERE symbol=? AND interval=? AND kind=?", (symbol, interval, kind))
        return r["t"] if r else None

    def latest(self, table, symbol, interval=None):
        if interval is None:
            return self.one(f"SELECT * FROM {table} WHERE symbol=? ORDER BY ts DESC LIMIT 1", (symbol,))
        return self.one(f"SELECT * FROM {table} WHERE symbol=? AND interval=? ORDER BY ts DESC LIMIT 1", (symbol, interval))

    def series(self, table, symbol, interval, since=None, limit=None, kind=None):
        """Chuỗi tăng dần theo thời gian."""
        sql = f"SELECT * FROM {table} WHERE symbol=? AND interval=?"
        args = [symbol, interval]
        if kind is not None:
            sql += " AND kind=?"
            args.append(kind)
        if since is not None:
            sql += " AND ts>=?"
            args.append(int(since))
        sql += " ORDER BY ts DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        return list(reversed(self.q(sql, args)))
