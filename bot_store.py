# -*- coding: utf-8 -*-
"""Bảng của bot trong lich_su.db (dùng chung CSDL với bộ quét, nhưng bảng riêng tiền tố bot_)."""
import json
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS bot_signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_ms INTEGER, mode TEXT, symbol TEXT, score REAL, price REAL,
    decision TEXT,            -- vao | bo_qua
    reason TEXT, details TEXT
);
CREATE TABLE IF NOT EXISTS bot_trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mode TEXT, symbol TEXT, side TEXT, status TEXT,      -- status: mo | dong
    opened_ms INTEGER, closed_ms INTEGER,
    entry_price REAL, qty REAL, sl REAL, tp REAL, leverage INTEGER, margin REAL, risk_usdt REAL,
    client_order_id TEXT, sl_client_id TEXT, tp_client_id TEXT,
    exit_price REAL, exit_reason TEXT,                   -- SL | TP | SL_hoa_von | SL_bam_gia | het_gio | dong_tay | dong_tren_app | dong_tat_ca | loi_dat_sl
    pnl_gross REAL, fees REAL, funding REAL, pnl_net REAL,
    signal_id INTEGER, notes TEXT
);
CREATE INDEX IF NOT EXISTS idx_bot_trades ON bot_trades(mode, status, symbol);
CREATE TABLE IF NOT EXISTS bot_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_ms INTEGER, mode TEXT, level TEXT, kind TEXT, symbol TEXT, message TEXT
);
CREATE TABLE IF NOT EXISTS bot_state (
    key TEXT PRIMARY KEY, value TEXT
);
"""


class BotStore:
    def __init__(self, path, shared=False):
        # shared=True: dùng chung giữa các luồng của ứng dụng (mọi thao tác đã được tuần tự hoá bằng TRADE_LOCK)
        self.conn = sqlite3.connect(path, timeout=30, check_same_thread=not shared)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        # nâng cấp CSDL cũ: quản lý lệnh nâng cao (TP1/TP2, hòa vốn, trailing) và nguồn lệnh (bot / lệnh tay trên app)
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(bot_trades)")}
        for col, decl in (("qty_init", "REAL"), ("tp1", "REAL"), ("tp1_qty", "REAL"), ("tp1_client_id", "TEXT"),
                          ("tp1_done", "INTEGER DEFAULT 0"), ("best_price", "REAL"), ("atr", "REAL"),
                          ("sl_version", "INTEGER DEFAULT 0"), ("source", "TEXT DEFAULT 'bot'")):
            if col not in cols:
                self.conn.execute(f"ALTER TABLE bot_trades ADD COLUMN {col} {decl}")
        self.conn.commit()

    def _exec(self, sql, args=()):
        cur = self.conn.execute(sql, args)
        self.conn.commit()
        return cur

    # ---------------- tín hiệu / sự kiện
    def add_signal(self, mode, row, decision, reason, details=None):
        return self._exec(
            "INSERT INTO bot_signals(ts_ms, mode, symbol, score, price, decision, reason, details) VALUES (?,?,?,?,?,?,?,?)",
            (int(time.time() * 1000), mode, row["symbol"], row.get("score"), row.get("price"), decision, reason,
             json.dumps(details or {}, ensure_ascii=False, default=str))).lastrowid

    def event(self, mode, level, kind, message, symbol=None):
        self._exec("INSERT INTO bot_events(ts_ms, mode, level, kind, symbol, message) VALUES (?,?,?,?,?,?)",
                   (int(time.time() * 1000), mode, level, kind, symbol, message))

    # ---------------- lệnh
    def open_trade(self, **kw):
        kw.setdefault("status", "mo")
        kw.setdefault("opened_ms", int(time.time() * 1000))
        cols = ",".join(kw)
        return self._exec(f"INSERT INTO bot_trades({cols}) VALUES ({','.join('?' * len(kw))})",
                          tuple(kw.values())).lastrowid

    def update_trade(self, trade_id, **kw):
        sets = ",".join(f"{k}=?" for k in kw)
        self._exec(f"UPDATE bot_trades SET {sets} WHERE id=?", (*kw.values(), trade_id))

    def open_trades(self, mode):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM bot_trades WHERE mode=? AND status='mo' ORDER BY id", (mode,))]

    def pending_trades(self, mode):
        """Lệnh vào đã ghi trước khi gửi lên sàn nhưng chưa xác nhận khớp (status 'cho')."""
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM bot_trades WHERE mode=? AND status='cho' ORDER BY id", (mode,))]

    def closed_trades(self, mode=None, since_ms=0):
        if mode:
            q, a = "SELECT * FROM bot_trades WHERE status='dong' AND mode=? AND closed_ms>=? ORDER BY closed_ms", (mode, since_ms)
        else:
            q, a = "SELECT * FROM bot_trades WHERE status='dong' AND closed_ms>=? ORDER BY closed_ms", (since_ms,)
        return [dict(r) for r in self.conn.execute(q, a)]

    def get_trade(self, trade_id):
        r = self.conn.execute("SELECT * FROM bot_trades WHERE id=?", (trade_id,)).fetchone()
        return dict(r) if r else None

    def last_stop_loss_ms(self, mode, symbol):
        r = self.conn.execute("SELECT MAX(closed_ms) FROM bot_trades WHERE mode=? AND symbol=? AND exit_reason='SL'",
                              (mode, symbol)).fetchone()
        return r[0] if r and r[0] else None

    def realized_since(self, mode, since_ms):
        r = self.conn.execute("SELECT COALESCE(SUM(pnl_net),0) FROM bot_trades WHERE mode=? AND status='dong' "
                              "AND closed_ms>=?", (mode, since_ms)).fetchone()
        return float(r[0] or 0)

    # ---------------- trạng thái
    def get_state(self, key, default=None):
        r = self.conn.execute("SELECT value FROM bot_state WHERE key=?", (key,)).fetchone()
        return json.loads(r[0]) if r else default

    def set_state(self, key, value):
        self._exec("INSERT OR REPLACE INTO bot_state(key, value) VALUES (?,?)", (key, json.dumps(value)))
