# -*- coding: utf-8 -*-
"""Xuất kết quả: bảng terminal tiếng Việt (rich), file CSV và HTML có thời điểm quét."""
import csv
import html
import os

from quet6.scoring import NGAN, TIEU_CHI

MIEN_TRU = "Đây là công cụ tham khảo, không phải khuyến nghị đầu tư. Giao dịch futures có đòn bẩy có thể mất toàn bộ vốn."


def fp(x):
    """Định dạng giá theo độ lớn."""
    if x is None:
        return "–"
    a = abs(x)
    d = 2 if a >= 100 else 4 if a >= 1 else 5 if a >= 0.1 else 6 if a >= 0.01 else 8
    return f"{x:,.{d}f}"


def fpc(x, d=2):
    return "–" if x is None else f"{x:+.{d}f}%"


def fn(x, d=1):
    return "–" if x is None else f"{x:.{d}f}"


def fq(x):
    if x is None:
        return "–"
    return f"{x:,.0f}" if x >= 100 else f"{x:,.2f}" if x >= 1 else f"{x:,.4f}"


def met(s):
    return [TIEU_CHI[i] for i, ok in s["tieu_chi"].items() if ok]


def met_short(s):
    return " ".join(NGAN[i] for i, ok in s["tieu_chi"].items() if ok)


def btc_line(b):
    if not b:
        return "BTC: không lấy được dữ liệu"
    return (f"BỐI CẢNH BTC — giá {fp(b['gia'])} ({fpc(b['pct24'])} 24h, {fpc(b['pct4h'])} 4h) | xu hướng 1d: {b['xu_huong_1d']}"
            f" | 4h: {b['xu_huong_4h']} | funding {fpc(b['funding'], 4)}/8h | ΔOI 24h {fpc(b['oi24'], 1)}")


def flat(r, scan_time, cfg):
    """Một dòng kết quả -> dict phẳng cho CSV/HTML."""
    a, s, p = r["a"], r["s"], r["s"]["ke_hoach"] or {}
    z = p.get("vung_vao") or (None, None)
    return {"thoi_diem_quet": scan_time, "coin": a["coin"], "huong": r["huong"], "diem": r["diem"], "gia": a["gia"],
            "pct_24h": a["pct24"], "pct_4h": a["pct4h"], "funding_8h_pct": a["funding"], "oi_4h_pct": a["oi4"],
            "oi_24h_pct": a["oi24"], "rsi_1h": a["rsi1h"], "rsi_4h": a["rsi4h"], "vung_vao_tu": z[0], "vung_vao_den": z[1],
            "sl": p.get("sl"), "tp1": p.get("tp1"), "tp2": p.get("tp2"), "rr_tp1": p.get("rr"), "rr_tp2": p.get("rr2"),
            "rui_ro_pct_gia": p.get("rui_ro_pct"), "khoi_luong_coin": p.get("kl_coin"), "gia_tri_lenh_usdt": p.get("kl_usdt"),
            "rui_ro_usdt": p.get("rui_ro_usdt"), "tieu_chi_dat": "; ".join(met(s)),
            "xu_huong_1d": a["xu_huong_1d"], "xu_huong_4h": a["xu_huong_4h"], "ho_tro": a["ho_tro"], "khang_cu": a["khang_cu"],
            "long_short_tk": a.get("ls_ratio"), "taker_mua_ban": a.get("taker_ratio"), "vol_1h_x_tb20": a["vol_x_1h"],
            "volume_24h_usdt": a["volume24h"], "canh_bao": "; ".join(r["canh_bao"]),
            "trang_thai": r.get("trang_thai"), "ly_do_bo_qua": "; ".join(r.get("bo_qua") or []),
            "don_bay_goi_y": (r.get("ve") or {}).get("don_bay"), "ky_quy_usdt": (r.get("ve") or {}).get("ky_quy"),
            "phieu_lenh": " | ".join((r.get("ve") or {}).get("dong") or [])}


