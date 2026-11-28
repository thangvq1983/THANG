# -*- coding: utf-8 -*-
"""Xuất kết quả: bảng màn hình (rich), file HTML và CSV, cho 2 chế độ short / pump."""
import csv
import html
import os
from datetime import datetime

from rich import box
from rich.console import Console
from rich.markup import escape as esc
from rich.table import Table

console = Console(highlight=False)

MODE_INFO = {
    "short": {"title": "Coin tăng mạnh có dấu hiệu SUY YẾU (cân nhắc short)",
              "green": "nhiều dấu hiệu suy yếu", "red": "nguy hiểm cho lệnh short", "file": "suy_yeu",
              "good_move": "giảm", "side": "short"},
    "pump": {"title": "Coin có dấu hiệu SẮP TĂNG MẠNH (cân nhắc long)",
             "green": "nhiều dấu hiệu sắp tăng", "red": "nguy hiểm cho lệnh long", "file": "sap_tang",
             "good_move": "tăng", "side": "long"},
}

COLUMNS = [
    # (khóa, tiêu đề, hàm định dạng)
    ("rank", "#", lambda v: str(v)),
    ("symbol", "Coin", lambda v: v),
    ("score", "Điểm", lambda v: f"{v:.0f}"),
    ("ket_luan", "Kết luận", lambda v: v),
    ("huong", "Hướng kỹ thuật", lambda v: v),
    ("score_goc", "Điểm quét", lambda v: f"{v:.0f}"),
    ("change_24h", "Giá 24h", lambda v: f"{v:+.1f}%"),
    ("price_chg_4h", "Giá 4h", lambda v: f"{v:+.1f}%"),
    ("price", "Giá", lambda v: f"{v:.6g}"),
    ("funding_pct", "Funding", lambda v: f"{v:.4f}%"),
    ("oi_chg_4h", "OI 4h", lambda v: f"{v:+.1f}%"),
    ("oi_chg_24h", "OI 24h", lambda v: f"{v:+.1f}%"),
    ("ls_global", "L/S nhỏ lẻ", lambda v: f"{v:.2f}"),
    ("ls_top", "L/S top", lambda v: f"{v:.2f}"),
    ("rsi_1h", "RSI 1h", lambda v: f"{v:.0f}"),
    ("rsi_4h", "RSI 4h", lambda v: f"{v:.0f}"),
    ("dist_from_high_pct", "Cách đỉnh 24h", lambda v: f"{v:.1f}%"),
    ("quote_volume_24h", "KL 24h", lambda v: f"{v / 1e6:,.0f}M"),
    ("vol_vs_avg20_1h", "KL/TB20 1h", lambda v: f"x{v:.1f}"),
    ("days_listed", "Ngày list", lambda v: f"{v:.0f}"),
    ("other_f8_avg", "Funding OKX/Bybit", lambda v: f"{v:.3f}%"),
    ("oi_mcap_pct", "OI/Vốn hóa", lambda v: f"{v:.0f}%"),
    ("spot_vs_fut_vol", "KL Spot/Fut", lambda v: f"{v * 100:.0f}%"),
    ("ob_imbalance", "Sổ lệnh (+ = bên bán dày)", lambda v: ("bán " if v > 0 else "mua ") + f"{abs(v) * 100:.0f}%"),
    ("liq_text", "Thanh lý L/S", lambda v: v),
    ("plan_zone", "Vùng vào lệnh", lambda v: v),
    ("plan_sl", "SL", lambda v: f"{v:.6g}"),
    ("plan_tp1", "TP1", lambda v: f"{v:.6g}"),
    ("plan_rr", "R:R", lambda v: f"{v:.1f}"),
]
# cột hiển thị trên màn hình (gọn hơn HTML)
CONSOLE_KEYS = ["rank", "symbol", "score", "ket_luan", "change_24h", "price_chg_4h", "price", "funding_pct", "oi_chg_4h",
                "oi_chg_24h", "ls_global", "ls_top", "rsi_1h", "rsi_4h", "dist_from_high_pct", "quote_volume_24h",
                "other_f8_avg", "oi_mcap_pct"]


