# -*- coding: utf-8 -*-
"""
Agent tìm coin vào lệnh Binance Futures – chạy trên máy chủ đám mây (nơi Binance Futures trả HTTP 451).

Chạy nguyên bộ chấm điểm của scanner (danh sách SUY YẾU để short, SẮP TĂNG để long) trên dữ liệu
từ bitget_adapter (Bitget + OKX, giới hạn trong các coin có trên Binance Futures).

    python cloud_agent.py              # quét 1 lượt
Kết quả trong ket_qua/:
    agent_moi_nhat.html   trang báo cáo đầy đủ (xem được trên điện thoại)
    agent_tom_tat.md      tóm tắt các lệnh gợi ý (để gửi thông báo)
    agent_ket_qua.json    dữ liệu thô của lượt quét
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import report_html  # noqa: E402
import scanner as sc  # noqa: E402
from bitget_adapter import BitgetAsBinance  # noqa: E402
from storage import Store  # noqa: E402

VN = timezone(timedelta(hours=7))
# Khối lượng futures trên Bitget chỉ khoảng 1/10 Binance (đo 12/2026): hạ các ngưỡng khối lượng tương ứng để lọc
# được cùng nhóm coin như khi chạy trên Binance.
VOL_SCALE = 0.1


def scale_volume_thresholds(node):
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, (int, float)) and "volume_usdt" in k:
                node[k] = v * VOL_SCALE
            else:
                scale_volume_thresholds(v)


def fmt_px(x):
    if x is None:
        return "–"
    return f"{x:,.2f}" if x >= 100 else f"{x:.4g}" if x >= 1 else f"{x:.4g}"


def pick_line(r):
    p = r.get("plan") or {}
    side = "SHORT" if r["mode"] == "short" else "LONG"
    sym = r["symbol"]
    head = f"**{sym} – {side}** · điểm {r['score']:.0f} · giá {fmt_px(r['price'])} · 24h {r['change_24h']:+.1f}%"
    if p:
        lo, hi = p.get("entry_lo", p["entry"]), p.get("entry_hi", p["entry"])
        zone = fmt_px(p["entry"]) if abs(hi - lo) < 1e-12 else f"{fmt_px(lo)}–{fmt_px(hi)}"
        head += (f"\n  Vào {zone} · SL {fmt_px(p['sl'])} · TP1 {fmt_px(p['tp1'])} · TP2 {fmt_px(p['tp2'])}"
                 f" · R:R {p['rr1']:.1f}")
    plus = sorted(r.get("_plus") or [], key=lambda x: -x[0])[:3]
    why = [re.sub(r"\s+", " ", str(x[1])).strip() for x in plus]
    if why:
        head += "\n  Lý do: " + "; ".join(why)
    return head


TITLE = "Agent coin Binance Futures"
SEARCH = ("Bảng kết quả quét Binance Futures tự động: danh sách coin tăng mạnh đang suy yếu để short và coin có "
          "dấu hiệu sắp tăng để long, kèm điểm, lý do và kế hoạch vào lệnh (vùng vào, cắt lỗ, chốt lời). "
          "Giống một bảng lọc coin / crypto screener xem trên điện thoại.")


def make_static(path):
    """Trang tĩnh (không có máy chủ ứng dụng): tắt các nút gọi /api, đặt tiêu đề cố định."""
    with open(path, encoding="utf-8") as f:
        h = f.read()
    h = h.replace("const isApp = location.protocol.startsWith('http');", "const isApp = false;")
    h = re.sub(r"<title>.*?</title>", f'<title>{TITLE}</title><meta name="claude:search" content="{SEARCH}">', h,
               count=1)
    report_html.atomic_write(path, h)


def main():
    cfg = sc.load_config(os.path.join(BASE_DIR, "config.yaml"))
    cfg["report"]["open_browser"] = False
    scale_volume_thresholds(cfg)
    out_dir = sc.report.ensure_dir(sc.resolve(cfg["report"]["output_dir"]))
    sc.setup_logging(out_dir)
    cfg.setdefault("extras", {})["liquidations"] = False  # websocket thanh lý của Binance bị chặn
    store = Store(os.path.join(out_dir, "agent_lich_su.db"))
    client = BitgetAsBinance(timeout=cfg["api"]["timeout_s"], max_retries=cfg["api"]["max_retries"])
    modes = [m for m in sc.ALL_MODES if m in (cfg.get("modes") or sc.ALL_MODES)]

    results, ts_ms, ctx = sc.scan_once(client, cfg, store, modes)
    verdict = sc.build_verdict(results, cfg)
    ts = datetime.fromtimestamp(ts_ms / 1000, VN)
    tstr = f"{ts:%d/%m/%Y %H:%M} giờ VN (nguồn Bitget/OKX)"
    notes = {"short": f"tăng 24h ≥ {cfg['candidates']['min_change_pct']}%",
             "pump": f"lọc 2 tầng từ coin có giá 24h < {cfg['pump']['candidates']['max_change_pct']}%"}
    html_path = os.path.join(out_dir, "agent_moi_nhat.html")
    report_html.write_html(list(results.items()), cfg, html_path, tstr, notes, ctx=ctx, verdict=verdict)
    make_static(html_path)

    th = cfg["report"]["verdict_score"]
    L = [f"# Agent coin Binance Futures – {ts:%d/%m/%Y %H:%M} giờ VN", ""]
    if ctx.get("btc_text"):
        L.append(f"- {ctx['btc_text']}")
    if ctx.get("fear_greed") is not None:
        L.append(f"- Fear & Greed: {ctx['fear_greed']} ({ctx.get('fear_greed_text', '')})")
    L.append("")
    for mode, title in (("short", "Gợi ý SHORT (coin tăng mạnh đang suy yếu)"),
                        ("pump", "Gợi ý LONG (coin có dấu hiệu sắp tăng)")):
        if mode not in results:
            continue
        picks = verdict.get(mode) or []
        L.append(f"## {title}: {len(picks)} coin đạt ≥ {th} điểm, không cờ đỏ, R:R tốt")
        L += [pick_line(r) for r in picks] or ["- Chưa có coin đủ điều kiện."]
        near = [r for r in results[mode] if r not in picks and not r["danger"]][:3]
        if near:
            L.append("Theo dõi thêm: " + ", ".join(f"{r['symbol']} ({r['score']:.0f})" for r in near))
        L.append("")
    L.append("_Công cụ lọc tham khảo, không phải lời khuyên đầu tư. Kiểm tra lại giá trên Binance trước khi vào lệnh._")
    md = "\n".join(L)
    with open(os.path.join(out_dir, "agent_tom_tat.md"), "w", encoding="utf-8") as f:
        f.write(md)

    def slim(r):
        keep = ("symbol", "mode", "score", "price", "change_24h", "danger", "flags", "explanation", "plan")
        return {k: r.get(k) for k in keep}
    with open(os.path.join(out_dir, "agent_ket_qua.json"), "w", encoding="utf-8") as f:
        json.dump({"ts_ms": ts_ms, "ctx": ctx, "results": {m: [slim(r) for r in rows] for m, rows in results.items()},
                   "verdict": {m: [r["symbol"] for r in v] for m, v in verdict.items()}},
                  f, ensure_ascii=False, default=str, indent=1)
    print(md)
    print(f"\nTrang báo cáo: {html_path}")


if __name__ == "__main__":
    main()
