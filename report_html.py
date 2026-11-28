# -*- coding: utf-8 -*-
"""
Báo cáo HTML (giao diện chính). Dữ liệu được nhúng dạng JSON, phần hiển thị dựng bằng JavaScript:
sắp xếp, tìm kiếm, lọc, bấm vào dòng để xem chi tiết. Khi mở qua ứng dụng (app.py) sẽ hiện thêm
thanh điều khiển: Quét ngay / Tự động quét / Kiểm chứng / Mở cấu hình.
"""
import json
import math
import os
import time

import report

ROW_KEYS = ["rank", "symbol", "score", "danger", "price", "change_24h", "price_chg_4h", "price_chg_8h", "funding_pct",
            "funding_8h_pct", "funding_interval_h", "other_f8_avg", "okx_f8", "bybit_f8", "oi_chg_4h", "oi_chg_8h",
            "oi_chg_24h", "ls_global", "long_pct_global", "ls_top", "rsi_1h", "rsi_4h", "dist_from_high_pct",
            "quote_volume_24h", "vol_vs_avg20_1h", "days_listed", "basis_pct", "oi_mcap_pct", "spot_vs_fut_vol",
            "ob_imbalance", "liq_long_usd", "liq_short_usd", "liq_window_min", "taker_last", "explanation",
            "score_goc", "ket_luan", "mtf_dong_thuan", "wyckoff", "huong", "huong_diem", "nen_diem", "mo_hinh_nen",
            "dong_tien", "dong_tien_diem"]
PLAN_KEYS = ["side", "entry_lo", "entry_hi", "entry", "sl", "tp1", "tp2", "rr1", "rr2", "sl_pct", "in_zone",
             "good_rr", "basis"]


def _clean(v):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    return v


def atomic_write(path, text):
    """Ghi ra file tạm rồi thay thế, để trình duyệt/ứng dụng không bao giờ đọc phải trang đang ghi dở.
    Trên Windows, file đang được đọc có thể tạm khóa -> thử lại vài lần."""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    for i in range(10):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.2 * (i + 1))
    os.replace(tmp, path)


def row_payload(r, cfg):
    d = {k: _clean(r.get(k)) for k in ROW_KEYS}
    d["level"] = report.row_level(r, cfg)
    d["plus"] = [[round(p, 1), t] for p, t in r.get("_plus", [])]
    d["minus"] = [[round(p, 1), t] for p, t in r.get("_minus", [])]
    d["flags"] = list(r.get("flags", []))
    pl = r.get("plan")
    d["plan"] = {k: _clean(pl.get(k)) for k in PLAN_KEYS} if pl else None
    d["plan_text"] = r.get("plan_text")
    d["ly_do"] = list(r.get("ket_luan_ly_do") or [])
    d["mtf"] = r.get("_mtf") or []
    d["wy"] = r.get("_wyckoff")
    d["of"] = r.get("_of")
    d["parts"] = r.get("_parts") or []
    d["mode"] = r.get("mode")
    return d


def _json(obj):
    # thay mọi "<" để chuỗi dữ liệu (vd tiêu đề thông báo) không thể phá vỡ thẻ <script>
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def build_payload(sections, cfg, ts, ctx, verdict, notes):
    return {
        "ts": ts,
        "ctx": {k: _clean(v) for k, v in (ctx or {}).items()},
        "ctx_lines": report.context_lines(ctx or {}),
        "verdict_score": cfg["report"]["verdict_score"],
        "min_rr": cfg.get("plan", {}).get("min_rr"),
        "green_score": cfg["report"]["green_score"],
        "nguong": {k: (cfg.get("phan_tich") or {}).get(k) for k in ("nguong_manh", "nguong_can_nhac", "nguong_cho")},
        "verdict": {m: [r["symbol"] for r in rows] for m, rows in (verdict or {}).items()},
        "sections": [{"mode": m, "title": report.MODE_INFO[m]["title"], "green": report.MODE_INFO[m]["green"],
                      "red": report.MODE_INFO[m]["red"], "note": notes.get(m, ""),
                      "rows": [row_payload(r, cfg) for r in rows]} for m, rows in sections],
    }


CSS = r"""
:root{--bg:#f4f5f7;--card:#fff;--fg:#17191c;--muted:#6a7079;--line:#e3e6ea;--soft:#f0f2f5;
--up:#0f8a4a;--down:#c8322b;--upbg:#e5f5ec;--downbg:#fbe9e7;--acc:#2563c9;--accbg:#e8f0fc;--warn:#b26a00;--warnbg:#fff4e0;
--shadow:0 1px 2px rgba(0,0,0,.05),0 2px 8px rgba(0,0,0,.04)}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#111316;--card:#1a1d21;--fg:#e9ebee;--muted:#959ba5;
--line:#2c3036;--soft:#22262b;--up:#3ccf86;--down:#ff6b61;--upbg:#173326;--downbg:#3a1d1b;--acc:#7fb0ff;--accbg:#1c2a40;
--warn:#ffb648;--warnbg:#3a2c12;--shadow:none}}
:root[data-theme=dark]{--bg:#111316;--card:#1a1d21;--fg:#e9ebee;--muted:#959ba5;--line:#2c3036;--soft:#22262b;--up:#3ccf86;
--down:#ff6b61;--upbg:#173326;--downbg:#3a1d1b;--acc:#7fb0ff;--accbg:#1c2a40;--warn:#ffb648;--warnbg:#3a2c12;--shadow:none}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 "Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
.num{font-variant-numeric:tabular-nums}.up{color:var(--up)}.down{color:var(--down)}.muted{color:var(--muted)}
header.top{position:sticky;top:0;z-index:20;background:var(--card);border-bottom:1px solid var(--line);box-shadow:var(--shadow)}
.topin{max-width:1480px;margin:0 auto;padding:10px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.brand{font-weight:700;font-size:17px;display:flex;align-items:center;gap:8px}
.logo{width:26px;height:26px;border-radius:7px;background:linear-gradient(135deg,#16a34a 0 50%,#dc2626 50% 100%);
display:inline-flex;align-items:center;justify-content:center;color:#fff;font-size:15px}
.stamp{color:var(--muted);font-size:13px}.grow{flex:1}
.ctl{display:none;gap:8px;align-items:center;flex-wrap:wrap;min-width:0;max-width:100%}.app .ctl{display:flex}
.btn{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:7px 12px;font:inherit;
font-weight:600;cursor:pointer}.btn:hover{background:var(--soft)}.btn.pri{background:var(--acc);border-color:var(--acc);color:#fff}
.btn:disabled{opacity:.55;cursor:default}.btn.on{background:var(--upbg);border-color:var(--up);color:var(--up)}
.status{font-size:12.5px;color:var(--muted);max-width:min(420px,100%);min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--muted);margin-right:6px}
.dot.run{background:var(--warn);animation:pulse 1s infinite}@keyframes pulse{50%{opacity:.3}}
main{max-width:1480px;margin:0 auto;padding:16px 16px 60px}
h2{font-size:17px;margin:22px 0 10px;display:flex;align-items:center;gap:8px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;box-shadow:var(--shadow)}
.tile .k{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.tile .v{font-size:22px;font-weight:700;margin-top:2px}.tile .s{font-size:13px;margin-top:2px}
.badge{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12px;font-weight:700;vertical-align:middle}
.b-up{background:var(--upbg);color:var(--up)}.b-down{background:var(--downbg);color:var(--down)}
.b-flat{background:var(--soft);color:var(--muted)}.b-acc{background:var(--accbg);color:var(--acc)}.b-warn{background:var(--warnbg);color:var(--warn)}
.fg{height:6px;border-radius:3px;background:linear-gradient(90deg,#c8322b,#e0a100,#0f8a4a);position:relative;margin-top:8px}
.fg i{position:absolute;top:-4px;width:3px;height:14px;background:var(--fg);border-radius:2px}
.notes{grid-column:1/-1;font-size:13.5px;color:var(--fg);background:var(--accbg);border-radius:10px;padding:9px 12px}
.picks{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px;align-items:start}
.pbar{display:inline-block;width:110px;height:7px;border-radius:4px;background:var(--line);overflow:hidden;vertical-align:middle;margin-right:6px}.pbar i{display:block;height:100%;background:var(--muted)}.pbar i.g{background:var(--up)}.pbar i.r{background:var(--down)}
.dsec{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin-top:10px}.dsec>h4{margin:0 0 8px;font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);font-weight:700}
.mini{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}.mini span{font-size:12px;background:var(--soft);border-radius:6px;padding:3px 7px}
.kl2{display:grid;grid-template-columns:minmax(300px,1.1fr) minmax(260px,1fr);gap:14px}.kl2 table td,.kl2 table th{padding:5px 8px}
td.nw,.det td.nw{white-space:nowrap}.detin{position:sticky;left:14px;max-width:calc(100vw - 70px)}.kl2>div,.dgrid>div{min-width:0}.dsec .wrap{overflow-x:auto}.legend2{font-size:12px;color:var(--muted);margin-top:6px}
details.meth{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 14px;margin:10px 0;font-size:13px}details.meth summary{cursor:pointer;font-weight:700}details.meth ol{margin:6px 0;padding-left:20px}details.meth li{margin:3px 0}
.pcol{background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);overflow:hidden}
.pcol>h3{margin:0;padding:10px 14px;font-size:15px;display:flex;justify-content:space-between;align-items:center}
.pcol.s>h3{background:var(--downbg);color:var(--down)}.pcol.l>h3{background:var(--upbg);color:var(--up)}
.pick{padding:12px 14px;border-top:1px solid var(--line)}
.ph{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}.ph .sym{font-weight:800;font-size:16px}
.score{display:inline-flex;align-items:center;justify-content:center;min-width:34px;height:24px;border-radius:7px;
font-weight:800;font-size:13px;padding:0 6px;background:var(--soft)}
.score.strong{background:var(--up);color:#fff}.score.mild{background:var(--upbg);color:var(--up)}.score.danger{background:var(--down);color:#fff}
.plan{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin:9px 0 6px}
.plan div{background:var(--soft);border-radius:8px;padding:6px 8px;min-width:0}
.plan .k{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.03em}
.plan .v{font-weight:700;font-size:13.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.plan .p{font-size:12px}
.hint{font-size:12.5px;margin:2px 0 6px}.why{margin:4px 0 0;padding-left:18px;font-size:13px;color:var(--muted)}
.why li{margin:2px 0}.empty{padding:16px 14px;color:var(--muted)}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:24px 0 0}
.tab{border:1px solid var(--line);border-bottom:none;background:var(--soft);border-radius:10px 10px 0 0;padding:9px 14px;
font-weight:700;cursor:pointer;color:var(--muted)}.tab.act{background:var(--card);color:var(--fg)}
.panel{background:var(--card);border:1px solid var(--line);border-radius:0 12px 12px 12px;box-shadow:var(--shadow)}
.tools{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:10px 12px;border-bottom:1px solid var(--line)}
.tools input[type=search]{border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:8px;padding:6px 10px;font:inherit;min-width:180px}
.tools label{font-size:13px;color:var(--muted);display:flex;gap:5px;align-items:center;cursor:pointer}
.legend{font-size:12.5px;color:var(--muted);margin-left:auto;display:flex;gap:10px;flex-wrap:wrap}
.legend span::before{content:"";display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.lg-s::before{background:var(--up)}.lg-m::before{background:var(--upbg);border:1px solid var(--up)}.lg-d::before{background:var(--down)}
.wrap{overflow-x:auto}
table{border-collapse:separate;border-spacing:0;width:100%;font-variant-numeric:tabular-nums}
th{position:sticky;top:0;background:var(--card);z-index:1;font-size:12px;font-weight:600;color:var(--muted);text-align:right;
padding:9px 10px;border-bottom:1px solid var(--line);white-space:nowrap;cursor:pointer;user-select:none}
th.l,td.l{text-align:left}th:hover{color:var(--fg)}th.sorted::after{content:" ▾"}th.sorted.asc::after{content:" ▴"}
td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap;vertical-align:top}
tr.r{cursor:pointer}tr.r:hover td{background:var(--soft)}
tr.r td:first-child{border-left:4px solid transparent}
tr.r.strong td:first-child{border-left-color:var(--up)}tr.r.mild td:first-child{border-left-color:color-mix(in srgb,var(--up) 45%,transparent)}
tr.r.danger td:first-child{border-left-color:var(--down)}tr.r.danger td{background:color-mix(in srgb,var(--downbg) 55%,transparent)}
td .sub{display:block;font-size:12px;color:var(--muted)}
.sbar{display:inline-flex;align-items:center;gap:6px}.sbar i{display:inline-block;width:48px;height:6px;border-radius:3px;background:var(--soft);overflow:hidden}
.sbar i b{display:block;height:100%;background:var(--up)}.danger .sbar i b{background:var(--down)}
.symc{font-weight:800}.flagn{display:inline-block;margin-left:6px;background:var(--down);color:#fff;border-radius:999px;font-size:11px;padding:0 6px;font-weight:700}
.det td{background:var(--bg)!important;white-space:normal;text-align:left;padding:12px 14px}
.dgrid{display:grid;grid-template-columns:minmax(260px,1.3fr) minmax(240px,1fr);gap:14px}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chip{border-radius:7px;padding:3px 8px;font-size:12.5px;background:var(--card);border:1px solid var(--line)}
.chip.p{border-color:color-mix(in srgb,var(--up) 40%,var(--line))}.chip.p b{color:var(--up)}
.chip.m{border-color:color-mix(in srgb,var(--down) 40%,var(--line))}.chip.m b{color:var(--down)}
.chip.f{background:var(--downbg);color:var(--down);border-color:transparent;font-weight:600}.chip.i{background:var(--warnbg);color:var(--warn);border-color:transparent}
.kv{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;font-size:13px}.kv dt{color:var(--muted)}.kv dd{margin:0;font-weight:600}
.ptext{background:var(--accbg);color:var(--acc);border-radius:8px;padding:7px 10px;font-weight:600;font-size:13px;margin-bottom:8px}
.foot{color:var(--muted);font-size:12.5px;margin-top:18px}
.toast{position:fixed;right:16px;bottom:16px;max-width:380px;background:var(--card);border:1px solid var(--line);border-left:5px solid var(--up);
border-radius:10px;padding:12px 14px;box-shadow:0 6px 24px rgba(0,0,0,.18);display:none;z-index:50}
.botsec{display:none;margin-top:22px;background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow)}
.app .botsec{display:block}
.bothd{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:12px 14px;border-bottom:1px solid var(--line)}
.bothd h3{margin:0;font-size:16px}.botctl{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:10px 14px;border-bottom:1px solid var(--line)}
.botctl select,.botctl input[type=text]{border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:8px;padding:6px 9px;font:inherit}
.botctl input[type=text]{width:90px}.btn.danger{border-color:var(--down);color:var(--down)}.btn.danger:hover{background:var(--downbg)}
.tacc{padding:10px 14px;border-bottom:1px solid var(--line)}.tacchd{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:8px}.tacchd h4{margin:0;font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}.tacc input[type=text],.trade input[type=text]{border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:8px;padding:5px 8px;font:inherit}.btn.sm{padding:3px 8px;font-size:12px}.pv{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;margin:8px 0}.pv div{background:var(--soft);border-radius:8px;padding:6px 8px}.pv .k{font-size:11px;color:var(--muted);text-transform:uppercase}.livebar{background:var(--downbg);color:var(--down);border-radius:8px;padding:6px 10px;font-weight:700}
.botgrid{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:14px;padding:12px 14px}
.botgrid h4{margin:0 0 6px;font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.evl{list-style:none;margin:0;padding:0;font-size:12.5px;max-height:260px;overflow:auto}.evl li{padding:4px 0;border-bottom:1px dashed var(--line)}
.evl .t{color:var(--muted);margin-right:6px;font-variant-numeric:tabular-nums}.evl .loi{color:var(--down)}.evl .canh_bao{color:var(--warn)}
.bmsg{padding:0 14px 10px;font-size:13px}.kpis{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.kpi{background:var(--soft);border-radius:8px;padding:6px 10px;font-size:12.5px}.kpi b{font-size:14px}
@media (max-width:700px){.botgrid{grid-template-columns:1fr}}
@media (max-width:700px){header.top{position:static}.ctl{width:100%}.status{flex:1 1 100%;width:100%;display:block}.btn{padding:6px 9px}.plan{grid-template-columns:repeat(3,1fr)}.dgrid,.kl2{grid-template-columns:1fr}.pbar{width:56px}.picks{grid-template-columns:1fr}}
"""