def _liq_text(r):
    lu, su, wm = r.get("liq_long_usd"), r.get("liq_short_usd"), r.get("liq_window_min")
    if lu is None or not wm or wm < 1:
        return None
    def u(x):
        return f"{x / 1e6:.1f}M" if x >= 1e6 else f"{x / 1e3:.0f}K"
    return f"{u(lu)}/{u(su)}"


def prepare(rows):
    for r in rows:
        r["liq_text"] = _liq_text(r)
        pl = r.get("plan")
        r["plan_zone"] = f"{pl['entry_lo']:.6g}–{pl['entry_hi']:.6g}" if pl else None
        r["plan_sl"] = pl["sl"] if pl else None
        r["plan_tp1"] = pl["tp1"] if pl else None
        r["plan_rr"] = pl["rr1"] if pl else None


def fmt(key, v):
    if v is None:
        return "-"
    for k, _, f in COLUMNS:
        if k == key:
            try:
                return f(v)
            except (TypeError, ValueError):
                return str(v)
    return str(v)


def row_level(r, cfg):
    if r["danger"]:
        return "danger"
    if r["score"] >= cfg["report"]["green_score"]:
        return "strong"
    if r["score"] >= cfg["report"]["green_score"] * 0.66:
        return "mild"
    return "none"


STYLES = {"danger": "bold red", "strong": "bold green", "mild": "green", "none": ""}


def print_table(rows, cfg, title, mode):
    prepare(rows)
    info = MODE_INFO[mode]
    console.rule(f"[bold]{info['title']}[/bold]")
    if not rows:
        console.print("[yellow]Không có coin nào đạt điều kiện ứng viên trong lượt quét này.[/yellow]\n")
        return
    t = Table(title=title, box=box.SIMPLE_HEAVY, show_lines=False, pad_edge=False)
    cols = [(k, h) for k, h, _ in COLUMNS if k in CONSOLE_KEYS]
    for k, h in cols:
        t.add_column(h, justify="left" if k == "symbol" else "right", no_wrap=True)
    for r in rows:
        t.add_row(*[fmt(k, r.get(k)) for k, _ in cols], style=STYLES[row_level(r, cfg)])
    console.print(t)
    console.print("[bold]Giải thích:[/bold]")
    for r in rows:
        st = STYLES[row_level(r, cfg)] or "white"
        flags = f"  [bold red]⚠ {esc(' | '.join(r['flags']))}[/bold red]" if r["flags"] else ""
        console.print(f"[{st}]{r['rank']:>2}. {esc(r['symbol'])} ({r['score']:.0f} điểm):[/{st}] {esc(r['explanation'])}{flags}")
        if r.get("plan_text"):
            console.print(f"    [cyan]Kế hoạch {esc(r['plan_text'])}[/cyan]")
    console.print(f"[green]Xanh[/green] = {info['green']}   [red]Đỏ[/red] = {info['red']}\n")


def context_lines(ctx):
    out = []
    if ctx.get("btc_text"):
        out.append(ctx["btc_text"])
    extra = []
    if ctx.get("btc_dominance") is not None:
        extra.append(f"BTC dominance {ctx['btc_dominance']:.1f}%")
    if ctx.get("total_mcap_chg24") is not None:
        extra.append(f"vốn hóa toàn thị trường 24h {ctx['total_mcap_chg24']:+.1f}%")
    if ctx.get("fear_greed") is not None:
        extra.append(f"Fear & Greed {ctx['fear_greed']} ({ctx['fear_greed_text']})")
    if extra:
        out.append(", ".join(extra))
    reg = ctx.get("btc_regime")
    if reg == "up":
        out.append("→ BTC đang tăng: ưu tiên LONG, cẩn trọng khi SHORT altcoin.")
    elif reg == "down":
        out.append("→ BTC đang giảm: ưu tiên SHORT, cẩn trọng khi LONG altcoin.")
    elif reg == "flat":
        out.append("→ BTC đi ngang: altcoin chạy theo câu chuyện riêng, chú ý quản lý rủi ro.")
    fg = ctx.get("fear_greed")
    if fg is not None and fg >= 75:
        out.append("→ Thị trường đang rất tham lam: dễ có cú điều chỉnh.")
    elif fg is not None and fg <= 25:
        out.append("→ Thị trường đang rất sợ hãi: dễ có cú bật hồi ngắn.")
    return out