def terminal(rows, btc, hot, scan_time, cfg, stats=None, console=None):
    from rich import box
    from rich.console import Console
    from rich.table import Table
    con = console or Console()
    con.print(f"[bold]QUÉT 6 TIÊU CHÍ – Binance USDⓈ-M Futures[/] • {scan_time}")
    con.print(f"[bold yellow]{btc_line(btc)}[/]")
    if stats:
        con.print(f"[dim]{stats}[/]")
    v = cfg["von"]
    t = Table(box=box.SIMPLE_HEAVY, show_lines=False, header_style="bold cyan", pad_edge=False,
              title=f"Coin từ {cfg['cham_diem']['diem_toi_thieu']}/6 điểm (vốn {v['von_usdt']:,} USDT, rủi ro {v['rui_ro_moi_lenh_pct']}%/lệnh)")
    for c, j in (("Coin", "left"), ("Hướng", "left"), ("Điểm", "center"), ("Trạng thái", "left"), ("Giá", "right"),
                 ("%24h", "right"), ("Funding/8h", "right"), ("ΔOI 24h", "right"), ("RSI 1h/4h", "center"),
                 ("Vùng vào", "right"), ("SL", "right"), ("TP1 (1R)", "right"), ("TP2 (2R)", "right"), ("Đòn bẩy", "right"),
                 ("KL lệnh", "right"), ("Tiêu chí đạt", "left")):
        t.add_column(c, justify=j, no_wrap=c not in ("Tiêu chí đạt",))
    for r in rows:
        a, s, p = r["a"], r["s"], r["s"]["ke_hoach"] or {}
        col = "green" if r["huong"] == "LONG" else "red"
        z = p.get("vung_vao")
        zs = f"{fp(z[0])}–{fp(z[1])}" if z else "–"
        notes = r.get("bo_qua", []) + r["canh_bao"]
        crit = met_short(s) + ((" ⚠ " + "; ".join(notes)) if notes else "")
        ok = r.get("trang_thai") == "CÓ THỂ VÀO"
        ve = r.get("ve") or {}
        t.add_row(a["coin"].replace("USDT", ""), f"[{col}]{r['huong']}[/]", f"[bold]{r['diem']}/6[/]",
                  "[bold green]CÓ THỂ VÀO[/]" if ok else "[dim]BỎ QUA[/]", fp(a["gia"]),
                  fpc(a["pct24"], 1), fpc(a["funding"], 4), fpc(a["oi24"], 1), f"{fn(a['rsi1h'], 0)}/{fn(a['rsi4h'], 0)}",
                  zs, fp(p.get("sl")), fp(p.get("tp1")), fp(p.get("tp2")), f"{ve['don_bay']}x" if ve else "–",
                  f"{fq(p.get('kl_coin'))} ({fq(p.get('kl_usdt'))}$)" if p else "–", crit)
    if rows:
        con.print(t)
    else:
        con.print(f"[yellow]Không có coin nào đạt từ {cfg['cham_diem']['diem_toi_thieu']}/6 điểm ở lượt quét này.[/]")
    con.print("[dim]Tiêu chí: XH = thuận xu hướng 1d/4h · S/R = giá trong 1 ATR quanh kháng cự/hỗ trợ · OI = OI xác nhận"
              " · FR = funding · BOS/PK = phá cấu trúc hoặc phân kỳ RSI 1h · RR = khoảng tới mức cản ≥ 2R. KL lệnh = (vốn × %rủi ro) / khoảng cách SL.[/]")
    vao = [r for r in rows if r.get("trang_thai") == "CÓ THỂ VÀO" and r.get("ve")]
    if vao:
        con.print(f"\n[bold]PHIẾU LỆNH – {min(len(vao), 5)} tín hiệu đầu (CÓ THỂ VÀO)[/]")
        for r in vao[:5]:
            con.print(f"[bold {'green' if r['huong'] == 'LONG' else 'red'}]▶ {r['a']['coin']} {r['huong']} {r['diem']}/6[/]")
            for ln in r["ve"]["dong"]:
                con.print("   " + ln)
    if hot:
        h = Table(box=box.SIMPLE, header_style="bold magenta", title="Coin tăng nóng > "
                  f"{cfg['coin_tang_nong']['tang_24h_pct']}%/24h – có nên SHORT?")
        for c in ("Coin", "%24h", "Funding/8h", "ΔOI 4h", "ΔOI 24h", "Đánh giá", "Lý do"):
            h.add_column(c, no_wrap=c not in ("Lý do",))
        for a, x in hot:
            col = {"NGUY HIỂM - KHÔNG SHORT": "bold red", "CẠN ĐÀ – CHƯA CÓ LỢI THẾ": "bold yellow"}.get(x["nhan"], "yellow")
            h.add_row(a["coin"].replace("USDT", ""), fpc(a["pct24"], 1), fpc(a["funding"], 4), fpc(a["oi4"], 1),
                      fpc(a["oi24"], 1), f"[{col}]{x['nhan']}[/]", "; ".join(x["ly_do"] + x["canh_bao"]))
        con.print(h)
    con.print(f"[bold red]⚠ {MIEN_TRU}[/]")