JS = r"""
const D = window.__DATA__;
const isApp = location.protocol.startsWith('http');
if (isApp) document.documentElement.classList.add('app');
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function fp(v){ if(v==null) return '–'; const a=Math.abs(v); const d=a>=1000?2:a>=1?4:a>=0.01?5:7;
  return Number(v.toFixed(d)).toLocaleString('en-US',{maximumFractionDigits:d}); }
function pc(v,d=1,cls=true){ if(v==null) return '<span class="muted">–</span>'; const r=Number(v.toFixed(d))||0; const s=(r>0?'+':'')+r.toFixed(d)+'%';
  return cls?`<span class="${r>0?'up':r<0?'down':''}">${s}</span>`:s; }
function n(v,d=2){ return v==null?'–':v.toFixed(d); }
function usd(v){ if(v==null) return '–'; return v>=1e9?(v/1e9).toFixed(2)+'B':v>=1e6?(v/1e6).toFixed(1)+'M':(v/1e3).toFixed(0)+'K'; }
function bnLink(s){ return `https://www.binance.com/vi/futures/${s}`; }

/* ---------- bối cảnh thị trường ---------- */
function renderMarket(){
  const c=D.ctx||{}; const t=[];
  const reg={up:['TĂNG','b-up'],down:['GIẢM','b-down'],flat:['ĐI NGANG','b-flat']}[c.btc_regime]||['KHÔNG RÕ','b-flat'];
  t.push(`<div class="tile"><div class="k">Bitcoin</div><div class="v num">${c.btc_price?fp(c.btc_price):'–'}</div>
    <div class="s">24h ${pc(c.btc_chg24)} · 4h ${pc(c.btc_chg4)} <span class="badge ${reg[1]}">${reg[0]}${c.btc_strong&&c.btc_regime!=='flat'?' MẠNH':''}</span></div></div>`);
  t.push(`<div class="tile"><div class="k">BTC Dominance</div><div class="v num">${c.btc_dominance!=null?c.btc_dominance.toFixed(1)+'%':'–'}</div>
    <div class="s">Vốn hóa thị trường 24h ${pc(c.total_mcap_chg24)}</div></div>`);
  const fg=c.fear_greed;
  t.push(`<div class="tile"><div class="k">Fear &amp; Greed</div><div class="v num">${fg??'–'} <span style="font-size:14px;font-weight:600">${esc(c.fear_greed_text||'')}</span></div>
    <div class="fg">${fg!=null?`<i style="left:calc(${fg}% - 1px)"></i>`:''}</div></div>`);
  const cnt=D.sections.map(s=>`${s.mode==='short'?'Suy yếu':'Sắp tăng'}: <b>${s.rows.length}</b>`).join(' · ');
  t.push(`<div class="tile"><div class="k">Lượt quét</div><div class="v" style="font-size:17px">${esc(D.ts)}</div><div class="s">${cnt}</div></div>`);
  const notes=(D.ctx_lines||[]).filter(x=>x.startsWith('→'));
  if(notes.length) t.push(`<div class="notes">${notes.map(esc).join('<br>')}</div>`);
  $('#market').innerHTML=t.join('');
}

/* ---------- gợi ý ---------- */
function planGrid(p){
  if(!p) return '<div class="hint muted">Chưa đủ dữ liệu để lập kế hoạch.</div>';
  const rel=x=>pc((x/p.entry-1)*100,1);
  const zone=`${fp(p.entry_lo)} – ${fp(p.entry_hi)}`;
  return `<div class="hint">${p.in_zone?'<span class="badge b-acc">Vào ngay được</span> giá đang trong vùng':'<span class="badge b-warn">Chờ giá</span> '+(p.side==='short'?'hồi lên vùng':'lùi về vùng')}
     <span class="muted">· ${esc(p.basis)}</span></div>
   <div class="plan num">
    <div><div class="k">Vùng vào</div><div class="v" title="${zone}">${fp(p.entry)}</div><div class="p muted">${zone}</div></div>
    <div><div class="k">Cắt lỗ</div><div class="v down">${fp(p.sl)}</div><div class="p">${rel(p.sl)}</div></div>
    <div><div class="k">TP1</div><div class="v up">${fp(p.tp1)}</div><div class="p">${rel(p.tp1)}</div></div>
    <div><div class="k">TP2</div><div class="v up">${fp(p.tp2)}</div><div class="p">${rel(p.tp2)}</div></div>
    <div><div class="k">R:R</div><div class="v ${p.good_rr?'up':'down'}">${n(p.rr1,1)}</div><div class="p muted">TP2 ${n(p.rr2,1)}</div></div>
   </div>`;
}
function renderPicks(){
  const out=[];
  for(const [mode,label,cls] of [['short','ĐÁNG CÂN NHẮC SHORT','s'],['pump','ĐÁNG CÂN NHẮC LONG','l']]){
    const sec=D.sections.find(s=>s.mode===mode); if(!sec) continue;
    const syms=(D.verdict||{})[mode]||[];
    const rows=syms.map(s=>sec.rows.find(r=>r.symbol===s)).filter(Boolean);
    const items=rows.map(r=>`<div class="pick">
      <div class="ph"><a class="sym" href="${bnLink(r.symbol)}" target="_blank" rel="noopener">${esc(r.symbol)}</a>
        <span class="score ${r.level}">${Math.round(r.score)}</span>${klBadge(r.ket_luan)}<span class="num">${fp(r.price)}</span>
        <span class="muted">24h</span> ${pc(r.change_24h)} <span class="muted">4h</span> ${pc(r.price_chg_4h)}</div>
      ${planGrid(r.plan)}
      <div class="mini">${dirChips(r)}</div>${miniParts(r)}
      <ul class="why">${r.plus.slice(0,3).map(x=>`<li>${esc(x[1])}</li>`).join('')}</ul></div>`).join('');
    out.push(`<div class="pcol ${cls}"><h3>${label}<span style="font-size:12px;font-weight:600">${rows.length} coin</span></h3>
      ${items||'<div class="empty">Không có coin nào đủ điều kiện ở lượt quét này.</div>'}</div>`);
  }
  $('#picks').innerHTML=out.join('');
}

/* ---------- bảng ---------- */
const COLS=[
 {k:'rank',h:'#',l:1,v:r=>r.rank,f:r=>r.rank},
 {k:'symbol',h:'Coin',l:1,v:r=>r.symbol,f:r=>`<span class="symc">${esc(r.symbol)}</span>${r.flags.length?`<span class="flagn" title="${esc(r.flags.join(' | '))}">⚠ ${r.flags.length}</span>`:''}
   <span class="sub">${r.days_listed!=null?Math.round(r.days_listed)+' ngày':''}</span>`},
 {k:'score',h:'Điểm tổng hợp',v:r=>r.score,f:r=>`<span class="sbar"><i><b style="width:${Math.min(100,r.score)}%"></b></i><b>${Math.round(r.score)}</b></span>${r.score_goc!=null?`<span class="sub">quét ${Math.round(r.score_goc)} · đa khung ${r.mtf_dong_thuan>0?'+':''}${r.mtf_dong_thuan??'–'}</span>`:''}`},
 {k:'ket_luan',h:'Kết luận',l:1,v:r=>r.score,f:r=>klBadge(r.ket_luan)+(r.huong?`<span class="sub ${/LONG/.test(r.huong)?'up':/SHORT/.test(r.huong)?'down':''}">${esc(r.huong)} ${r.huong_diem>0?'+':''}${Math.round(r.huong_diem)}</span>`:'')
   +(r.wy?`<span class="sub">Wyckoff ${r.wy.kind==='phan_phoi'?'phân phối':'tích lũy'} pha ${r.wy.phase}</span>`:'')},
 {k:'change_24h',h:'Giá · 24h · 4h',v:r=>r.change_24h,f:r=>`${fp(r.price)}<span class="sub">${pc(r.change_24h)} · ${pc(r.price_chg_4h)}</span>`},
 {k:'funding_8h_pct',h:'Funding /8h',v:r=>r.funding_8h_pct,f:r=>`${r.funding_8h_pct==null?'–':pc(r.funding_8h_pct,3)}<span class="sub">sàn khác ${r.other_f8_avg==null?'–':r.other_f8_avg.toFixed(3)+'%'}</span>`},
 {k:'oi_chg_4h',h:'OI 4h · 24h',v:r=>r.oi_chg_4h,f:r=>`${pc(r.oi_chg_4h)}<span class="sub">${pc(r.oi_chg_24h,1,false)}</span>`},
 {k:'ls_global',h:'L/S nhỏ lẻ · top',v:r=>r.ls_global,f:r=>`${n(r.ls_global)}<span class="sub">top ${n(r.ls_top)}</span>`},
 {k:'rsi_1h',h:'RSI 1h · 4h',v:r=>r.rsi_1h,f:r=>`${rsi(r.rsi_1h)}<span class="sub">${r.rsi_4h==null?'–':Math.round(r.rsi_4h)}</span>`},
 {k:'dist_from_high_pct',h:'Cách đỉnh 24h',v:r=>r.dist_from_high_pct,f:r=>r.dist_from_high_pct==null?'–':r.dist_from_high_pct.toFixed(1)+'%'},
 {k:'quote_volume_24h',h:'KL 24h',v:r=>r.quote_volume_24h,f:r=>`${usd(r.quote_volume_24h)}<span class="sub">${r.vol_vs_avg20_1h==null?'':'x'+r.vol_vs_avg20_1h.toFixed(1)+' TB20'}</span>`},
 {k:'plan',h:'Kế hoạch (vào · SL · TP1)',v:r=>r.plan?r.plan.rr1:-1,f:r=>planCell(r.plan)},
];
function klBadge(t){ if(!t) return ''; const c=t.includes('MẠNH')?'b-up':t.includes('CÂN NHẮC')?'b-acc':t.startsWith('CHỜ')?'b-warn':'b-down';
  return ` <span class="badge ${c}">${esc(t)}</span>`; }
const TFN={'15m':'15 phút','1h':'1 giờ','4h':'4 giờ','1d':'1 ngày'};
const sgn=(v,d=0)=>{if(v==null) return '–'; const r=Number(v.toFixed(d))||0; return (r>0?'+':r<0?'−':'')+Math.abs(r).toFixed(d);};
const SHORTN={diem_quet:'Quét',da_khung:'Đa khung',wyckoff:'Wyckoff',mo_hinh_nen:'Nến',so_lenh_dong_tien:'Dòng tiền'};
function dirChips(r){
  const c=t=>/LONG|MUA/.test(t||'')?'up':/SHORT|BÁN/.test(t||'')?'down':'';  // màu theo nhãn: "Trung lập" không tô màu
  return (r.huong?`<span>Hướng kỹ thuật <b class="${c(r.huong)}">${esc(r.huong)} ${sgn(r.huong_diem)}</b></span>`:'')
    +(r.dong_tien?`<span>${esc(r.dong_tien)} <b class="${c(r.dong_tien)}">${sgn(r.dong_tien_diem)}</b></span>`:'');
}
function miniParts(r){
  if(!r.parts||!r.parts.length) return '';
  return `<div class="mini">${r.parts.map(p=>`<span title="${esc(p.name)}: điểm thuận hướng lệnh ${Math.round(p.part)}/100, trọng số ${Math.round(p.weight*100)}%">${SHORTN[p.key]||esc(p.name)} <b class="${p.part>=55?'up':p.part<=45?'down':''}">${Math.round(p.part)}</b></span>`).join('')}</div>`;
}
function partsBlock(r){
  if(!r.parts||!r.parts.length) return '<div class="muted">Không có phân tích tổng hợp (phan_tich đang tắt).</div>';
  const side=r.mode==='short'?'SHORT':'LONG', N=D.nguong||{};
  const rawTxt=p=>p.key==='diem_quet'?`${Math.round(p.raw)}/100`:`<span class="${p.raw>0?'up':p.raw<0?'down':''}">${sgn(p.raw)}</span>`;
  const sum=r.parts.reduce((a,p)=>a+p.contrib,0);
  const rows=r.parts.map(p=>`<tr><td class="l">${esc(p.name)}</td><td>${rawTxt(p)}</td>
    <td class="l nw"><span class="pbar"><i class="${p.part>=55?'g':p.part<=45?'r':''}" style="width:${Math.max(2,p.part)}%"></i></span>${Math.round(p.part)}</td>
    <td>${Math.round(p.weight*100)}%</td><td><b>${p.contrib.toFixed(1)}</b></td></tr>`).join('');
  const cap=r.danger&&r.score<sum-0.5?`<div class="legend2 down">Có cờ đỏ nên điểm bị giới hạn ở 30.</div>`:'';
  return `<div class="wrap"><table><thead><tr><th class="l">Thành phần</th><th title="Giá trị gốc: −100 (giảm/bán) … +100 (tăng/mua)">Giá trị</th><th class="l">Thuận ${side} (0–100)</th><th>Trọng số</th><th>Đóng góp</th></tr></thead>
    <tbody>${rows}<tr><td class="l"><b>Điểm tổng hợp</b></td><td></td><td></td><td>100%</td><td><b>${Math.round(r.score)}</b></td></tr></tbody></table></div>${cap}
    <div class="legend2">Giá trị gốc: dương = nghiêng tăng/mua, âm = nghiêng giảm/bán. Cột "Thuận ${side}": 50 là trung tính, càng cao càng ủng hộ lệnh ${side}.
    Nhãn: ≥ ${N.nguong_manh??70} và ≥ 2 khung đồng thuận → ${side} MẠNH · ≥ ${N.nguong_can_nhac??55} → CÂN NHẮC · ≥ ${N.nguong_cho??40} → CHỜ XÁC NHẬN · thấp hơn → KHÔNG ${side}.</div>`;
}
function tfTable(r){
  if(!r.mtf.length) return '<div class="muted">Không có dữ liệu đa khung.</div>';
  const rows=r.mtf.map(t=>{const m=t.metrics||{}; const sc=t.score;
    const top=t.signals.slice(0,3).map(s=>`<span class="${s[0]>0?'up':'down'}">${s[0]>0?'▲':'▼'}</span> ${esc(s[2])}`).join('<br>');
    return `<tr><td class="l nw"><b>${TFN[t.tf]||t.tf}</b></td><td class="l nw">${esc(t.trend)}</td><td class="${sc>0.05?'up':sc<-0.05?'down':''}"><b>${sgn(sc,2)}</b></td>
      <td>${m.rsi!=null?m.rsi.toFixed(0):'–'}</td><td class="${(m.macd_hist||0)>0?'up':'down'}">${m.macd_hist==null?'–':(m.macd_hist>0?'+':'−')}</td>
      <td>${m.stoch_k!=null?m.stoch_k.toFixed(0):'–'}</td><td>${m.adx!=null?m.adx.toFixed(0):'–'}</td><td>${m.percent_b!=null?m.percent_b.toFixed(2):'–'}</td>
      <td class="l" style="white-space:normal;min-width:240px">${top||'<span class="muted">không có tín hiệu</span>'}</td>
      <td class="l" style="white-space:normal;min-width:200px">${(t.patterns||[]).length?t.patterns.slice(0,4).map(p=>`<span class="${p[0]>0?'up':p[0]<0?'down':'muted'}">${p[0]>0?'▲':p[0]<0?'▼':'◆'}</span> ${esc(p[1])} <span class="muted">(${p[3]===0?'nến vừa đóng':p[3]+' nến trước'}${p[5]?'':', chưa đúng bối cảnh'})</span>`).join('<br>'):'<span class="muted">–</span>'}</td></tr>`;}).join('');
  return `<div class="wrap"><table><thead><tr><th class="l">Khung</th><th class="l">Xu hướng</th><th title="−1 giảm … +1 tăng">Điểm khung</th><th>RSI</th><th>MACD</th><th>Stoch RSI</th><th>ADX</th><th>%B</th><th class="l">Tín hiệu chính</th><th class="l">Mô hình nến</th></tr></thead><tbody>${rows}</tbody></table></div>
    <div class="legend2">Đồng thuận đa khung ${sgn(r.mtf_dong_thuan)} · Mô hình nến ${sgn(r.nen_diem)} (trọng số khung: 15 phút 0.5 · 1 giờ 1 · 4 giờ 1.5 · 1 ngày 2).</div>`;
}
function wyBlock(r){
  if(!r.wy) return '<div class="muted">Chưa thấy cấu trúc tích lũy/phân phối rõ ràng (cần ≥ 3 sự kiện và độ tin cậy ≥ 50%).</div>';
  return `<b>${esc(r.wy.text)}</b><div class="muted">Vùng giá: hỗ trợ ${fp(r.wy.support)} – kháng cự ${fp(r.wy.resistance)}</div>
    <ol style="margin:4px 0 0;padding-left:18px">${r.wy.events.map(e=>`<li><b>${esc(e[0])}</b> ${fp(e[1])} – ${esc(e[2])} <span class="muted">(${e[3]} nến trước)</span></li>`).join('')}</ol>`;
}
function ofBlock(r){
  const o=r.of; if(!o) return '<div class="muted">Chưa có dữ liệu sổ lệnh (tắt trong cấu hình hoặc lỗi khi tải).</div>';
  const cl=v=>v>0.0001?'up':v<-0.0001?'down':'';
  const ob=o.ob, b=o.big, c=o.cvd, t=o.top; const parts=[];
  if(ob){
    const bands=ob.bands.map(x=>`<tr><td class="l">±${x[0]}%${x[4]?'':'*'}</td><td class="up">${usd(x[1])}</td><td class="down">${usd(x[2])}</td>
      <td class="${cl(x[3])}"><b>${Math.round((1+x[3])/2*100)}% mua</b></td></tr>`).join('');
    const walls=(a,cls,name)=>a.length?a.map(w=>`<li><span class="${cls}">${name}</span> ${usd(w[1])} ở ${fp(w[0])} <span class="muted">(${w[2]>0?'+':''}${w[2].toFixed(2)}%)</span></li>`).join(''):`<li class="muted">Không có ${name.toLowerCase()} lớn</li>`;
    parts.push(`<div><b>Sổ lệnh</b> <span class="muted">(chênh giá ${n(ob.spread_bps,1)} bps; lấy về phủ ±${n(ob.cover_pct,1)}%)</span>
      <div class="wrap"><table style="margin-top:4px"><thead><tr><th class="l">Dải</th><th>Lệnh mua</th><th>Lệnh bán</th><th>Tỉ lệ</th></tr></thead><tbody>${bands}</tbody></table></div>
      <ul style="margin:6px 0 0;padding-left:18px">${walls(ob.ask_walls,'down','Tường BÁN')}${walls(ob.bid_walls,'up','Tường MUA')}</ul></div>`);}
  const fl=[];
  if(b) fl.push(`<li>Lệnh lớn (≥ ${usd(b.thr)}) trong ${Math.round(b.minutes)} phút: <span class="up">mua ${usd(b.big_buy)} (${b.n_big_buy} lệnh)</span> / <span class="down">bán ${usd(b.big_sell)} (${b.n_big_sell} lệnh)</span>; chiếm ${Math.round(b.share*100)}% khối lượng</li>
     <li>Toàn bộ ${b.n} giao dịch: mua chủ động ${Math.round((1+b.net_all)/2*100)}%</li>`);
  if(c){ for(const [k,nm] of [['h4','4 giờ'],['h24','24 giờ']]) if(c[k]) fl.push(`<li>CVD ${nm}: <b class="${cl(c[k].ratio)}">${c[k].ratio>0?'+':''}${(c[k].ratio*100).toFixed(1)}%</b> khối lượng <span class="muted">(giá ${c[k].price_chg>0?'+':''}${c[k].price_chg.toFixed(1)}%)</span></li>`); }
  if(t) fl.push(`<li>Top trader long/short: ${t.from.toFixed(2)} → <b class="${cl(t.chg)}">${t.to.toFixed(2)}</b> <span class="muted">(${t.hours} giờ)</span></li>`);
  if(fl.length) parts.push(`<div><b>Dòng tiền lớn</b><ul style="margin:4px 0 0;padding-left:18px">${fl.join('')}</ul></div>`);
  return `<div><b class="${cl(o.bias)}">${esc(o.label)} ${o.bias>0?'+':''}${Math.round(o.bias)}</b>
    <span class="muted">· sổ lệnh ${o.ob_score==null?'–':(o.ob_score>0?'+':'')+Math.round(o.ob_score*100)} · dòng tiền khớp ${o.flow_score==null?'–':(o.flow_score>0?'+':'')+Math.round(o.flow_score*100)} · ảnh chụp lúc quét, tường lệnh có thể bị rút</span>
    <div class="dgrid" style="margin-top:8px">${parts.join('')}</div></div>`;
}
function rsi(v){ if(v==null) return '–'; const c=v>=75?'down':v<=30?'up':''; return `<span class="${c}">${Math.round(v)}</span>`; }
function planCell(p){ if(!p) return '<span class="muted">–</span>';
  return `${p.in_zone?'<span class="badge b-acc">ngay</span> ':''}${fp(p.entry)}<span class="sub"><span class="down">SL ${fp(p.sl)}</span> · <span class="up">TP ${fp(p.tp1)}</span> · R:R <b class="${p.good_rr?'up':'down'}">${n(p.rr1,1)}</b></span>`; }
/* mục 6 trong chi tiết coin: vào lệnh trực tiếp (chỉ trong ứng dụng) */
window.__pv=window.__pv||{};
function tradeBox(r){
  if(!isApp) return '';
  const pref=r.mode==='short'?'SHORT':'LONG';
  return `<div class="dsec trade" data-sym="${esc(r.symbol)}"><h4>6 · Vào lệnh trên Binance</h4>
    <div class="mini" style="margin-top:0;align-items:center"><span>Chế độ <b class="tmode-lbl">${esc(window.__tmodeLbl||'–')}</b></span>
     <label class="muted">Rủi ro <input type="text" class="trisk" value="${esc((window.__risk||{}).rui_ro_moi_lenh_pct??'')}" style="width:56px"> % vốn</label>
     <button class="btn tprev ${pref==='SHORT'?'pri':''}" data-side="SHORT" data-sym="${esc(r.symbol)}">Xem trước SHORT</button>
     <button class="btn tprev ${pref==='LONG'?'pri':''}" data-side="LONG" data-sym="${esc(r.symbol)}">Xem trước LONG</button></div>
    <div class="tout">${window.__pv[r.symbol]||''}</div>
    <div class="legend2">Xem trước không đặt lệnh. Khi xác nhận: vào lệnh thị trường, đặt SL ngay (đặt SL lỗi thì đóng vị thế),
    chốt ${(window.__risk||{}).chot_loi_mot_phan_pct??50}% ở TP1 (${(window.__risk||{}).tp1_r??1}R), phần còn lại ở TP2 (${(window.__risk||{}).take_profit_r??2}R),
    sau TP1 dời SL hòa vốn và bám giá. Giới hạn lỗ ngày, số vị thế, tổng ký quỹ vẫn áp dụng.</div></div>`;
}
function detail(r){
  const chips=[...r.flags.map(f=>`<span class="chip ${f.startsWith('Upbit lưu ý')||f.startsWith('OI bằng')?'i':'f'}">⚠ ${esc(f)}</span>`),
    ...r.plus.map(x=>`<span class="chip p"><b>+${Math.round(x[0])}</b> ${esc(x[1])}</span>`),
    ...r.minus.map(x=>`<span class="chip m"><b>−${Math.round(x[0])}</b> ${esc(x[1])}</span>`)].join('');
  const kv=[['Funding Binance',r.funding_pct==null?'–':r.funding_pct.toFixed(4)+'% / '+r.funding_interval_h+'h'],
    ['Funding OKX / Bybit',`${r.okx_f8==null?'–':r.okx_f8.toFixed(3)+'%'} / ${r.bybit_f8==null?'–':r.bybit_f8.toFixed(3)+'%'} (quy 8h)`],
    ['Giá 8h · OI 8h',`${pc(r.price_chg_8h,1,false)} · ${pc(r.oi_chg_8h,1,false)}`],
    ['% tài khoản long',r.long_pct_global==null?'–':r.long_pct_global.toFixed(0)+'%'],
    ['Taker buy/sell gần nhất',n(r.taker_last)],
    ['Basis (mark/chỉ số)',r.basis_pct==null?'–':r.basis_pct.toFixed(3)+'%'],
    ['OI / vốn hóa',r.oi_mcap_pct==null?'–':r.oi_mcap_pct.toFixed(1)+'%'],
    ['KL spot / futures',r.spot_vs_fut_vol==null?'–':(r.spot_vs_fut_vol*100).toFixed(0)+'%'],
    ['Thanh lý long / short',r.liq_long_usd==null?'–':`${usd(r.liq_long_usd)} / ${usd(r.liq_short_usd)} (${Math.round(r.liq_window_min||0)} phút)`]];
  const reasons=(r.ly_do||[]).map(t=>`<li>${esc(t)}</li>`).join('');
  return `<tr class="det"><td colspan="${COLS.length}"><div class="detin">
   <div class="dsec"><h4>1 · Kết luận</h4><div class="mini" style="margin-top:0">${klBadge(r.ket_luan)} ${dirChips(r)}</div>
     <div class="kl2"><div>${partsBlock(r)}</div><div><b>Lý do</b><ul class="why" style="color:var(--fg)">${reasons||'<li class="muted">–</li>'}</ul></div></div></div>
   <div class="dsec"><h4>2 · Phân tích từng khung giờ & mô hình nến</h4>${tfTable(r)}</div>
   <div class="dsec"><h4>3 · Wyckoff</h4>${wyBlock(r)}</div>
   <div class="dsec"><h4>4 · Sổ lệnh & dòng tiền lớn</h4>${ofBlock(r)}</div>
   <div class="dsec"><h4>5 · Kế hoạch vào lệnh & dấu hiệu của bộ quét</h4><div class="dgrid">
    <div>${r.plan_text?`<div class="ptext">Kế hoạch ${esc(r.plan_text)}</div>`:''}<div class="chips">${chips||'<span class="muted">Chưa thấy dấu hiệu rõ ràng</span>'}</div></div>
    <div><dl class="kv">${kv.map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>
    <div style="margin-top:8px"><a href="${bnLink(r.symbol)}" target="_blank" rel="noopener">Mở ${esc(r.symbol)} trên Binance ↗</a></div></div>
   </div></div>${tradeBox(r)}</div></td></tr>`;
}
/* trạng thái xem (thẻ, sắp xếp, tìm kiếm, dòng đang mở, vị trí cuộn) được giữ qua các lần tải lại trang */
const store={get:(k,d)=>{try{const v=sessionStorage.getItem(k);return v==null?d:JSON.parse(v);}catch(e){return d;}},
  set:(k,v)=>{try{sessionStorage.setItem(k,JSON.stringify(v));}catch(e){}}};
const saved=store.get('bs_state',{});
const state={tab:saved.tab||null,sort:saved.sort||{},q:saved.q||'',hideDanger:!!saved.hideDanger,open:new Set(saved.open||[])};
function saveState(){store.set('bs_state',{tab:state.tab,sort:state.sort,q:state.q,hideDanger:state.hideDanger,open:[...state.open]});
  store.set('bs_scroll',window.scrollY);}
window.addEventListener('beforeunload',saveState);
function renderTabs(){
  if(!state.tab||!D.sections.some(s=>s.mode===state.tab)) state.tab=D.sections[0]?.mode;
  $('#tabs').innerHTML=D.sections.map(s=>`<div class="tab ${s.mode===state.tab?'act':''}" data-m="${s.mode}">
    ${s.mode==='short'?'🔻':'🔺'} ${esc(s.title)} <span class="badge b-flat">${s.rows.length}</span></div>`).join('');
  document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{state.tab=t.dataset.m;renderTabs();renderTable();});
}
function renderTable(){
  const sec=D.sections.find(s=>s.mode===state.tab); if(!sec){$('#tbl').innerHTML='';return;}
  $('#legend').innerHTML=`<span class="lg-s">${esc(sec.green)}</span><span class="lg-m">có một số dấu hiệu</span><span class="lg-d">${esc(sec.red)}</span>`;
  $('#note').textContent=sec.note||'';
  let rows=sec.rows.filter(r=>(!state.q||r.symbol.toLowerCase().includes(state.q))&&(!state.hideDanger||!r.danger));
  const so=state.sort[sec.mode];
  if(so){const c=COLS.find(c=>c.k===so.k); rows=[...rows].sort((a,b)=>{const x=c.v(a),y=c.v(b);
    if(x==null) return 1; if(y==null) return -1; return (x>y?1:x<y?-1:0)*(so.asc?1:-1);});}
  const head=COLS.map(c=>`<th class="${c.l?'l':''} ${so&&so.k===c.k?'sorted'+(so.asc?' asc':''):''}" data-k="${c.k}">${c.h}</th>`).join('');
  const body=rows.map(r=>`<tr class="r ${r.level}" data-s="${esc(r.symbol)}">${COLS.map(c=>`<td class="${c.l?'l':''}">${c.f(r)}</td>`).join('')}</tr>`
    +(state.open.has(sec.mode+r.symbol)?detail(r):'')).join('');
  $('#tbl').innerHTML=rows.length?`<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`
    :'<div class="empty">Không có coin nào'+(sec.rows.length?' khớp bộ lọc.':' đạt điều kiện ứng viên trong lượt quét này.')+'</div>';
  document.querySelectorAll('#tbl th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;const cur=state.sort[sec.mode];
    state.sort[sec.mode]={k,asc:cur&&cur.k===k?!cur.asc:(k==='symbol'||k==='rank')};renderTable();});
  document.querySelectorAll('#tbl tr.r').forEach(tr=>tr.onclick=e=>{if(e.target.closest('a'))return;const id=sec.mode+tr.dataset.s;
    state.open.has(id)?state.open.delete(id):state.open.add(id);renderTable();});
}
$('#q').value=state.q; $('#hd').checked=state.hideDanger;
$('#q').oninput=e=>{state.q=e.target.value.trim().toLowerCase();renderTable();};
$('#hd').onchange=e=>{state.hideDanger=e.target.checked;renderTable();};
$('#stamp').textContent='Quét lúc '+D.ts;
renderMarket();renderPicks();renderTabs();renderTable();
{const y=store.get('bs_scroll',0); if(y) window.scrollTo(0,y);}

/* ---------- chế độ ứng dụng ---------- */
if(isApp){
  let last;  // last_ts của ứng dụng lúc mở trang; chỉ tải lại khi có lượt quét MỚI sau đó
  const ls={get:k=>{try{return Number(localStorage.getItem(k))||0;}catch(e){return 0;}},
    set:(k,v)=>{try{localStorage.setItem(k,String(v));}catch(e){}}};
  let seenAlert=Math.max(ls.get('bs_alert_ts'),Date.now()-10*60*1000);
  const post=(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})}).then(r=>r.json()).catch(()=>null);
  $('#bScan').onclick=()=>post('/api/scan').then(poll);
  $('#bAuto').onclick=()=>post('/api/auto',{on:!$('#bAuto').classList.contains('on')}).then(poll);
  $('#bReview').onclick=()=>{post('/api/review').then(poll);};
  $('#bCfg').onclick=()=>{saveState();location.href='/cau-hinh';};
  $('#bDir').onclick=()=>post('/api/open',{what:'folder'});
  $('#bUnl').onclick=()=>post('/api/open',{what:'unlocks'});
  $('#bQuit').onclick=()=>{if(confirm(window.__botRunning?'BOT ĐANG CHẠY! Tắt ứng dụng sẽ tắt cả bot (lệnh SL/TP đã đặt vẫn nằm trên sàn, nhưng bot không vào lệnh mới và không đặt lại SL/TP nữa). Vẫn tắt?':'Tắt ứng dụng Binance Scanner? (Tự động quét cũng sẽ dừng)')){post('/api/quit');
    document.body.innerHTML='<main><h2>Đã tắt ứng dụng.</h2><p class="muted">Mở lại bằng biểu tượng Binance Scanner trên Desktop.</p></main>';}};
  function beep(){try{const a=new AudioContext(),o=a.createOscillator(),g=a.createGain();o.connect(g);g.connect(a.destination);
    o.frequency.value=880;g.gain.value=.08;o.start();setTimeout(()=>{o.frequency.value=1320},180);setTimeout(()=>o.stop(),380);}catch(e){}}
  function toast(html){const t=$('#toast');t.innerHTML=html;t.style.display='block';setTimeout(()=>t.style.display='none',15000);}
  if('Notification' in window && Notification.permission==='default') Notification.requestPermission();
  async function poll(){
    const s=await fetch('/api/status').then(r=>r.json()).catch(()=>null); if(!s) return;
    $('#dot').className='dot'+(s.busy?' run':'');
    $('#st').textContent=s.message||'';
    $('#bScan').disabled=!!s.busy; $('#bReview').disabled=!!s.busy;
    $('#bAuto').classList.toggle('on',!!s.auto); $('#bAuto').textContent=s.auto?`Tự động: BẬT (${s.interval_min}′)`:'Tự động: TẮT';
    // mỗi cảnh báo chỉ báo 1 lần (nhớ trong trình duyệt, dùng chung cho mọi tab và qua các lần tải lại)
    seenAlert=Math.max(seenAlert,ls.get('bs_alert_ts'));
    if(s.mobile && !window.__mob){ window.__mob=true; ['#bDir','#bUnl'].forEach(q=>{const e=$(q); if(e) e.style.display='none';}); }
    let beeped=false;
    for(const a of (s.alerts||[])){ if(a.ts<=seenAlert) continue;
      toast(`<b>${esc(a.title)}</b><br>${esc(a.body)}`); if(!beeped){beep();beeped=true;}
      try{ if(Notification.permission==='granted') new Notification(a.title,{body:a.body}); }catch(e){} }
    const mx=Math.max(seenAlert,...(s.alerts||[]).map(a=>a.ts)); if(mx>seenAlert){seenAlert=mx;ls.set('bs_alert_ts',mx);}
    if(window.__rv===undefined){ window.__rv=s.review_ready||0; }
    else if(s.review_ready && s.review_ready!==window.__rv){ window.__rv=s.review_ready;
      if(window.__wantReview){ saveState(); location.href='/review'; } }
    if(last===undefined){ last=s.last_ts||null; }
    else if(s.last_ts && s.last_ts!==last && !s.busy){ last=s.last_ts; saveState(); location.reload(); }
  }
  $('#bReview').addEventListener('click',()=>{window.__wantReview=true;});
  poll(); setInterval(poll,3000);
}

/* ---------- khung Bot & giao dịch (chỉ trong ứng dụng) ---------- */
if(isApp){
  const post=(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})}).then(r=>r.json()).catch(()=>null);
  const MODE_VI={dry_run:'MÔ PHỎNG',testnet:'TESTNET',live:'TIỀN THẬT'};
  let bselTouched=false;
  const showPhrase=()=>{$('#bPhrase').style.display=$('#bsel').value==='live'?'inline-block':'none';};
  $('#bsel').onchange=()=>{bselTouched=true;showPhrase();};
  $('#bCheck').onclick=async()=>{ $('#bcheck').innerHTML='<span class="muted">Đang kiểm tra tài khoản…</span>';
    const r=await post('/api/bot/check',{mode:$('#bsel').value});
    if(!r||!r.ok){$('#bcheck').innerHTML=`<span class="down">${esc(r?r.msg:'Lỗi kết nối')}</span>`;return;}
    const ic={true:['✓','up'],false:['✗','down'],null:['!','b-warn']};
    $('#bcheck').innerHTML=`<b>Kiểm tra (${esc(MODE_VI[r.mode]||r.mode)}):</b>`+r.checks.map(c=>{const [m,cl]=ic[String(c.ok)]||ic.null;
      return `<div><span class="${cl==='b-warn'?'':cl}" style="${cl==='b-warn'?'color:var(--warn)':''}">${m} <b>${esc(c.ten)}</b></span> – ${esc(c.chi_tiet)}</div>`;}).join('')
      +(r.checks.some(c=>c.ok===false)?'<div class="down"><b>Chưa đạt – bot sẽ từ chối chạy ở chế độ này.</b></div>':'<div class="up"><b>Đạt – có thể bật bot.</b></div>');};
  $('#bTg').onclick=async()=>{const r=await post('/api/bot/test_telegram'); note(r?r.msg:'Lỗi kết nối',!(r&&r.ok));};
  const note=(t,bad)=>{$('#bmsg').innerHTML=t?`<span class="${bad?'down':'up'}">${esc(t)}</span>`:'';};
  $('#bStart').onclick=async()=>{const r=await post('/api/bot/start',{mode:$('#bsel').value,phrase:$('#bPhrase').value,manage_only:$('#bManage').checked});
    note(r&&!r.ok?r.msg:'Đang khởi động bot (đang kiểm tra tài khoản)…',r&&!r.ok); if(r&&r.ok)$('#bPhrase').value=''; botPoll();};
  $('#bStopBot').onclick=async()=>{await post('/api/bot/stop'); note('Đã gửi lệnh tắt bot (dừng sau bước hiện tại). Lệnh SL/TP trên sàn vẫn giữ nguyên.'); botPoll();};
  $('#bStopFile').onclick=async()=>{const on=!$('#bStopFile').classList.contains('on'); await post('/api/bot/stopfile',{on}); botPoll();};
  $('#bEnv').onclick=()=>{saveState();location.href='/khoa-api';};
  $('#bCloseAll').onclick=async()=>{const r=await post('/api/bot/close_all',{mode:window.__bshow||'dry_run',confirm:$('#bConfirm').value});
    if(r&&r.ok){$('#bConfirm').value='';note('Đang đóng tất cả vị thế và huỷ lệnh chờ (đã bật STOP để bot không vào lại)…');}
    else note(r?r.msg:'Lỗi kết nối',true); botPoll();};
  const tm=ms=>{const d=new Date(ms);return d.toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'});};
  async function botPoll(){
    const s=await fetch('/api/bot').then(r=>r.json()).catch(()=>null); if(!s) return;
    if(s.error && s.running===undefined){ note(s.error,true); return; }
    window.__bshow=s.show_mode;
    const st=$('#bstate');
    if(s.running){st.className='badge '+(s.mode==='live'?'b-down':'b-up');st.textContent='ĐANG CHẠY · '+MODE_VI[s.mode]+(s.manage_only?' · CHỈ QUẢN LÝ':'');}
    else{st.className='badge b-flat';st.textContent='ĐÃ TẮT';}
    window.__risk=s.risk; window.__liveUnlocked=s.live_unlocked;
    $('#bmode').innerHTML=`config.yaml: <b>${esc(s.config_mode)}</b> · bot vào lệnh: <b>${esc((s.sides||[]).join(' + '))}</b> · rủi ro ${s.risk.rui_ro_moi_lenh_pct}%/lệnh (lệnh tay tối đa ${s.risk.rui_ro_lenh_tay_toi_da_pct}%) · TP1 ${s.risk.tp1_r}R chốt ${s.risk.chot_loi_mot_phan_pct}% · TP2 ${s.risk.take_profit_r}R · đòn bẩy ${s.risk.don_bay}x · tối đa ${s.risk.so_vi_the_toi_da} vị thế · lỗ ngày tối đa ${s.risk.lo_toi_da_ngay_pct}% · ngưỡng điểm ${s.risk.nguong_diem}`
      +` · khoá testnet: <b class="${s.testnet_keys?'up':'down'}">${s.testnet_keys?'đã điền':'CHƯA ĐIỀN'}</b>`
      +` · khoá thật: <b class="${s.live_keys?'up':'down'}">${s.live_keys?'đã điền':'CHƯA ĐIỀN'}</b> · Telegram: ${s.telegram?'bật':'tắt'}`;
    $('#bPhrase').placeholder='gõ: '+s.live_phrase; window.__botRunning=s.running;
    if(!bselTouched && !s.running && ['dry_run','testnet','live'].includes(s.config_mode)){ $('#bsel').value=s.config_mode; showPhrase(); }
    $('#bsel').disabled=s.running; $('#bStart').disabled=s.running; $('#bManage').disabled=s.running; $('#bStopBot').disabled=!s.running;
    $('#bStopFile').classList.toggle('on',s.stop_file);
    $('#bStopFile').textContent=s.stop_file?'STOP đang bật – bấm để cho vào lệnh lại':'Dừng vào lệnh mới';
    $('#bCloseAll').disabled=!!s.closing;
    const warn=[]; if(s.error) warn.push(s.error);
    if(s.halted_until) warn.push('Đang tạm dừng vào lệnh mới tới '+tm(s.halted_until*1000)+' (chạm lỗ tối đa trong ngày hoặc thua liên tiếp).');
    if(warn.length) $('#bmsg').innerHTML=warn.map(w=>`<div class="down">${esc(w)}</div>`).join('');
    const ks=Object.entries(s.stats||{});
    $('#bstats').innerHTML=ks.length?ks.map(([m,v])=>`<div class="kpis"><span class="kpi">${MODE_VI[m]||m}</span><span class="kpi">Lệnh <b>${v.so_lenh}</b></span>
      <span class="kpi">Thắng <b>${v.ty_le_thang.toFixed(0)}%</b></span><span class="kpi">Lãi lỗ ròng <b class="${v.lai_lo_rong>=0?'up':'down'}">${v.lai_lo_rong>=0?'+':''}${v.lai_lo_rong.toFixed(2)}</b> USDT</span>
      <span class="kpi">Sụt giảm lớn nhất <b>${v.sut_giam_lon_nhat.toFixed(2)}</b></span></div>`).join('')
      :'<div class="muted" style="font-size:13px">Chưa có lệnh nào đóng.</div>';
    $('#bev').innerHTML=s.events.length?s.events.map(e=>`<li class="${esc(e.level)}"><span class="t">${tm(e.ts_ms)}</span>${esc(e.message)}</li>`).join('')
      :'<li class="muted">Chưa có hoạt động.</li>';
  }
  botPoll(); setInterval(botPoll,5000);

  /* ---------- tài khoản, vị thế, lệnh tay ---------- */
  const SRC={bot:'Bot',tay:'Lệnh tay',ngoai:'Ngoài phần mềm'};
  const tmode=()=>$('#bsel').value;
  const tmsg=(t,bad)=>{$('#tmsg').innerHTML=t?`<span class="${bad?'down':'up'}">${esc(t)}</span>`:'';};
  function setModeLbl(){ const m=tmode(); window.__tmodeLbl=MODE_VI[m]||m;
    $('#tmodelbl').innerHTML=`· <b class="${m==='live'?'down':''}">${esc(window.__tmodeLbl)}</b>`;
    document.querySelectorAll('.tmode-lbl').forEach(e=>{e.textContent=window.__tmodeLbl;e.className='tmode-lbl '+(m==='live'?'down':'');}); }
  async function acctPoll(){
    setModeLbl();
    const m=tmode();
    if(m==='live'){
      $('#tlive').innerHTML=window.__liveUnlocked?'<span class="livebar">TIỀN THẬT – đang mở khoá</span> <button class="btn sm" id="tLock">Khoá lại</button>'
        :'<input type="text" id="tPhrase" placeholder="gõ câu xác nhận để mở khoá" style="width:230px"> <button class="btn danger sm" id="tUnlock">Mở khoá tiền thật</button>';
    } else $('#tlive').innerHTML='';
    if(m==='live' && !window.__liveUnlocked){ $('#tkpi').innerHTML=''; $('#tpos').innerHTML='<div class="muted">Tiền thật đang khoá. Cần config.yaml ghi <code>bot: mode: live</code> và gõ câu xác nhận để xem tài khoản / vào lệnh.</div>'; return; }
    const a=await post('/api/trade/account',{mode:m});
    if(!a){tmsg('Lỗi kết nối',true);return;}
    if(!a.ok){ $('#tkpi').innerHTML=''; $('#tpos').innerHTML=`<div class="down">${esc(a.msg)}</div>`; return; }
    const ac=a.account, cl=v=>v>0?'up':v<0?'down':'';
    $('#tkpi').innerHTML=`<span class="kpi">Số dư ví <b>${ac.wallet.toFixed(2)}</b></span><span class="kpi">Số dư ký quỹ <b>${ac.margin_balance.toFixed(2)}</b></span>
      <span class="kpi">Khả dụng <b>${ac.available.toFixed(2)}</b></span><span class="kpi">Lãi/lỗ chưa chốt <b class="${cl(ac.unrealized)}">${sgn(ac.unrealized,2)}</b></span>
      <span class="kpi">Đã chốt hôm nay <b class="${cl(a.day_realized)}">${sgn(a.day_realized,2)}</b></span><span class="kpi muted">USDT</span>`
      +(a.halted_until&&a.halted_until*1000>Date.now()?`<span class="kpi down">Tạm dừng vào lệnh mới tới ${tm(a.halted_until*1000)}</span>`:'');
    const rows=a.positions.map(p=>`<tr><td class="l"><b>${esc(p.symbol)}</b></td><td class="${p.side==='LONG'?'up':'down'}"><b>${p.side}</b></td>
      <td>${n(p.qty,4)}</td><td>${fp(p.entry)}</td><td>${fp(p.mark)}</td>
      <td class="${cl(p.pnl)}"><b>${sgn(p.pnl,2)}</b>${p.roe!=null?`<span class="sub">${sgn(p.roe,1)}%${p.r_now!=null?' · '+sgn(p.r_now,2)+'R':''}</span>`:''}</td>
      <td class="down">${p.sl==null?'–':fp(p.sl)}</td><td class="up">${p.tp1==null?'–':fp(p.tp1)+(p.tp1_done?' ✓':'')}</td><td class="up">${p.tp==null?'–':fp(p.tp)}</td>
      <td class="l">${esc(SRC[p.source]||p.source||'')}</td>
      <td class="l nw">${p.managed?`<button class="btn sm tbe" data-id="${p.trade_id}">Hòa vốn</button> <button class="btn sm danger tclose" data-id="${p.trade_id}" data-sym="${esc(p.symbol)}">Đóng</button>`
        :`<button class="btn sm danger tcext" data-sym="${esc(p.symbol)}">Đóng…</button>`}</td></tr>`).join('');
    $('#tpos').innerHTML=a.positions.length?`<div class="wrap"><table><thead><tr><th class="l">Coin</th><th>Chiều</th><th>Khối lượng</th><th>Giá vào</th><th>Giá hiện tại</th><th>Lãi/lỗ</th><th>SL</th><th>TP1</th><th>TP2</th><th class="l">Nguồn</th><th class="l"></th></tr></thead><tbody>${rows}</tbody></table></div>`
      :'<div class="muted">Không có vị thế nào.</div>';
  }
  document.addEventListener('click',async ev=>{
    const b=ev.target.closest('button'); if(!b) return;
    if(b.id==='tRefresh') return acctPoll();
    if(b.id==='tUnlock'){ const r=await post('/api/trade/unlock',{phrase:($('#tPhrase')||{}).value||''}); tmsg(r?r.msg:'Lỗi kết nối',!(r&&r.ok)); await botPoll(); return acctPoll(); }
    if(b.id==='tLock'){ await post('/api/trade/lock'); await botPoll(); return acctPoll(); }
    if(b.classList.contains('tclose')){ if(!confirm(`Đóng lệnh ${b.dataset.sym} theo giá thị trường (${window.__tmodeLbl})?`)) return;
      b.disabled=true; const r=await post('/api/trade/close',{mode:tmode(),trade_id:+b.dataset.id}); tmsg(r&&r.ok?'Đã đóng lệnh.':(r?r.msg:'Lỗi kết nối'),!(r&&r.ok)); return acctPoll(); }
    if(b.classList.contains('tbe')){ b.disabled=true; const r=await post('/api/trade/breakeven',{mode:tmode(),trade_id:+b.dataset.id});
      tmsg(r&&r.ok?'Đã dời SL về hòa vốn.':(r?r.msg:'Lỗi kết nối'),!(r&&r.ok)); return acctPoll(); }
    if(b.classList.contains('tcext')){ const c=prompt(`${b.dataset.sym} là vị thế mở NGOÀI phần mềm. Gõ DONG để đóng toàn bộ vị thế này theo giá thị trường:`);
      if(c===null) return; const r=await post('/api/trade/close_external',{mode:tmode(),symbol:b.dataset.sym,confirm:c});
      tmsg(r&&r.ok?'Đã đóng vị thế.':(r?r.msg:'Lỗi kết nối'),!(r&&r.ok)); return acctPoll(); }
    if(b.classList.contains('tprev')||b.classList.contains('topen')){
      const box=b.closest('.trade'), sym=b.dataset.sym, side=b.dataset.side, risk=box.querySelector('.trisk').value;
      const out=box.querySelector('.tout');
      if(b.classList.contains('topen')){
        if(tmode()==='live' && !confirm(`TIỀN THẬT: vào lệnh ${side} ${sym} với rủi ro ${risk}% vốn?`)) return;
        b.disabled=true; out.insertAdjacentHTML('beforeend','<div class="muted">Đang đặt lệnh…</div>');
        const r=await post('/api/trade/open',{mode:tmode(),symbol:sym,side,risk_pct:risk,confirm:true});
        window.__pv[sym]=`<div class="${r&&r.ok?'up':'down'}" style="margin-top:6px"><b>${esc(r?(r.msg||''):'Lỗi kết nối')}</b></div>`;
        out.innerHTML=window.__pv[sym]; return acctPoll();
      }
      out.innerHTML='<div class="muted">Đang tính kế hoạch…</div>';
      const r=await post('/api/trade/preview',{mode:tmode(),symbol:sym,side,risk_pct:risk});
      if(!r||!r.ok){ out.innerHTML=`<div class="down">${esc(r?r.msg:'Lỗi kết nối')}</div>`; return; }
      const p=r.plan, rel=x=>pc((x/p.price-1)*100,2);
      const html=`<div class="pv num"><div><div class="k">Chiều</div><b class="${side==='LONG'?'up':'down'}">${side}</b></div>
        <div><div class="k">Giá hiện tại</div><b>${fp(p.price)}</b></div><div><div class="k">Khối lượng</div><b>${n(p.qty,4)}</b></div>
        <div><div class="k">Giá trị · ký quỹ</div><b>${p.notional.toFixed(2)}</b> · ${p.margin.toFixed(2)} (${p.leverage}x)</div>
        <div><div class="k">Cắt lỗ</div><b class="down">${fp(p.sl)}</b> ${rel(p.sl)}</div>
        <div><div class="k">TP1${p.tp1_qty>0?' ('+n(p.tp1_qty,4)+')':''}</div><b class="up">${p.tp1_qty>0?fp(p.tp1):'–'}</b> ${p.tp1_qty>0?rel(p.tp1):''}</div>
        <div><div class="k">TP2</div><b class="up">${fp(p.tp)}</b> ${rel(p.tp)}</div>
        <div><div class="k">Rủi ro</div><b>${p.risk_usdt.toFixed(2)}</b> USDT (${p.risk_pct}%)</div>
        <div><div class="k">Trượt giá ước tính</div><b>${p.slippage_pct==null?'–':p.slippage_pct.toFixed(2)+'%'}</b></div></div>
        <div class="muted" style="font-size:12.5px">${esc(r.text)}</div>
        ${r.warnings.map(w=>`<div class="down">${esc(w)}</div>`).join('')}
        <div style="margin-top:8px"><button class="btn ${r.mode==='live'?'danger':'pri'} topen" data-side="${side}" data-sym="${esc(sym)}" ${r.can_open?'':'disabled'}>
          XÁC NHẬN VÀO LỆNH ${side} (${esc(MODE_VI[r.mode]||r.mode)})</button> <span class="muted">Giá có thể đổi khi bấm – SL/TP tính lại theo giá khớp, giữ đúng R.</span></div>`;
      window.__pv[sym]=html; out.innerHTML=html;
    }
  });
  $('#bsel').addEventListener('change',()=>{window.__pv={};document.querySelectorAll('.tout').forEach(e=>e.innerHTML='');acctPoll();});
  setTimeout(acctPoll,800); setInterval(()=>{ if(!document.hidden) acctPoll(); },15000);
}
"""

PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{refresh}
<link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#16a34a"><link rel="icon" href="/icon.png">
<link rel="apple-touch-icon" href="/icon.png"><meta name="mobile-web-app-capable" content="yes">
<title>Binance Scanner – {ts}</title><style>{css}</style></head><body>
<header class="top"><div class="topin">
 <div class="brand"><span class="logo">⇅</span>Binance Futures Scanner</div>
 <span class="stamp" id="stamp"></span><span class="grow"></span>
 <div class="ctl"><span class="status"><span class="dot" id="dot"></span><span id="st">Đang kết nối…</span></span>
  <button class="btn pri" id="bScan">Quét ngay</button><button class="btn" id="bAuto">Tự động</button>
  <button class="btn" id="bReview">Kiểm chứng</button><button class="btn" id="bCfg" title="Sửa config.yaml (có kiểm tra lỗi trước khi lưu)">Cấu hình</button>
  <button class="btn" id="bUnl" title="Mở lich_mo_khoa.csv">Lịch mở khóa</button>
  <button class="btn" id="bDir">Thư mục kết quả</button><button class="btn" id="bQuit" title="Tắt ứng dụng">Thoát</button></div>
</div></header>
<main>
 <h2>Bối cảnh thị trường</h2><div class="tiles" id="market"></div>
 <details class="meth"><summary>Phương pháp & cách đọc kết quả</summary>
  <ol>
   <li><b>Lọc ứng viên</b>: top coin tăng mạnh 24h (danh sách SUY YẾU) và coin đang tích lũy/chuẩn bị bứt phá (danh sách SẮP TĂNG), khối lượng đủ lớn.</li>
   <li><b>Điểm bộ quét (0–100)</b>: funding, open interest, tỉ lệ long/short, lực mua/bán chủ động, RSI và phân kỳ, râu nến, khoảng cách tới đỉnh, khối lượng, dữ liệu sàn khác, spot, thanh lý, tin tức.</li>
   <li><b>Đa khung</b> (15 phút · 1 giờ · 4 giờ · 1 ngày): EMA 20/50/200, MACD, RSI, Stoch RSI, Bollinger %B, ADX/DMI, OBV, khối lượng; khung lớn nặng hơn.</li>
   <li><b>Wyckoff</b> (1 giờ, 4 giờ): tìm cấu trúc phân phối (BC → AR → ST → UTAD → SOW → LPSY) hoặc tích lũy (SC → AR → ST → Spring → SOS → LPS).</li>
   <li><b>Mô hình nến</b>: hơn 30 mô hình 1–5 nến, có xét xu hướng trước đó, độ mới và khối lượng.</li>
   <li><b>Sổ lệnh & dòng tiền lớn</b>: mua/bán trong ±0.5/1/2%, tường lệnh, lệnh khớp lớn, CVD 4h/24h, thay đổi vị thế của top trader.</li>
   <li><b>Điểm tổng hợp</b> = trung bình có trọng số các phần trên (xem "Bảng điểm" khi bấm vào một coin); <b>Hướng kỹ thuật</b> cho biết thị trường đang nghiêng LONG hay SHORT, độc lập với danh sách.</li>
  </ol>
  <div class="muted">Đây là công cụ hỗ trợ dựa trên quy tắc kinh nghiệm, không phải lời khuyên đầu tư. Dữ liệu sổ lệnh là ảnh chụp tại lúc quét.
  Hãy dùng nút <b>Kiểm chứng</b> để đo tỉ lệ đúng thực tế của các kết luận trước khi dùng tiền thật.</div>
 </details>
 <h2>Gợi ý <span class="muted" style="font-weight:500;font-size:13px">điểm ≥ {vs}, không có cờ đỏ{rr}</span></h2>
 <div class="picks" id="picks"></div>
 <section class="botsec" id="botsec">
  <div class="bothd"><h3>🤖 Bot & giao dịch trên Binance</h3><span id="bstate" class="badge b-flat">…</span>
   <span class="muted" id="bmode" style="font-size:13px"></span></div>
  <div class="botctl">
   <label class="muted" for="bsel">Chế độ</label>
   <select id="bsel"><option value="dry_run">dry_run – mô phỏng</option><option value="testnet">testnet – tiền ảo</option>
    <option value="live">live – TIỀN THẬT</option></select>
   <input type="text" id="bPhrase" placeholder="gõ câu xác nhận" style="width:230px;display:none" aria-label="Câu xác nhận tiền thật">
   <label class="muted" title="Bot không tự mở lệnh mới, chỉ canh SL/TP, dời SL hòa vốn, SL bám giá cho các lệnh đang mở"><input type="checkbox" id="bManage"> Chỉ quản lý lệnh</label>
   <button class="btn pri" id="bStart">Bật bot</button><button class="btn" id="bStopBot">Tắt bot</button>
   <button class="btn" id="bStopFile" title="Tạo/xoá file STOP">Dừng vào lệnh mới</button>
   <button class="btn" id="bEnv" title="Điền khoá API / Telegram (lưu trong file .env, không hiện lại)">Khoá API</button>
   <button class="btn" id="bCheck" title="Kiểm tra khoá API và cài đặt tài khoản cho chế độ đang chọn">Kiểm tra tài khoản</button>
   <button class="btn" id="bTg">Thử Telegram</button>
   <span class="grow"></span>
   <input type="text" id="bConfirm" placeholder="gõ DONG" aria-label="Xác nhận đóng lệnh của bot">
   <button class="btn danger" id="bCloseAll" title="Đóng vị thế và huỷ lệnh chờ DO BOT MỞ – không đụng lệnh bạn tự mở">Đóng lệnh của bot</button>
  </div>
  <div class="bmsg" id="bmsg"></div><div class="bmsg" id="bcheck"></div>
  <div class="tacc"><div class="tacchd"><h4>Tài khoản & vị thế <span class="muted" id="tmodelbl"></span></h4><span class="grow"></span>
    <span id="tlive"></span><button class="btn" id="tRefresh">Làm mới</button></div>
   <div class="kpis" id="tkpi"></div><div id="tpos"></div><div class="bmsg" id="tmsg" style="padding:6px 0 0"></div></div>
  <div class="botgrid"><div><h4>Kết quả</h4><div id="bstats"></div></div>
   <div><h4>Nhật ký gần nhất</h4><ul class="evl" id="bev"></ul></div></div>
  <p class="foot" style="padding:0 14px 12px;margin:0"><b>Tiền thật</b>: chỉ bật được khi config.yaml ghi <code>bot: mode: live</code>,
  gõ đúng câu xác nhận, và tài khoản vượt qua bước kiểm tra (khoá KHÔNG có quyền rút tiền, có quyền Futures, One-way Mode,
  tắt Multi-Assets). "Đóng lệnh của bot" đóng mọi lệnh do phần mềm mở (bot + lệnh tay trên ứng dụng), không đụng vị thế mở
  ngoài phần mềm. <b>Vào lệnh tay</b>: bấm vào một coin trong bảng → mục 6 "Vào lệnh trên Binance" → Xem trước → Xác nhận.
  Lệnh tay được bảo vệ giống lệnh bot (SL đặt ngay, TP1/TP2, hòa vốn, SL bám giá – khi ứng dụng đang mở hoặc bot đang chạy). Xem README mục 8.</p>
 </section>
 <div class="tabs" id="tabs"></div>
 <div class="panel"><div class="tools"><input type="search" id="q" placeholder="Tìm coin…">
  <label><input type="checkbox" id="hd"> Ẩn coin có cờ đỏ</label><span class="muted" id="note"></span>
  <span class="legend" id="legend"></span></div><div class="wrap" id="tbl"></div></div>
 <p class="foot">Bấm vào một dòng để xem chi tiết và kế hoạch đầy đủ. Funding quy đổi về chu kỳ 8h. OI tính theo số hợp đồng.
 L/S nhỏ lẻ = tỷ lệ tài khoản long/short toàn sàn; top = tỷ lệ vị thế của top 20% trader.
 R:R = lời tới TP1 / lỗ tới SL. Đây là công cụ lọc tham khảo, không phải lời khuyên đầu tư – luôn đặt cắt lỗ và dùng
 "Kiểm chứng" để xem độ chính xác thực tế.</p>