def _reasons(r, n=3):
    return "; ".join(t for _, t in r["_plus"][:n])


def print_context_and_verdict(ctx, verdict, cfg):
    lines = context_lines(ctx)
    if lines:
        console.rule("[bold]Bối cảnh thị trường[/bold]")
        for ln in lines:
            console.print(ln, markup=False)
    rr = cfg.get("plan", {}).get("min_rr")
    console.rule(f"[bold]GỢI Ý (điểm ≥ {cfg['report']['verdict_score']}, không có cờ đỏ"
                 + (f", R:R ≥ {rr}" if rr and cfg.get("plan", {}).get("verdict_require_good_rr", True) else "") + ")[/bold]")
    for mode, label, color in (("short", "ĐÁNG CÂN NHẮC SHORT", "red"), ("pump", "ĐÁNG CÂN NHẮC LONG", "green")):
        if mode not in verdict:
            continue
        rows = verdict[mode]
        console.print(f"[bold {color}]{label}:[/bold {color}] " + ("không có coin nào đủ điều kiện." if not rows else ""))
        for r in rows:
            console.print(f"  [bold]{esc(r['symbol'])}[/bold] {r['score']:.0f} điểm, giá {r['price']:.6g} – {esc(_reasons(r))}")
            console.print(f"    [bold cyan]→ {esc(r.get('plan_text') or '')}[/bold cyan]")
    console.print("[dim]Gợi ý chỉ là kết quả lọc theo điểm, không phải lời khuyên đầu tư. Luôn đặt stop-loss.[/dim]\n")


