# -*- coding: utf-8 -*-
"""Trang /coin-nong – phân tích coin đang tăng nóng bằng thống kê 4.325 lần tăng nóng thật trên Binance Futures."""

PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Coin tăng nóng – Binance Scanner</title>
<link rel="icon" href="/icon.png">
<style>
:root{--bg:#f6f4ee;--card:#fff;--ink:#1b1a17;--mut:#6b675c;--line:#e7e2d6;--soft:#f1ede3;--long:#0f9d6b;--longbg:#e3f6ee;
--short:#d8394b;--shortbg:#fbe6e9;--warn:#b7791f;--warnbg:#fdf3e1;--pri:#e0522b;--neu:#8a8576}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#12110e;--card:#1b1a16;--ink:#ece8de;--mut:#a39d8d;--line:#2c2a23;
--soft:#23211b;--long:#2fcf8f;--longbg:#11302a;--short:#ff6577;--shortbg:#3a1820;--warn:#f0b450;--warnbg:#33281a;--pri:#ff7a50;--neu:#7d786a}}
:root[data-theme="dark"]{--bg:#12110e;--card:#1b1a16;--ink:#ece8de;--mut:#a39d8d;--line:#2c2a23;--soft:#23211b;--long:#2fcf8f;--longbg:#11302a;
--short:#ff6577;--shortbg:#3a1820;--warn:#f0b450;--warnbg:#33281a;--pri:#ff7a50;--neu:#7d786a}
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
a{color:var(--pri)}.num{font-variant-numeric:tabular-nums}.wrap{max-width:1180px;margin:0 auto;padding:0 16px}
header{border-bottom:1px solid var(--line);background:var(--bg);position:sticky;top:0;z-index:5}
.top{display:flex;gap:12px;align-items:center;padding:10px 0;flex-wrap:wrap}.ttl{flex:1;min-width:180px}.ttl b{font-size:17px;display:block}.ttl small{color:var(--mut)}
.btn{border:1px solid var(--line);background:var(--card);border-radius:9px;padding:7px 12px;cursor:pointer;text-decoration:none;color:var(--ink);font:inherit}
.btn.pri{background:var(--pri);border-color:var(--pri);color:#fff;font-weight:600}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin:14px 0}
h3{margin:0 0 8px;font-size:15px}.mut{color:var(--mut)}.small{font-size:12.5px}
.truth{border-left:4px solid var(--warn);background:var(--warnbg)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:10px 0}
.kpi{background:var(--soft);border-radius:10px;padding:8px 10px}.kpi .k{font-size:12px;color:var(--mut)}.kpi .v{font-size:18px;font-weight:700}
.coin .hd{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}.coin .sym{font-size:18px;font-weight:800}
.tag{display:inline-block;border-radius:999px;padding:2px 10px;font-weight:700;font-size:12.5px}
.no{background:var(--shortbg);color:var(--short)}.ref{background:var(--soft);color:var(--ink)}.wait{background:var(--warnbg);color:var(--warn)}
ul{margin:6px 0;padding-left:20px}li.flag{color:var(--short);font-weight:600}li.w{color:var(--warn)}
.up{color:var(--long)}.dn{color:var(--short)}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{color:var(--mut);font-weight:600}
</style></head><body>
<header><div class="wrap top">
 <div class="ttl"><b>🔥 Coin tăng nóng</b><small id="msg">Đang tải…</small></div>
 <button class="btn pri" id="refresh">Quét lại</button><a class="btn" href="/">← Trang chính</a>
</div></header>
<main class="wrap">
 <section class="card truth"><h3>Sự thật từ dữ liệu (đọc trước khi vào lệnh)</h3>
 <div id="truth" class="small">…</div></section>
 <div id="list"></div>
 <section class="card"><h3>Kiểm chứng các cách đánh coin nóng (sau phí + trượt giá + funding thật)</h3>
 <div class="small mut" id="stdef"></div><div class="tw" id="strat"></div></section>
 <p class="small mut">Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</p>
</main>
<script>
const $=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const pc=(v,d=0)=>v==null||isNaN(v)?'–':(v*100).toFixed(d)+'%';
const spc=(v,d=1)=>v==null||isNaN(v)?'–':(v>0?'+':'')+(v*100).toFixed(d)+'%';
const px=v=>{if(v==null||isNaN(v))return'–';const a=Math.abs(v);return (+v).toLocaleString('en-US',{maximumFractionDigits:a>=100?2:a>=1?4:a>=0.01?6:8});};
function tagCls(k){return /KHÔNG/.test(k)?'no':/CHƯA/.test(k)?'wait':'ref';}
function coin(c){const f=c.dac_trung,l=c.lich_su,s=c.neu_short,o=l.on_dinh||{};
 if(f.tang24<0.3)return `<section class="card coin"><div class="hd"><span class="sym">${esc(c.sym)}</span>
 <span class="num">${spc(f.tang24)}/24h theo nến 1h đã đóng (ticker ${c.pct24_ticker!=null?'+'+(+c.pct24_ticker).toFixed(1)+'%':'–'})</span>
 <span class="tag wait">${esc(c.ket_luan)}</span></div><div class="small mut">Chưa phải lần tăng nóng theo định nghĩa (≥30% so với giá đóng nến 1h cách đây 24h) – không áp dụng thống kê. Funding ${(f.funding*100).toFixed(4)}%/kỳ · Volume 24h ${(f.vol24_usdt/1e6).toFixed(1)} triệu USDT.</div></section>`;
 return `<section class="card coin"><div class="hd"><span class="sym">${esc(c.sym)}</span>
 <span class="num up"><b>${spc(f.tang24)}</b>/24h (nến 1h đã đóng)</span><span class="tag ${tagCls(c.ket_luan)}">${esc(c.ket_luan)}</span>
 <span class="small mut">giá ${px(f.gia)} · đỉnh 24h ${px(f.dinh24)} (${spc(f.cach_dinh24)})</span></div>
 <div class="small mut">Funding ${(f.funding*100).toFixed(4)}%/kỳ · Volume 24h ${(f.vol24_usdt/1e6).toFixed(1)} triệu USDT · Niêm yết ${f.tuoi_ngay>=9000?'lâu':Math.round(f.tuoi_ngay)+' ngày'}</div>
 ${(c.co_cam.length||c.canh_bao.length)?`<ul>${c.co_cam.map(x=>`<li class="flag">⛔ ${esc(x)}</li>`).join('')}${c.canh_bao.map(x=>`<li class="w">⚠ ${esc(x)}</li>`).join('')}</ul>`:''}
 <div class="small" style="margin-top:6px">Trong <b>${c.so_mau}</b> lần tăng nóng tương tự trước đây <span class="mut">(nhóm ${esc(c.nhom||'tất cả')})</span>:</div>
 <div class="grid">
  <div class="kpi"><div class="k">Giá thấp hơn sau 24h / 72h / 7 ngày</div><div class="v num">${pc(l.giam_24h)} / ${pc(l.giam_72h)} / ${pc(l.giam_7d)}</div></div>
  <div class="kpi"><div class="k">Trung vị biến động 24h / 72h / 7 ngày</div><div class="v num">${spc(l.trungvi_24h,0)} / ${spc(l.trungvi_72h,0)} / ${spc(l.trungvi_7d,0)}</div></div>
  <div class="kpi"><div class="k">Còn tăng thêm ≥20% / ≥50% trong 72h</div><div class="v num dn">${pc(l.tang_them_20)} / ${pc(l.tang_them_50)}</div></div>
  <div class="kpi"><div class="k">Short giữ 7 ngày – lãi TB (sau phí)</div><div class="v num">${spc(l.short7d_tb)}</div></div>
 </div>
 <div class="small">Nếu short: cắt lỗ <b class="num">${px(s.sl)}</b> (cách giá ${s.sl_pct.toFixed(1)}%) – lịch sử giá chạm mức này trong 72h: <b class="num dn">${pc(s.xac_suat_cham_sl_72h)}</b>.
 ${s.gia_tri_lenh_usdt?`Giá trị lệnh tối đa để chỉ mất ${esc(D.rui_ro_pct)}% vốn: <b class="num">${Math.round(s.gia_tri_lenh_usdt).toLocaleString('en-US')} USDT</b>.`:''}</div>
 <div class="small mut">Độ ổn định: trung vị 72h giai đoạn 2024-01..2025-06 ${spc(o.trong_mau_r72)} (n=${o.trong_mau_n??'–'}) · giai đoạn 2025-07..nay ${spc(o.ngoai_mau_r72)} (n=${o.ngoai_mau_n??'–'}).</div>
 </section>`;}
function strat(t){if(!t||!t.chien_luoc)return'';let h='<table><tr><th>Cách đánh</th><th>Chốt lời</th><th>Lệnh 2024-01..2025-06</th><th>Thắng</th><th>TB mỗi lệnh</th><th>Lệnh 2025-07..nay</th><th>Thắng</th><th>TB mỗi lệnh</th></tr>';
 for(const [n,v] of Object.entries(t.chien_luoc))for(const [tp,p] of Object.entries(v)){const a=p.trong_mau||{},b=p.ngoai_mau||{};
  const r=x=>x==null?'–':`<span class="${x>0?'up':'dn'}">${x>0?'+':''}${(+x).toFixed(3)}R</span>`;
  h+=`<tr><td>${esc(n)}</td><td>${esc(tp.replace('TP','')+'R')}</td><td>${a.n??0}</td><td>${a.thang??'–'}%</td><td>${r(a.tbR)}</td><td>${b.n??0}</td><td>${b.thang??'–'}%</td><td>${r(b.tbR)}</td></tr>`;}
 return h+'</table>';}
let D={};
async function load(force){try{D=await (await fetch('/api/coinnong'+(force?'?lam_moi=1':''))).json();}catch(e){$('#msg').textContent='Không kết nối được phần mềm';return;}
 $('#msg').textContent=(D.message||'')+(D.busy?' · đang quét…':'');
 const t=D.tong_ket||{};
 $('#truth').innerHTML=`Dữ liệu: <b>${t.so_su_kien??'…'}</b> lần tăng nóng của <b>${t.so_coin??'…'}</b> coin (${esc(t.giai_doan||'')}; ${esc(t.dinh_nghia||'')}).<ul>
 <li>Phần lớn coin tăng nóng <b>giảm lại</b> sau đó (khoảng 2/3 số lần thấp hơn sau 72h), nhưng khoảng <b>4/10 lần còn tăng thêm ≥20%</b> và <b>1/6 lần tăng thêm ≥50%</b> trước khi giảm – cắt lỗ short đặt gần sẽ bị quét.</li>
 <li><b>Không có cách short hay long coin nóng nào có lãi ổn định</b> sau phí, trượt giá và funding ở cả hai giai đoạn kiểm chứng (bảng cuối trang). Phần mềm vì thế <b>không đưa ra lệnh “ĐỦ ĐIỀU KIỆN”</b> cho coin nóng; các con số dưới đây là xác suất lịch sử để bạn tự cân nhắc rủi ro.</li>
 <li>Hai luật <b>KHÔNG SHORT</b> đứng vững ở cả hai giai đoạn: funding ≥ 0,05%/kỳ và volume 24h &lt; 20 triệu USDT.</li></ul>`;
 const cs=D.coin||[];
 $('#list').innerHTML=D.chua_co?'<section class="card">Đang quét lần đầu…</section>':cs.length?[...cs].sort((a,b)=>(b.dac_trung.tang24>=0.3)-(a.dac_trung.tang24>=0.3)).map(coin).join(''):'<section class="card">Hiện không có coin nào tăng ≥25%/24h.</section>';
 $('#stdef').textContent=t.chi_phi?('Mỗi lần tăng nóng tối đa một lệnh; vào ở giá mở nến kế tiếp; '+t.chi_phi+'. R = số lần rủi ro.'):'';
 $('#strat').innerHTML=strat(t);}
$('#refresh').onclick=()=>{load(true);setTimeout(()=>load(),15000);};
load();setInterval(()=>load(),60000);
</script></body></html>"""