</main><div class="toast" id="toast"></div>
<script>window.__DATA__={data};</script><script>{js}</script></body></html>"""


def write_html(sections, cfg, path, ts, notes, refresh_s=None, ctx=None, verdict=None):
    payload = build_payload(sections, cfg, ts, ctx, verdict, notes)
    rr = cfg.get("plan", {})
    html = PAGE.format(refresh=f'<meta http-equiv="refresh" content="{int(refresh_s)}">' if refresh_s else "",
                       ts=ts, css=CSS, js=JS, data=_json(payload), vs=cfg["report"]["verdict_score"],
                       rr=f", R:R ≥ {rr['min_rr']}" if rr.get("verdict_require_good_rr", True) and rr.get("min_rr") else "")
    atomic_write(path, html)


# ============================================================ trang kiểm chứng
REVIEW_PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Kiểm chứng – Binance Scanner</title>
<style>{css}
.rv table td,.rv table th{{cursor:default}}.big{{font-size:13px}}</style></head><body>
<header class="top"><div class="topin"><div class="brand"><span class="logo">⇅</span>Kiểm chứng bộ chấm điểm</div>
<span class="stamp">{ts} · {days} ngày gần nhất</span><span class="grow"></span>
<a class="btn" href="/" id="back" style="display:none">← Về bảng quét</a></div></header>
<main class="rv">{body}
<p class="foot">Số % là thay đổi giá so với lúc quét; màu xanh = đúng hướng lệnh (short: giá giảm, long: giá tăng),
màu đỏ = ngược hướng. "Ngược tối đa" = giá đi ngược hướng lệnh xa nhất trong 24h (rủi ro / mức
cắt lỗ cần có). Kế hoạch được mô phỏng trên nến 5 phút: chốt 50% ở TP1 rồi dời SL về giá vào; cùng một nến chạm cả SL và
TP thì tính SL. Chưa trừ phí, funding, trượt giá. Cần ≥ 30 mẫu mỗi nhóm mới đủ tin cậy.</p></main>
<script>if(location.protocol.startsWith('http'))document.getElementById('back').style.display='inline-block';</script>
</body></html>"""