def write_csv(rows, path):
    prepare(rows)
    for r in rows:
        r["plan_tp2"] = r["plan"]["tp2"] if r.get("plan") else None
        r["so_lenh_tom_tat"] = " | ".join((r.get("_of") or {}).get("reasons") or []) or None
    keys = [k for k, _, _ in COLUMNS] + ["funding_8h_pct", "funding_interval_h", "price_chg_8h",
                                          "oi_chg_8h", "long_pct_global", "taker_last", "bb_rank_1h", "bb_rank_4h",
                                          "okx_f8", "bybit_f8", "basis_pct", "mcap_usd", "spot_taker_prev",
                                          "spot_taker_recent", "liq_long_usd", "liq_short_usd",
                                          "plan_tp2", "plan_text", "mtf_dong_thuan", "nen_diem", "mo_hinh_nen",
                                          "huong_diem", "wyckoff", "dong_tien_diem", "dong_tien", "so_lenh_tom_tat", "xac_nhan", "xac_nhan_chua",
                                          "ket_luan_ly_do", "flags", "explanation"]
    heads = [h for _, h, _ in COLUMNS] + ["Funding quy 8h %", "Chu kỳ funding (h)", "Giá 8h %",
                                          "OI 8h %", "% tài khoản long", "Taker buy/sell", "Hạng độ rộng BB 1h %",
                                          "Hạng độ rộng BB 4h %", "Funding OKX %/8h", "Funding Bybit %/8h",
                                          "Basis %", "Vốn hóa lưu hành USD", "Spot taker trước", "Spot taker gần đây",
                                          "Long bị thanh lý USD", "Short bị thanh lý USD", "TP2", "Kế hoạch",
                                          "Đồng thuận đa khung", "Điểm mô hình nến", "Mô hình nến",
                                          "Điểm hướng kỹ thuật", "Wyckoff", "Điểm sổ lệnh & dòng tiền",
                                          "Sổ lệnh & dòng tiền", "Chi tiết sổ lệnh & dòng tiền", "Đã xác nhận",
                                          "Chưa xác nhận vì", "Lý do kết luận",
                                          "Cờ cảnh báo", "Giải thích"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(heads)
        for r in rows:
            out = []
            for k in keys:
                v = r.get(k)
                if k in ("flags", "ket_luan_ly_do"):
                    v = " | ".join(v or [])
                elif isinstance(v, float):
                    v = round(v, 6)
                out.append("" if v is None else v)
            w.writerow(out)


CSS = """
:root{--bg:#f7f7f5;--fg:#1d1d1b;--muted:#6b6b66;--card:#fff;--line:#e3e3de;
--g1:#e3f4e6;--g2:#bfe6c7;--gfg:#14532d;--r1:#fde2e1;--rfg:#8a1c1c;--chip:#f1f1ee;--acc:#2f5d8a}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#151514;--fg:#ecece8;--muted:#9a9a93;
--card:#1f1f1d;--line:#33332f;--g1:#16301d;--g2:#1f4a2a;--gfg:#9be3ad;--r1:#3d1a1a;--rfg:#ffb3ad;--chip:#2a2a27;--acc:#8fb8e0}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,Segoe UI,Arial,sans-serif}
main{max-width:1560px;margin:0 auto;padding:20px 16px 48px}h1{font-size:22px;margin:0 0 4px}
h2{font-size:18px;margin:28px 0 4px}.sub{color:var(--muted);margin-bottom:12px}
nav a{color:var(--acc);margin-right:16px;font-weight:600;text-decoration:none}
.legend span{display:inline-block;padding:2px 8px;border-radius:4px;margin-right:6px}
.wrap{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:7px 9px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{position:sticky;top:0;background:var(--card);cursor:pointer;font-weight:600;font-size:12.5px;color:var(--muted)}
td.sym,th.sym{text-align:left}td.sym{font-weight:700}
tr.strong td{background:var(--g2);color:var(--gfg)}tr.mild td{background:var(--g1)}
tr.danger td{background:var(--r1);color:var(--rfg)}
tr.ex td{text-align:left;white-space:normal;font-size:13px;color:var(--fg);padding-top:0;padding-bottom:10px}
.score{font-weight:800;font-size:15px}.flag{display:inline-block;background:var(--r1);color:var(--rfg);
border-radius:4px;padding:1px 7px;margin:2px 4px 2px 0;font-weight:600;font-size:12px}
.chip{display:inline-block;background:var(--chip);border-radius:4px;padding:1px 6px;margin:2px 4px 2px 0}
.chip.p{color:var(--gfg)}.chip.m{color:var(--rfg)}.empty{padding:14px;color:var(--muted)}
.note{color:var(--muted);font-size:12.5px;margin-top:18px}
.ctx{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px;margin:14px 0}
.ctx h3,.vcard h3{margin:0 0 6px;font-size:15px}
.vgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px}
.vcard{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px;border-top:4px solid var(--line)}
.vcard.vs{border-top-color:#c0392b}.vcard.vl{border-top-color:#2e8b57}
.vcard ul{margin:0;padding-left:18px}.vcard li{margin:6px 0}.vsc{font-weight:700}
.vr{color:var(--muted);font-size:12.5px}
.vp,.chip.plan{color:var(--acc);font-weight:600}.vp{font-size:13px;margin:2px 0}
"""

SORT_JS = """
document.querySelectorAll('th[data-k]').forEach(th=>{th.addEventListener('click',()=>{
const tb=th.closest('table').querySelector('tbody');const pairs=[];
[...tb.querySelectorAll('tr.main')].forEach(r=>pairs.push([r,r.nextElementSibling]));
const asc=th.dataset.asc!=='1';th.dataset.asc=asc?'1':'0';const idx=[...th.parentNode.children].indexOf(th);
pairs.sort((a,b)=>{const x=a[0].children[idx].dataset.v,y=b[0].children[idx].dataset.v;
const nx=parseFloat(x),ny=parseFloat(y);if(!isNaN(nx)&&!isNaN(ny))return asc?nx-ny:ny-nx;return asc?(x>y?1:-1):(x<y?1:-1)});
pairs.forEach(p=>{tb.appendChild(p[0]);tb.appendChild(p[1])})})});
"""


def section_stats(rows, cfg, mode):
    info = MODE_INFO[mode]
    n_green = sum(1 for r in rows if r["score"] >= cfg["report"]["green_score"] and not r["danger"])
    n_red = sum(1 for r in rows if r["danger"])
    return f"{len(rows)} ứng viên · {n_green} coin {info['green']} · {n_red} coin {info['red']}"


def _section_html(mode, rows, cfg, note):
    prepare(rows)
    e = html.escape
    info = MODE_INFO[mode]
    head = "".join(f'<th data-k="{k}" class="{"sym" if k == "symbol" else ""}">{e(h)}</th>' for k, h, _ in COLUMNS)
    body = []
    for r in rows:
        lvl = row_level(r, cfg)
        tds = []
        for k, _, _ in COLUMNS:
            v = r.get(k)
            cls = "sym" if k == "symbol" else ("score" if k == "score" else "")
            dv = "" if v is None else str(v)
            tds.append(f'<td class="{cls}" data-v="{e(dv)}">{e(fmt(k, v))}</td>')
        body.append(f'<tr class="main {lvl}">{"".join(tds)}</tr>')
        chips = "".join(f'<span class="chip p">+{p:.0f} {e(t)}</span>' for p, t in r["_plus"])
        chips += "".join(f'<span class="chip m">−{p:.0f} {e(t)}</span>' for p, t in r["_minus"])
        if not chips:
            chips = '<span class="chip">Chưa thấy dấu hiệu rõ ràng</span>'
        flags = "".join(f'<span class="flag">⚠ {e(f)}</span>' for f in r["flags"])
        if r.get("plan_text"):
            chips = f'<span class="chip plan">Kế hoạch {e(r["plan_text"])}</span>' + chips
        body.append(f'<tr class="ex {lvl}"><td colspan="{len(COLUMNS)}">{flags}{chips}</td></tr>')
    table = (f'<div class="wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
             if rows else '<div class="wrap empty">Không có coin nào đạt điều kiện ứng viên trong lượt quét này.</div>')
    return f"""<h2 id="{mode}">{e(info['title'])}</h2>
<div class="sub">{e(section_stats(rows, cfg, mode))} · {e(note)}</div>
<div class="legend sub"><span style="background:var(--g2);color:var(--gfg)">Xanh đậm: {e(info['green'])}</span>
<span style="background:var(--g1)">Xanh nhạt: có một số dấu hiệu</span>
<span style="background:var(--r1);color:var(--rfg)">Đỏ: {e(info['red'])}</span> · bấm tiêu đề cột để sắp xếp</div>
{table}"""


def _verdict_html(ctx, verdict, cfg):
    e = html.escape
    ctx_html = "".join(f"<div>{e(x)}</div>" for x in context_lines(ctx or {}))
    cards = []
    for mode, label, cls in (("short", "ĐÁNG CÂN NHẮC SHORT", "vs"), ("pump", "ĐÁNG CÂN NHẮC LONG", "vl")):
        if mode not in (verdict or {}):
            continue
        items = "".join(f'<li><b>{e(r["symbol"])}</b> <span class="vsc">{r["score"]:.0f} điểm</span> · giá {r["price"]:.6g}'
                        f'<div class="vp">{e(r.get("plan_text", ""))}</div>'
                        f'<div class="vr">{e(_reasons(r))}</div></li>' for r in verdict[mode])
        cards.append(f'<div class="vcard {cls}"><h3>{label}</h3>'
                     f'{"<ul>" + items + "</ul>" if items else "<p>Không có coin nào đủ điều kiện.</p>"}</div>')
    return (f'<div class="ctx"><h3>Bối cảnh thị trường</h3>{ctx_html or "<div>Không lấy được dữ liệu bối cảnh.</div>"}</div>'
            f'<h2>Gợi ý (điểm ≥ {cfg["report"]["verdict_score"]}, không có cờ đỏ'
            f'{", R:R ≥ " + str(cfg["plan"]["min_rr"]) if cfg.get("plan", {}).get("verdict_require_good_rr", True) else ""})</h2>'
            f'<div class="vgrid">{"".join(cards)}</div>'
            '<p class="note">Gợi ý chỉ là kết quả lọc theo điểm, không phải lời khuyên đầu tư. Luôn đặt stop-loss.</p>')


def write_html(sections, cfg, path, ts, notes, refresh_s=None, ctx=None, verdict=None):
    """sections: list (mode, rows)."""
    refresh = f'<meta http-equiv="refresh" content="{int(refresh_s)}">' if refresh_s else ""
    nav = "".join(f'<a href="#{m}">{html.escape(MODE_INFO[m]["title"])} ({len(r)})</a>' for m, r in sections)
    parts = "".join(_section_html(m, r, cfg, notes.get(m, "")) for m, r in sections)
    doc = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{refresh}
<title>Quét Binance Futures</title><style>{CSS}</style></head><body><main>
<h1>Quét Binance Futures USDⓈ-M</h1><div class="sub">Quét lúc {html.escape(ts)}</div><nav>{nav}</nav>
{_verdict_html(ctx, verdict, cfg)}
{parts}
<p class="note">Funding = tỷ lệ của kỳ hiện tại (chu kỳ ghi trong giải thích, quy đổi 8h để chấm điểm). OI tính theo số hợp đồng.
L/S nhỏ lẻ = tỷ lệ tài khoản long/short toàn sàn; L/S top = tỷ lệ vị thế của top 20% trader. Chỉ là công cụ lọc tham khảo,
không phải lời khuyên đầu tư – hãy dùng lệnh "review" để kiểm chứng độ chính xác trước khi tin dùng.</p>
</main><script>{SORT_JS}</script></body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)


