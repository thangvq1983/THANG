# -*- coding: utf-8 -*-
"""Lưu kết quả quét vào SQLite để kiểm chứng (review) sau này."""
import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_ms INTEGER NOT NULL,
    n_candidates INTEGER
);
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER NOT NULL REFERENCES scans(id),
    ts_ms INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    score REAL,
    price REAL,
    change_24h REAL,
    funding_pct REAL,
    oi_chg_4h REAL,
    oi_chg_24h REAL,
    ls_global REAL,
    ls_top REAL,
    rsi_1h REAL,
    rsi_4h REAL,
    dist_from_high_pct REAL,
    quote_volume_24h REAL,
    danger INTEGER,
    flags TEXT,
    explanation TEXT,
    details TEXT
);
CREATE INDEX IF NOT EXISTS idx_results_ts ON results(ts_ms);
CREATE INDEX IF NOT EXISTS idx_results_sym ON results(symbol, ts_ms);
CREATE TABLE IF NOT EXISTS upbit_markets (
    base TEXT PRIMARY KEY,
    first_seen_ms INTEGER
);
CREATE TABLE IF NOT EXISTS outcomes (
    result_id INTEGER PRIMARY KEY REFERENCES results(id),
    ret_4h REAL, ret_12h REAL, ret_24h REAL,
    max_up_24h REAL, max_down_24h REAL, max_up_before_low REAL,
    complete INTEGER
);
"""


def _plan_cols(pl):
    if not pl:
        return (None, None, None, None, None, None)
    return (pl["side"], pl["entry"], pl["sl"], pl["tp1"], pl["tp2"], int(bool(pl.get("in_zone"))))


class Store:
    def __init__(self, path):
        self.conn = sqlite3.connect(path, timeout=30)  # app và bot có thể ghi cùng lúc
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        # nâng cấp CSDL của phiên bản cũ
        self._add_column("scans", "mode", "TEXT DEFAULT 'short'")
        self._add_column("results", "mode", "TEXT DEFAULT 'short'")
        self._add_column("outcomes", "max_down_before_high", "REAL")
        for col in ("plan_entry", "plan_sl", "plan_tp1", "plan_tp2"):
            self._add_column("results", col, "REAL")
        self._add_column("results", "plan_side", "TEXT")
        self._add_column("results", "plan_now", "INTEGER")  # 1 = giá đã trong vùng, vào ngay theo giá thị trường
        self._add_column("outcomes", "plan_filled", "INTEGER")
        self._add_column("outcomes", "plan_result", "TEXT")
        self._add_column("outcomes", "plan_r", "REAL")
        self.conn.commit()

    def _add_column(self, table, col, decl):
        cols = [r[1] for r in self.conn.execute(f"PRAGMA table_info({table})")]
        if col not in cols:
            self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")

    def save_scan(self, ts_ms, rows, mode="short"):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO scans(ts_ms, n_candidates, mode) VALUES (?, ?, ?)", (ts_ms, len(rows), mode))
        scan_id = cur.lastrowid
        for r in rows:
            cur.execute(
                """INSERT INTO results(scan_id, ts_ms, symbol, score, price, change_24h, funding_pct,
                   oi_chg_4h, oi_chg_24h, ls_global, ls_top, rsi_1h, rsi_4h, dist_from_high_pct,
                   quote_volume_24h, danger, flags, explanation, details, mode,
                   plan_side, plan_entry, plan_sl, plan_tp1, plan_tp2, plan_now)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (scan_id, ts_ms, r["symbol"], r["score"], r["price"], r["change_24h"], r["funding_pct"],
                 r["oi_chg_4h"], r["oi_chg_24h"], r["ls_global"], r["ls_top"], r["rsi_1h"], r["rsi_4h"],
                 r["dist_from_high_pct"], r["quote_volume_24h"], int(r["danger"]),
                 " | ".join(r["flags"]), r["explanation"],
                 json.dumps({k: v for k, v in r.items() if not k.startswith("_") and
                             isinstance(v, (int, float, str, bool, type(None)))}, ensure_ascii=False), mode,
                 *_plan_cols(r.get("plan"))))
        self.conn.commit()
        return scan_id

    def results_since(self, since_ms, mode="short"):
        return self.conn.execute(
            "SELECT r.*, o.ret_4h, o.ret_12h, o.ret_24h, o.max_up_24h, o.max_down_24h, "
            "o.max_up_before_low, o.max_down_before_high, o.plan_filled, o.plan_result, o.plan_r, "
            "CASE WHEN o.max_down_before_high IS NULL THEN 0 "
            "     WHEN r.plan_entry IS NOT NULL AND o.plan_result IS NULL THEN 0 ELSE o.complete END AS complete "
            "FROM results r LEFT JOIN outcomes o ON o.result_id = r.id "
            "WHERE r.ts_ms >= ? AND COALESCE(r.mode, 'short') = ? ORDER BY r.ts_ms", (since_ms, mode)).fetchall()

    def save_outcome(self, result_id, o):
        self.conn.execute(
            "INSERT OR REPLACE INTO outcomes(result_id, ret_4h, ret_12h, ret_24h, max_up_24h, max_down_24h, "
            "max_up_before_low, max_down_before_high, complete, plan_filled, plan_result, plan_r) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (result_id, o["ret_4h"], o["ret_12h"], o["ret_24h"], o["max_up_24h"], o["max_down_24h"],
             o["max_up_before_low"], o["max_down_before_high"], int(o["complete"]),
             o.get("plan_filled"), o.get("plan_result"), o.get("plan_r")))
        self.conn.commit()

    def upbit_first_seen(self, bases, now_ms):
        """Ghi nhận coin KRW của Upbit; coin xuất hiện lần đầu (sau lần chạy đầu tiên) được đánh dấu thời điểm."""
        known = {r[0]: r[1] for r in self.conn.execute("SELECT base, first_seen_ms FROM upbit_markets")}
        first_run = not known
        for b in bases:
            if b not in known:
                ts = 0 if first_run else now_ms  # lần chạy đầu: không biết coin nào mới
                self.conn.execute("INSERT INTO upbit_markets(base, first_seen_ms) VALUES (?, ?)", (b, ts))
                known[b] = ts
        self.conn.commit()
        return known