def _f(v, d=1, sign=True, short=False):
    """Tô màu theo hướng lệnh: xanh = đúng hướng (short: giá giảm; long: giá tăng), đỏ = ngược hướng."""
    if v is None:
        return '<span class="muted">–</span>'
    good = (v < 0) if short else (v > 0)
    bad = (v > 0) if short else (v < 0)
    cls = "up" if good else "down" if bad else ""
    return f'<span class="{cls}">{v:+.{d}f}%</span>' if sign else f"{v:.{d}f}%"


def _r(v):
    if v is None:
        return "–"
    return f'<b class="{"up" if v > 0 else "down" if v < 0 else ""}">{v:+.2f}R</b>'


def review_section(mode, signals, buckets, min_score, labels=None):
    import html as h
    from datetime import datetime
    info = report.MODE_INFO[mode]
    short = mode == "short"
    g = info["good_move"]
    rows = []
    for s in signals:
        adv = s["max_up_24h"] if short else s["max_down_24h"]
        fav = s["max_down_24h"] if short else s["max_up_24h"]
        pr = s.get("plan_result") or "–"
        prr = s.get("plan_r")
        rows.append(f"<tr><td class='l'>{datetime.fromtimestamp(s['ts_ms'] / 1000):%d/%m %H:%M}</td>"
                    f"<td class='l'><b>{h.escape(s['symbol'])}</b></td><td>{s['score']:.0f}</td><td>{s['price']:.6g}</td>"
                    f"<td>{_f(s['ret_4h'], short=short)}</td><td>{_f(s['ret_12h'], short=short)}</td>"
                    f"<td>{_f(s['ret_24h'], short=short)}</td><td>{_f(adv, short=short)}</td><td>{_f(fav, short=short)}</td><td class='l'>{h.escape(pr)}"
                    f" {'' if prr is None else _r(prr)}</td></tr>")
    sig = (f"<div class='panel'><div class='wrap'><table><thead><tr><th class='l'>Lúc quét</th><th class='l'>Coin</th>"
           f"<th>Điểm</th><th>Giá</th><th>Sau 4h</th><th>Sau 12h</th><th>Sau 24h</th><th>Ngược tối đa</th>"
           f"<th>{'Giảm' if short else 'Tăng'} mạnh nhất</th><th class='l'>Kế hoạch</th></tr></thead><tbody>{''.join(rows)}"
           f"</tbody></table></div></div>") if rows else \
        f"<div class='panel empty'>Chưa có tín hiệu ≥ {min_score:g} điểm đủ 4 giờ để kiểm chứng.</div>"
    def stat_rows(lst):
        return "".join(
            f"<tr><td class='l'><b>{h.escape(str(b['label']))}</b></td><td>{b['n']}</td><td>{_f(b['avg_4h'], short=short)}</td>"
            f"<td>{_f(b['avg_12h'], short=short)}</td><td>{_f(b['avg_24h'], short=short)}</td><td>{b['win_4h']}</td>"
            f"<td>{b['win_12h']}</td><td><b>{b['win_24h']}</b></td><td>{_f(b['avg_adv'], short=short)}</td><td>{b['fill_rate']}</td>"
            f"<td>{b['tp_rate']}</td><td>{b['sl_rate']}</td><td>{_r(b['avg_r'])}</td></tr>" for b in lst)

    def stat_table(first, lst):
        return (f"<div class='panel'><div class='wrap'><table><thead><tr><th class='l'>{first}</th><th>Mẫu</th><th>TB 4h</th>"
                f"<th>TB 12h</th><th>TB 24h</th><th>% {g} 4h</th><th>% {g} 12h</th><th>% {g} 24h</th><th>TB ngược tối đa</th>"
                f"<th>KH: khớp</th><th>KH: chạm TP</th><th>KH: dính SL</th><th>KH: TB R</th></tr></thead>"
                f"<tbody>{stat_rows(lst)}</tbody></table></div></div>")

    lt = ""
    if labels:
        lt = (f"<h2 style='font-size:15px'>Theo nhãn kết luận</h2><p class='muted'>Kết luận đáng tin khi nhãn mạnh "
              f"(MẠNH, CÂN NHẮC) có % {g} và TB R cao hơn rõ rệt so với CHỜ XÁC NHẬN / KHÔNG. Cần đủ mẫu (vài chục trở lên) "
              f"mới nên kết luận.</p>{stat_table('Kết luận lúc quét', labels)}")
    brows = "".join(
        f"<tr><td class='l'><b>{b['label']}</b></td><td>{b['n']}</td><td>{_f(b['avg_4h'], short=short)}</td>"
        f"<td>{_f(b['avg_12h'], short=short)}</td><td>{_f(b['avg_24h'], short=short)}</td><td>{b['win_4h']}</td>"
        f"<td>{b['win_12h']}</td><td><b>{b['win_24h']}</b></td><td>{_f(b['avg_adv'], short=short)}</td><td>{b['fill_rate']}</td><td>{b['tp_rate']}</td><td>{b['sl_rate']}</td>"
        f"<td>{_r(b['avg_r'])}</td></tr>"
        for b in buckets)
    bt = (f"<div class='panel'><div class='wrap'><table><thead><tr><th class='l'>Nhóm điểm</th><th>Mẫu</th><th>TB 4h</th>"
          f"<th>TB 12h</th><th>TB 24h</th><th>% {g} 4h</th><th>% {g} 12h</th><th>% {g} 24h</th><th>TB ngược tối đa</th>"
          f"<th>KH: khớp</th><th>KH: chạm TP</th><th>KH: dính SL</th><th>KH: TB R</th></tr></thead><tbody>{brows}"
          f"</tbody></table></div></div>")
    return (f"<h2>{'🔻' if short else '🔺'} {h.escape(info['title'])}</h2>"
            f"<p class='muted big'>Bộ chấm điểm có giá trị khi nhóm điểm cao có <b>% {g}</b> cao hơn rõ rệt và "
            f"<b>TB R</b> của kế hoạch dương.</p><h2 style='font-size:15px'>Theo nhóm điểm tổng hợp</h2>{bt}{lt}"
            f"<h2 style='font-size:15px'>Tín hiệu ≥ {min_score:g} điểm</h2>{sig}")


def write_review_html(parts, path, ts, days):
    """parts: list of html sections from review_section()."""
    atomic_write(path, REVIEW_PAGE.format(css=CSS, ts=ts, days=f"{days:g}", body="".join(parts) or
                                          "<div class='panel empty'>Chưa có dữ liệu để kiểm chứng.</div>"))