# ---------------- Báo cáo review ----------------
def plan_res(s):
    if not s.get("plan_result"):
        return "-"
    return s["plan_result"] + (f" {s['plan_r']:+.1f}R" if s.get("plan_r") is not None else "")


def fmt_ret(v):
    return "-" if v is None else f"{v:+.1f}%"


def print_review(signals, buckets, cfg, min_score, mode):
    info = MODE_INFO[mode]
    console.rule(f"[bold]Kiểm chứng: {info['title']}[/bold]")
    short = mode == "short"
    adv_lbl = "Ngược tối đa 24h"
    before_lbl = "Ngược trước khi giảm" if short else "Ngược trước khi tăng"
    fav_lbl = "Giảm sâu nhất 24h" if short else "Tăng cao nhất 24h"
    t = Table(title=f"Các coin từng đạt ≥ {min_score:g} điểm – giá thực tế sau đó", box=box.SIMPLE_HEAVY)
    for h in ["Thời điểm quét", "Coin", "Điểm", "Giá lúc quét", "Sau 4h", "Sau 12h", "Sau 24h",
              adv_lbl, before_lbl, fav_lbl, "Kế hoạch", "Cờ"]:
        t.add_column(h, justify="left" if h in ("Coin", "Thời điểm quét", "Cờ") else "right")
    for s in signals:
        r24 = s["ret_24h"]
        good = r24 is not None and ((r24 < 0) if short else (r24 > 0))
        bad = r24 is not None and ((r24 > 0) if short else (r24 < 0))
        style = "green" if good else ("red" if bad else "")
        adv = s["max_up_24h"] if short else s["max_down_24h"]
        before = s["max_up_before_low"] if short else s["max_down_before_high"]
        fav = s["max_down_24h"] if short else s["max_up_24h"]
        t.add_row(datetime.fromtimestamp(s["ts_ms"] / 1000).strftime("%d/%m %H:%M"), s["symbol"], f"{s['score']:.0f}",
                  f"{s['price']:.6g}", fmt_ret(s["ret_4h"]), fmt_ret(s["ret_12h"]), fmt_ret(r24),
                  fmt_ret(adv), fmt_ret(before), fmt_ret(fav), esc(plan_res(s)), esc((s["flags"] or "")[:30]), style=style)
    if signals:
        console.print(t)
    else:
        console.print(f"[yellow]Chưa có tín hiệu nào ≥ {min_score:g} điểm đủ 4 giờ để kiểm chứng.[/yellow]")
    if short:
        console.print("Số âm = giá giảm (đúng hướng short). \"Ngược tối đa\" = giá đã TĂNG cao nhất bao nhiêu % so với "
                      "giá lúc quét (rủi ro cho lệnh short / mức stop-loss cần có).")
    else:
        console.print("Số dương = giá tăng (đúng hướng long). \"Ngược tối đa\" = giá đã GIẢM sâu nhất bao nhiêu % so với "
                      "giá lúc quét (rủi ro cho lệnh long / mức stop-loss cần có).")
    bt = Table(title="Thống kê theo nhóm điểm (tất cả ứng viên, mỗi coin tính 1 lần / cửa sổ)", box=box.SIMPLE_HEAVY)
    g = info["good_move"]
    for h in ["Nhóm điểm", "Số mẫu", "TB sau 4h", "TB sau 12h", "TB sau 24h", f"% {g} sau 4h", f"% {g} sau 12h",
              f"% {g} sau 24h", "TB ngược tối đa", f"TB {g} mạnh nhất"]:
        bt.add_column(h, justify="right")
    for b in buckets:
        bt.add_row(b["label"], str(b["n"]), fmt_ret(b["avg_4h"]), fmt_ret(b["avg_12h"]), fmt_ret(b["avg_24h"]),
                   b["win_4h"], b["win_12h"], b["win_24h"], fmt_ret(b["avg_adv"]), fmt_ret(b["avg_fav"]))
    console.print(bt)
    pt = Table(title="Kiểm chứng KẾ HOẠCH VÀO LỆNH theo nhóm điểm (24h sau lúc quét)", box=box.SIMPLE_HEAVY)
    for h in ["Nhóm điểm", "Tỷ lệ khớp lệnh", "Chạm TP trước SL", "Dính SL", "TB lời/lỗ mỗi lệnh (R)"]:
        pt.add_column(h, justify="right")
    for b in buckets:
        pt.add_row(b["label"], b["fill_rate"], b["tp_rate"], b["sl_rate"],
                   "-" if b["avg_r"] is None else f"{b['avg_r']:+.2f}R")
    console.print(pt)
    console.print("R = lời/lỗ tính theo số lần rủi ro (1R = khoảng cách từ giá vào tới SL). TB R > 0 sau nhiều lệnh "
                  "nghĩa là kế hoạch có lãi kỳ vọng; giả định chốt 50% ở TP1 rồi dời SL về giá vào.")
    console.print(f"Nếu bộ chấm điểm có giá trị, nhóm điểm cao phải có [bold]% {g} cao hơn[/bold] rõ rệt so với "
                  "nhóm điểm thấp, với đủ nhiều mẫu (≥ 30).\n")