def save(rows, btc, hot, scan_time, cfg, out_dir, stats=None):
    os.makedirs(out_dir, exist_ok=True)
    stamp = scan_time.replace(":", "").replace("-", "").replace(" ", "_")[:13]
    flats = [flat(r, scan_time, cfg) for r in rows]
    csv_path = os.path.join(out_dir, f"quet6_{stamp}.csv")
    keys = list(flat({"a": _EMPTY_A, "s": {"tieu_chi": {}, "ke_hoach": None}, "huong": "", "diem": 0, "canh_bao": []},
                     scan_time, cfg).keys())
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel đọc đúng tiếng Việt
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for x in flats:
            w.writerow({k: ("" if v is None else (round(v, 8) if isinstance(v, float) else v)) for k, v in x.items()})
    page = html_page(rows, btc, hot, scan_time, cfg, stats)
    html_path = os.path.join(out_dir, f"quet6_{stamp}.html")
    for p in (html_path, os.path.join(out_dir, "moi_nhat.html")):
        with open(p, "w", encoding="utf-8") as f:
            f.write(page)
    return csv_path, html_path


_EMPTY_A = {k: None for k in ("coin", "gia", "pct24", "pct4h", "funding", "oi4", "oi24", "rsi1h", "rsi4h", "xu_huong_1d",
                              "xu_huong_4h", "ho_tro", "khang_cu", "vol_x_1h", "volume24h")}


