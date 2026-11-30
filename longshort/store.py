# -*- coding: utf-8 -*-
"""
Lưu trữ SQLite (theo lược đồ trong tài liệu): setups, signals, outcomes, journal (nhật ký người dùng).
Mỗi luồng dùng kết nối riêng. Mọi mốc thời gian là UTC (ms).
"""
import json
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS setups (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, symbol TEXT, direction INTEGER, total_score REAL,
  module_scores TEXT, regime TEXT, kind TEXT, status TEXT, expires_at INTEGER, data TEXT);
CREATE TABLE IF NOT EXISTS signals (
  id INTEGER PRIMARY KEY AUTOINCREMENT, setup_id INTEGER, ts INTEGER, symbol TEXT, direction INTEGER, grade TEXT,
  grade_raw TEXT, entry REAL, stop REAL, target REAL, size REAL, leverage INTEGER, rr REAL, reasons TEXT,
  counter_arguments TEXT, regime TEXT, kind TEXT, total REAL, data TEXT);
CREATE TABLE IF NOT EXISTS outcomes (
  signal_id INTEGER PRIMARY KEY, taken INTEGER DEFAULT 0, exit_ts INTEGER, exit_price REAL, r_multiple REAL,
  paper_r REAL, paper_result TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS decisions (
  ts INTEGER, symbol TEXT, conclusion TEXT, total REAL, data TEXT, PRIMARY KEY (ts, symbol));
CREATE INDEX IF NOT EXISTS ix_setups_status ON setups(status);
CREATE INDEX IF NOT EXISTS ix_signals_ts ON signals(ts);
"""


class Store:
    def __init__(self, path):
        self.conn = sqlite3.connect(path, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    # ---------------------------------------------------------------- thiết lập
    def active_setups(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM setups WHERE status='CHỜ'")]

    def add_setup(self, st):
        cur = self.conn.execute(
            "INSERT INTO setups (ts,symbol,direction,total_score,module_scores,regime,kind,status,expires_at,data)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (st["t"], st["sym"], st["huong"], st["tong"], json.dumps(st["diem_module"]), st["che_do"], st["kieu"],
             "CHỜ", st["het_han"], json.dumps(st, ensure_ascii=False)))
        self.conn.commit()
        return cur.lastrowid

    def set_data(self, sid, data):
        self.conn.execute("UPDATE setups SET data=? WHERE id=?", (json.dumps(data, ensure_ascii=False), sid))
        self.conn.commit()

    def recent_signal(self, sym, direction, since_ms):
        return self.conn.execute("SELECT COUNT(*) FROM signals WHERE symbol=? AND direction=? AND ts>=?",
                                 (sym, direction, since_ms)).fetchone()[0] > 0

    def set_status(self, sid, status):
        self.conn.execute("UPDATE setups SET status=? WHERE id=?", (status, sid))
        self.conn.commit()

    # ---------------------------------------------------------------- tín hiệu
    def add_signal(self, setup_id, res, grade, raw, plan):
        cur = self.conn.execute(
            "INSERT INTO signals (setup_id,ts,symbol,direction,grade,grade_raw,entry,stop,target,size,leverage,rr,reasons,"
            "counter_arguments,regime,kind,total,data) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (setup_id, res["t"], res["sym"], res["huong"], grade, raw, plan["vao"], plan["stop"], plan["muc_tieu"],
             plan["kl_coin"], plan["don_bay"], plan["rr"],
             json.dumps({m: v["ly_do"] for m, v in res["modules"].items()}, ensure_ascii=False),
             json.dumps(res["phan_bien"], ensure_ascii=False), res["che_do"], res["kieu"], res["tong"],
             json.dumps({"plan": plan, "diem": {m: v["diem"] for m, v in res["modules"].items()}}, ensure_ascii=False)))
        self.conn.execute("INSERT OR IGNORE INTO outcomes (signal_id) VALUES (?)", (cur.lastrowid,))
        self.conn.commit()
        return cur.lastrowid

    def signals(self, limit=200):
        q = ("SELECT s.*, o.taken, o.exit_ts, o.exit_price, o.r_multiple, o.paper_r, o.paper_result, o.notes "
             "FROM signals s LEFT JOIN outcomes o ON o.signal_id=s.id ORDER BY s.ts DESC LIMIT ?")
        return [dict(r) for r in self.conn.execute(q, (limit,))]

    def open_paper(self):
        q = ("SELECT s.* FROM signals s JOIN outcomes o ON o.signal_id=s.id WHERE o.paper_result IS NULL")
        return [dict(r) for r in self.conn.execute(q)]

    def set_paper(self, sid, result, r):
        self.conn.execute("UPDATE outcomes SET paper_result=?, paper_r=? WHERE signal_id=?", (result, r, sid))
        self.conn.commit()

    def journal(self, sid, taken, exit_price=None, r=None, notes=None):
        """Người dùng ghi lại có vào lệnh không và kết quả thật."""
        self.conn.execute("UPDATE outcomes SET taken=?, exit_price=?, r_multiple=?, notes=?, exit_ts=? WHERE signal_id=?",
                          (1 if taken else 0, exit_price, r, notes, int(time.time() * 1000) if r is not None else None, sid))
        self.conn.commit()

    def journal_ctx(self, now_ms, risk_pct):
        """Số vị thế đang mở (đã vào, chưa ghi kết quả) và % vốn đã lỗ trong ngày (UTC)."""
        day0 = now_ms - now_ms % 86_400_000
        open_n = self.conn.execute("SELECT COUNT(*) FROM outcomes WHERE taken=1 AND r_multiple IS NULL").fetchone()[0]
        lost = self.conn.execute("SELECT COALESCE(SUM(r_multiple),0) FROM outcomes WHERE taken=1 AND exit_ts>=? AND r_multiple<0",
                                 (day0,)).fetchone()[0]
        return {"dang_mo": open_n, "lo_hom_nay_pct": -lost * risk_pct}

    def save_decision(self, ts, sym, concl, total, data):
        self.conn.execute("INSERT OR REPLACE INTO decisions VALUES (?,?,?,?,?)", (ts, sym, concl, total, data))
        self.conn.commit()

    def paper_by_group(self):
        q = ("SELECT s.direction, s.grade_raw, s.regime, s.kind, o.paper_r FROM signals s JOIN outcomes o "
             "ON o.signal_id=s.id WHERE o.paper_r IS NOT NULL ORDER BY s.ts")
        return [dict(r) for r in self.conn.execute(q)]