def write_review_csv(signals, path, mode):
    short = mode == "short"
    heads = ["Thời điểm quét", "Coin", "Điểm", "Giá lúc quét", "Sau 4h %", "Sau 12h %", "Sau 24h %",
             "Ngược tối đa 24h %", "Ngược trước khi " + ("giảm" if short else "tăng") + " %",
             ("Giảm sâu nhất" if short else "Tăng cao nhất") + " 24h %", "Đủ 24h", "Kế hoạch: kết quả", "Kế hoạch: R",
             "Giá vào KH", "SL", "TP1", "TP2", "Cờ", "Giải thích"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(heads)
        for s in signals:
            w.writerow([datetime.fromtimestamp(s["ts_ms"] / 1000).strftime("%Y-%m-%d %H:%M"), s["symbol"],
                        s["score"], s["price"], s["ret_4h"], s["ret_12h"], s["ret_24h"],
                        s["max_up_24h"] if short else s["max_down_24h"],
                        s["max_up_before_low"] if short else s["max_down_before_high"],
                        s["max_down_24h"] if short else s["max_up_24h"],
                        "có" if s["complete"] else "chưa", s.get("plan_result"), s.get("plan_r"),
                        s.get("plan_entry"), s.get("plan_sl"), s.get("plan_tp1"), s.get("plan_tp2"),
                        s["flags"], s["explanation"]])


def ensure_dir(p):
    os.makedirs(p, exist_ok=True)
    return p