def html_page(rows, btc, hot, scan_time, cfg, stats=None):
    e = html.escape
    trs = []
    for r in rows:
        a, s, p = r["a"], r["s"], r["s"]["ke_hoach"] or {}
        z = p.get("vung_vao")
        cls = "l" if r["huong"] == "LONG" else "s"
        chips = "".join(f'<span class="c{" ok" if ok else ""}" title="{e(TIEU_CHI[i])}">{e(NGAN[i])}</span>'
                        for i, ok in s["tieu_chi"].items())
        warn = "".join(f'<div class="w b">⛔ {e(x)}</div>' for x in r.get("bo_qua", [])) + \
            "".join(f'<div class="w">⚠ {e(x)}</div>' for x in r["canh_bao"])
        ok = r.get("trang_thai") == "CÓ THỂ VÀO"
        ve = r.get("ve") or {}
        ticket_html = ""
        if ve and ok:
            txt = "\n".join(ve["dong"])
            ticket_html = (f'<details class="tk"><summary>📋 Phiếu lệnh (đòn bẩy {ve["don_bay"]}x)</summary><pre>{e(txt)}</pre>'
                           f'<button class="cp" data-t="{e(txt)}">Sao chép</button></details>')
        trs.append(
            f'<tr><td><b>{e(a["coin"].replace("USDT", ""))}</b></td><td class="{cls}">{r["huong"]}</td>'
            f'<td class="d">{r["diem"]}/6</td><td><span class="st {"ok" if ok else "no"}">{"CÓ THỂ VÀO" if ok else "BỎ QUA"}</span></td><td>{fp(a["gia"])}</td><td class="{"up" if (a["pct24"] or 0) >= 0 else "dn"}">{fpc(a["pct24"], 1)}</td>'
            f'<td>{fpc(a["funding"], 4)}</td><td>{fpc(a["oi24"], 1)}</td><td>{fn(a["rsi1h"], 0)} / {fn(a["rsi4h"], 0)}</td>'
            f'<td>{(fp(z[0]) + " – " + fp(z[1])) if z else "–"}</td><td class="s">{fp(p.get("sl"))}</td>'
            f'<td class="l">{fp(p.get("tp1"))}</td><td class="l">{fp(p.get("tp2"))}</td><td>{(str(ve["don_bay"]) + "x") if ve else "–"}</td>'
            f'<td>{fq(p.get("kl_coin"))}<br><small>≈ {fq(p.get("kl_usdt"))} USDT</small></td><td>{chips}{warn}{ticket_html}</td></tr>')
    hrows = "".join(
        f'<tr><td><b>{e(a["coin"].replace("USDT", ""))}</b></td><td>{fpc(a["pct24"], 1)}</td><td>{fpc(a["funding"], 4)}</td>'
        f'<td>{fpc(a["oi4"], 1)}</td><td>{fpc(a["oi24"], 1)}</td><td class="h{["NGUY HIỂM - KHÔNG SHORT", "THEO DÕI", "CẠN ĐÀ – CHƯA CÓ LỢI THẾ"].index(x["nhan"])}">'
        f'{e(x["nhan"])}</td><td>{e("; ".join(x["ly_do"] + x["canh_bao"]))}</td></tr>' for a, x in hot)
    v = cfg["von"]
    empty = f'<p class="note">Không có coin nào đạt từ {cfg["cham_diem"]["diem_toi_thieu"]}/6 điểm ở lượt quét này.</p>'
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Quét 6 tiêu chí – {e(scan_time)}</title><style>
:root{{--bg:#0f1419;--fg:#e6e6e6;--mut:#8a96a3;--line:#26313c;--g:#2ecc71;--r:#ff5c5c;--y:#f5c542;--card:#151c23}}
body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,Segoe UI,Roboto,sans-serif;padding:16px}}
h1{{font-size:20px;margin:0 0 4px}} .mut{{color:var(--mut)}} .btc{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--y);padding:10px 12px;border-radius:8px;margin:12px 0}}
.wrap{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;min-width:1100px;background:var(--card);border-radius:8px}}
th,td{{padding:7px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap;vertical-align:top}} th{{color:var(--mut);font-weight:600;position:sticky;top:0;background:var(--card)}}
td:first-child,th:first-child,td:last-child,th:last-child{{text-align:left}} td:last-child{{white-space:normal;min-width:220px}}
.l{{color:var(--g)}} .s{{color:var(--r)}} .up{{color:var(--g)}} .dn{{color:var(--r)}} .d{{font-weight:700;text-align:center}}
.c{{display:inline-block;border:1px solid var(--line);color:var(--mut);border-radius:4px;padding:0 5px;margin:1px;font-size:12px}} .c.ok{{background:#1d3b2a;color:var(--g);border-color:#2d6b48}}
.w{{color:var(--y);font-size:12px;margin-top:3px}} h2{{font-size:16px;margin:22px 0 8px}} .h0{{color:var(--r);font-weight:700}} .h1{{color:var(--y);font-weight:700}} .h2{{color:var(--y);font-weight:700}}
.hot td,.hot th{{text-align:left}} .st{{font-weight:700;font-size:12px;padding:2px 7px;border-radius:6px}} .st.ok{{background:#1d3b2a;color:var(--g)}} .st.no{{background:#262c33;color:var(--mut)}}
.tk{{margin-top:6px}} .tk summary{{cursor:pointer;color:#7fb3ff}} .tk pre{{white-space:pre-wrap;background:#0b1015;border:1px solid var(--line);border-radius:6px;padding:8px;font:13px/1.6 system-ui,Segoe UI,Roboto,sans-serif;margin:6px 0}}
.w.b{{color:#ff9b9b}} .cp{{background:#2563eb;color:#fff;border:0;border-radius:6px;padding:4px 10px;cursor:pointer}} .note{{color:var(--mut)}} .disc{{margin-top:22px;padding:12px;border:1px solid #6b2d2d;background:#2a1515;border-radius:8px;color:#ffb3b3;font-weight:600}}
</style></head><body>
<h1>Quét 6 tiêu chí – Binance USDⓈ-M Futures</h1><div class="mut">Thời điểm quét: {e(scan_time)} · {e(stats or "")}</div>
<div class="btc"><b>{e(btc_line(btc))}</b></div>
<div class="mut">Chỉ hiện coin từ {cfg["cham_diem"]["diem_toi_thieu"]}/6 điểm · vốn {v["von_usdt"]:,} USDT · rủi ro {v["rui_ro_moi_lenh_pct"]}%/lệnh · khối lượng = (vốn × %rủi ro) / khoảng cách SL</div>
<div class="wrap">{('<table><thead><tr><th>Coin</th><th>Hướng</th><th>Điểm</th><th>Trạng thái</th><th>Giá</th><th>%24h</th><th>Funding/8h</th><th>ΔOI 24h</th><th>RSI 1h/4h</th><th>Vùng vào</th><th>SL</th><th>TP1 (1R)</th><th>TP2 (2R)</th><th>Đòn bẩy</th><th>Khối lượng</th><th>Tiêu chí</th></tr></thead><tbody>' + "".join(trs) + '</tbody></table>') if trs else empty}</div>
<p class="mut">XH = thuận xu hướng 1d/4h · S/R = giá trong 1 ATR quanh kháng cự/hỗ trợ · OI = OI xác nhận · FR = funding · BOS/PK = phá cấu trúc hoặc phân kỳ RSI 1h · RR = khoảng tới mức cản kế tiếp ≥ 2 lần SL gốc (ô xanh = đạt)</p>
{('<h2>Coin tăng nóng &gt; ' + str(cfg["coin_tang_nong"]["tang_24h_pct"]) + '%/24h – có nên SHORT?</h2><div class="wrap"><table class="hot"><thead><tr><th>Coin</th><th>%24h</th><th>Funding/8h</th><th>ΔOI 4h</th><th>ΔOI 24h</th><th>Đánh giá</th><th>Lý do</th></tr></thead><tbody>' + hrows + '</tbody></table></div>') if hot else ''}
<p class="mut">Trạng thái: <b>CÓ THỂ VÀO</b> = đạt điểm và qua các kiểm tra rủi ro (SL không quá xa, volume đủ lớn, không short coin tăng nóng nguy hiểm) – KHÔNG có nghĩa chắc thắng. Cách đặt lệnh (SL rộng 1.5 lần, chốt 50% ở 1R rồi dời SL về giá vào ± 0,12% (hòa vốn sau phí), phần còn lại ở 2R) được chọn bằng kiểm chứng 6 tháng dữ liệu; kiểm chứng cũng cho thấy bộ 6 tiêu chí <b>chưa có lợi thế rõ ràng</b> (kết quả trung bình gần hòa vốn sau phí).</p>
<div class="disc">⚠ {e(MIEN_TRU)}</div>
<script>document.addEventListener('click',function(ev){{var b=ev.target.closest('.cp');if(!b)return;var t=b.getAttribute('data-t');
(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){{b.textContent='Đã chép ✓'}},function(){{var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();b.textContent='Đã chép ✓'}});}});</script></body></html>"""
