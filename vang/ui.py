# -*- coding: utf-8 -*-
"""Trang /vang – bảng điều khiển giao dịch VÀNG (XAUUSDT) trên Binance Futures."""

PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vàng XAUUSDT – Binance Scanner</title>
<link rel="icon" href="/icon.png">
<style>
:root{--bg:#f6f4ee;--card:#fff;--ink:#1b1a17;--mut:#6b675c;--line:#e7e2d6;--soft:#f1ede3;
--gold:#b8860b;--goldbg:#fbf3de;--long:#0f9d6b;--longbg:#e3f6ee;--short:#d8394b;--shortbg:#fbe6e9;--warn:#b7791f;--warnbg:#fdf3e1;
--pri:#2f5bea;--neu:#8a8576;--shadow:0 1px 2px rgba(30,25,10,.06),0 4px 14px rgba(30,25,10,.05)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#12110e;--card:#1b1a16;--ink:#ece8de;--mut:#a39d8d;--line:#2c2a23;
--soft:#23211b;--gold:#e0b44c;--goldbg:#2e2715;--long:#2fcf8f;--longbg:#11302a;--short:#ff6577;--shortbg:#3a1820;--warn:#f0b450;--warnbg:#33281a;
--pri:#7c9bff;--neu:#7d786a;--shadow:0 1px 2px rgba(0,0,0,.3)}}
:root[data-theme="dark"]{--bg:#12110e;--card:#1b1a16;--ink:#ece8de;--mut:#a39d8d;--line:#2c2a23;--soft:#23211b;--gold:#e0b44c;--goldbg:#2e2715;
--long:#2fcf8f;--longbg:#11302a;--short:#ff6577;--shortbg:#3a1820;--warn:#f0b450;--warnbg:#33281a;--pri:#7c9bff;--neu:#7d786a}
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
a{color:var(--pri)}button{font:inherit;color:inherit}.num{font-variant-numeric:tabular-nums}
.wrap{max-width:1240px;margin:0 auto;padding:0 16px}
header{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 90%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.top{display:flex;align-items:center;gap:12px;padding:10px 0;flex-wrap:wrap}
.logo{width:34px;height:34px;border-radius:9px;background:linear-gradient(135deg,#f5d77a,#b8860b);display:grid;place-items:center;color:#3a2a00;font-weight:900}
.ttl{flex:1;min-width:170px}.ttl b{font-size:16px;display:block}.ttl small{color:var(--mut)}
.btn{border:1px solid var(--line);background:var(--card);border-radius:9px;padding:7px 12px;cursor:pointer;white-space:nowrap;text-decoration:none;color:var(--ink)}
.btn:hover{border-color:var(--gold)}.btn.pri{background:var(--gold);border-color:var(--gold);color:#fff;font-weight:600}.btn:disabled{opacity:.55}
main{padding:16px 0 40px}.card{background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}
h2{font-size:15px;margin:22px 0 10px;display:flex;gap:8px;align-items:center}h2 small{font-weight:400;color:var(--mut)}
.hero{display:grid;grid-template-columns:1.25fr 1fr;gap:12px}
.verdict{padding:16px 18px;border-top:5px solid var(--neu)}.verdict.L{border-top-color:var(--long)}.verdict.S{border-top-color:var(--short)}.verdict.W{border-top-color:var(--gold)}
.vtop{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.vbig{font-size:26px;font-weight:900;letter-spacing:.01em}
.vbig.L{color:var(--long)}.vbig.S{color:var(--short)}.vbig.W{color:var(--gold)}.vbig.N{color:var(--neu)}
.px{margin-left:auto;text-align:right}.px b{font-size:22px;display:block}.up{color:var(--long)}.dn{color:var(--short)}
.note{color:var(--mut);margin:6px 0 10px}
.ticket{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;background:var(--soft);border-radius:12px;padding:10px 12px}
.ticket .k{font-size:11px;color:var(--mut)}.ticket .v{font-weight:700}.ticket .full{grid-column:1/-1;font-size:12px;color:var(--mut)}
.block{background:var(--warnbg);color:var(--warn);border-radius:10px;padding:8px 12px;font-size:13px;margin-top:8px}
.kpis{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;padding:12px}
.kpi{background:var(--soft);border-radius:10px;padding:8px 10px}.kpi .k{font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.03em}.kpi .v{font-weight:700;font-size:15px}
.kpi .s{font-size:12px;color:var(--mut)}
.chartc{padding:10px 12px}.ctools{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:6px;font-size:12px;color:var(--mut)}
.chip{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:4px 10px;cursor:pointer;font-size:12px}.chip.on{background:var(--ink);color:var(--card)}
canvas{width:100%;height:340px;display:block}
.lg{display:inline-flex;align-items:center;gap:4px}.lg i{width:14px;height:3px;border-radius:2px;display:inline-block}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.grid2{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
.sec{padding:12px 14px;min-width:0;overflow-x:auto}.grid3>*,.grid2>*,.hero>*{min-width:0}.sec h3{margin:0 0 8px;font-size:14px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.tag{font-size:11px;font-weight:700;border-radius:6px;padding:2px 7px;white-space:nowrap;background:var(--soft);color:var(--mut)}
.tag.L{background:var(--longbg);color:var(--long)}.tag.S{background:var(--shortbg);color:var(--short)}.tag.on{background:var(--goldbg);color:var(--gold)}.tag.off{opacity:.7}
.kv{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;font-size:13px}.kv .k{color:var(--mut)}.kv .v{text-align:right}
table{width:100%;border-collapse:collapse;font-size:12px}th,td{padding:5px 6px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{color:var(--mut);font-weight:600}
.mut{color:var(--mut)}.small{font-size:12px}.ev{display:flex;justify-content:space-between;gap:8px;padding:6px 0;border-bottom:1px solid var(--line);font-size:13px}
details{padding:12px 16px;margin-top:12px}summary{cursor:pointer;font-weight:600}.meth{font-size:13px;color:var(--mut)}.meth li{margin:3px 0}
.disc{font-size:12px;color:var(--mut);text-align:center;margin-top:18px}
.toast{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);z-index:60;display:flex;flex-direction:column;gap:6px;align-items:center}
.toast div{background:var(--ink);color:var(--card);padding:9px 14px;border-radius:10px;font-size:13px;max-width:92vw}
.tw{overflow-x:auto}
.tabs{display:flex;gap:6px;padding:0 0 10px;overflow-x:auto}.tab{border:1px solid var(--line);background:var(--card);border-radius:10px;padding:6px 12px;text-decoration:none;color:var(--ink);white-space:nowrap;font-size:13px}
.tab.on{border-color:var(--gold);background:var(--goldbg);font-weight:700}.tab small{color:var(--mut);margin-left:4px}
.badges{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}.badge{font-size:12px;font-weight:700;border-radius:999px;padding:3px 10px;background:var(--soft);color:var(--mut)}
.badge.hi{background:var(--goldbg);color:var(--gold)}.badge.lo{background:var(--warnbg);color:var(--warn)}.badge.no{background:var(--shortbg);color:var(--short)}.badge.ok{background:var(--longbg);color:var(--long)}
.tickets{display:grid;grid-template-columns:1fr;gap:10px}.tk h4{margin:0 0 6px;font-size:13px}
.meter{height:8px;border-radius:5px;background:var(--soft);position:relative;overflow:hidden;margin:4px 0}.meter::after{content:"";position:absolute;left:50%;top:0;bottom:0;width:1px;background:var(--line)}.meter b{position:absolute;top:0;bottom:0;border-radius:5px}
@media (max-width:900px){.hero,.grid3,.grid2{grid-template-columns:1fr}.ticket{grid-template-columns:repeat(2,1fr)}}
</style></head><body>
<header><div class="wrap"><div class="top">
 <a class="btn" href="/">← Trang chính</a>
 <div class="logo" id="logo">Au</div>
 <div class="ttl"><b id="ttl">Vàng · XAUUSDT</b><small id="sub">Binance USDⓈ-M Futures</small></div>
 <button class="btn pri" id="bRun">Phân tích ngay</button>
</div><nav class="tabs" id="tabs"></nav></div></header>
<main class="wrap">
 <section class="card sec" id="cgOne" style="margin-bottom:12px;border-left:5px solid #8a5cf6"><h3>🧠 Chuyên gia thường trực</h3><div class="mut">Đang tải…</div></section>
 <section class="hero">
  <div class="card verdict" id="vd"><div class="mut">Đang tải…</div></div>
  <div class="card kpis" id="kpis"></div>
 </section>
 <h2>Biểu đồ <small id="chs">nến + EMA20 + mức kích hoạt</small></h2>
 <div class="card chartc">
  <div class="ctools"><span class="chip on" data-tf="1">1 giờ</span><span class="chip" data-tf="4">4 giờ</span>
   <span class="lg"><i style="background:#b8860b"></i>EMA20 (1h)</span><span class="lg"><i style="background:#2f5bea"></i>Đỉnh/đáy 20 ngày</span>
   <span class="lg"><i style="background:#8a5cf6"></i>Biên phiên Á</span><span class="lg"><i style="background:#d8394b"></i>Cắt lỗ / <i style="background:#0f9d6b"></i>chốt lời</span></div>
  <canvas id="cv"></canvas></div>
 <h2>3 thiết lập đã kiểm chứng <small>chỉ báo khi nến 1h đóng thỏa điều kiện và không bị luật thời gian chặn</small></h2>
 <div class="grid2" id="setups"></div>
 <div class="grid2" style="margin-top:12px">
  <div class="card sec" id="macro"></div>
  <div class="card sec" id="pos"></div>
 </div>
 <div class="grid2" style="margin-top:12px">
  <div class="card sec" id="events"></div>
  <div class="card sec" id="refs"></div>
 </div>
 <h2>Nhật ký tín hiệu & chạy thử trên giấy <small>tự ghi mỗi tín hiệu, tự tính kết quả theo đúng luật – để biết hệ thống có hiệu quả thật hay không</small></h2>
 <div class="card sec tw" id="journal"></div>
 <details class="card"><summary id="kSum">Kiến thức giao dịch & phương pháp</summary><div class="meth" id="kGold">
  <p><b>Hợp đồng XAUUSDT:</b></p>
  <ul>
   <li>Loại TradFi perpetual: 1 hợp đồng = 1 ounce, giá tính bằng USDT, ký quỹ bằng USDT.</li>
   <li>Funding mỗi <b>4 giờ</b>, trần ±0,5%/kỳ.</li>
   <li>Giao dịch 24/7. Từ tối thứ 6 tới tối Chủ nhật (giờ UTC) thị trường vàng thế giới đóng cửa: giá chỉ số gần như đứng yên, volume còn khoảng 15–20%.</li>
   <li>Lúc mở cửa (khoảng 23h UTC Chủ nhật, tức 6h sáng thứ 2 giờ VN), giá thường nhảy 0,3% và có lúc tới 1,7% trong một giờ, nên <b>lệnh giữ qua cuối tuần có thể trượt qua mức cắt lỗ</b>.</li>
  </ul>
  <p><b>Giờ sôi động:</b></p>
  <ul>
   <li>Phiên Mỹ 13–16h UTC (20–23h giờ VN): volume và biến động cao nhất, cũng là giờ ra tin (CPI, NFP 8:30 sáng New York, FOMC 14:00 New York).</li>
   <li>Phiên Á biến động ít nhất.</li>
  </ul>
  <p><b>Yếu tố vĩ mô:</b></p>
  <ul>
   <li>Vàng thường đi ngược <b>lãi suất thực</b> (vì vàng không trả lãi) và <b>đồng USD</b>.</li>
   <li>Trong dữ liệu 2021–2026, tương quan cùng ngày với lãi suất thực là −0,25 tới −0,48, nhưng <b>bằng 0 trong năm 2025</b>; với USD là −0,3 tới −0,43.</li>
   <li>Đây là quan hệ <b>cùng lúc</b>: dùng xu hướng lãi suất thực để <b>đoán trước</b> giá vàng <b>không có tác dụng</b> trong kiểm chứng (t = 0,4).</li>
   <li>Ngân hàng trung ương mua ròng là lực đỡ dài hạn, không phải tín hiệu ngắn hạn.</li>
  </ul>
  <p><b>Vị thế:</b> funding, tỷ lệ long/short (toàn thị trường và top trader) và tỷ lệ mua/bán chủ động của XAUUSDT <b>không dự báo được giá</b> trong 11 tháng dữ liệu (mọi |t| &lt; 1,6). Chỉ dùng để tham khảo tâm lý đám đông.</p>
  <p><b>Kiểm chứng 3 thiết lập:</b></p>
  <ul>
   <li>Cách làm walk-forward: chọn tham số trên PAXG 2020–2023, kiểm tra trên PAXG 2024 → nay và XAUUSDT. Có tính phí 0,12% khứ hồi, theo đúng luật thời gian.</li>
   <li><b>Cả 3 thiết lập đều lỗ trong giai đoạn 2020–2023</b> và chỉ lãi khi vàng chạy thành xu hướng mạnh (2024–2026).</li>
   <li>Chưa thiết lập nào đạt ý nghĩa thống kê. Vì vậy hãy coi đây là <b>công cụ kỷ luật</b> (vào theo quy tắc, cắt lỗ theo ATR, không ôm lệnh qua cuối tuần, tránh tin), <b>không phải máy in tiền</b>.</li>
   <li>Theo dõi nhật ký trên giấy vài tháng trước khi dùng tiền thật.</li>
  </ul>
  <p><b>Quản lý rủi ro:</b></p>
  <ul>
   <li>Mặc định rủi ro 1% vốn mỗi lệnh, cắt lỗ 3 × ATR(1h) (khoảng 1,4% giá).</li>
   <li>Đòn bẩy thấp nhất đủ ký quỹ (≤ 33% vốn); phần mềm giới hạn 20x dù Binance cho tới 50x.</li>
   <li>Tự đóng lệnh lúc 20h UTC thứ 6 (3h sáng thứ 7 giờ VN) và giữ tối đa 72 giờ.</li>
  </ul>
  <p>Chỉnh mọi thông số trong <code>vang/config.yaml</code>. Chạy lại kiểm chứng bằng <code>python -m vang.backtest</code>.</p>
 </div><div class="meth" id="kCrypto" style="display:none">
  <p><b>Hợp đồng:</b></p>
  <ul>
   <li>USDⓈ-M perpetual, ký quỹ bằng USDT.</li>
   <li>Funding thường mỗi 8 giờ (00h, 08h, 16h UTC = 7h, 15h, 23h giờ VN).</li>
   <li>Giao dịch 24/7 thật, <b>không có cú nhảy giá cuối tuần</b> như vàng, nhưng cuối tuần thanh khoản mỏng hơn.</li>
  </ul>
  <p><b>Luật thời gian:</b> phần mềm không mở lệnh mới trong ±3 giờ quanh FOMC, NFP và tin bạn nhập, vì coin lớn cũng phản ứng mạnh với tin vĩ mô Mỹ. Không có luật đóng lệnh cuối tuần.</p>
  <p><b>Cách vào lệnh:</b></p>
  <ul>
   <li>Dùng đúng 3 thiết lập và hướng nghiêng như phần vàng.</li>
   <li>Tham số được chọn trên dữ liệu 2020–2023 (trong mẫu) của <b>chính coin đó</b>, rồi kiểm tra trên 2024 → nay (ngoài mẫu). Kết quả có ở từng thẻ thiết lập.</li>
   <li>Cắt lỗ theo ATR(1h), rủi ro 1% vốn mỗi lệnh. Đòn bẩy thấp nhất đủ ký quỹ (≤ 33% vốn); phần mềm giới hạn 20x.</li>
  </ul>
  <p><b>Độ tin cậy:</b></p>
  <ul>
   <li>"Thiết lập kích hoạt" là tín hiệu đã kiểm chứng (độ tin cậy trung bình).</li>
   <li>"Hướng nghiêng" chỉ là xu hướng chung: kiểm chứng <b>không thấy lợi thế</b>, nên độ tin cậy thấp. Hãy coi đó là gợi ý chiều ưu tiên, không phải lệnh.</li>
  </ul>
  <p>Theo dõi nhật ký trên giấy vài tháng trước khi dùng tiền thật.</p>
 </div></details>
 <div class="disc">Chỉ đọc dữ liệu công khai (Binance, FRED, lịch FOMC của Fed) – không đặt lệnh, không dùng API key.<br><b>Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</b></div>
</main>
<div class="toast" id="toast"></div>
<script>
const $=q=>document.querySelector(q),$$=q=>[...document.querySelectorAll(q)];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let G=null,TF=1;const SYM=(new URLSearchParams(location.search).get('s')||'XAUUSDT').toUpperCase();
const BASEA=()=>SYM.replace('USDT','');const pxd=v=>{if(v==null||isNaN(v))return'–';v=+v;const a=Math.abs(v);return v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:a>=100?2:a>=1?3:5});};
const px=v=>v==null||isNaN(v)?'–':(+v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:Math.abs(v)>=100?2:Math.abs(v)>=1?3:5});
const nb=(v,d=2,suf='%')=>v==null||isNaN(v)?'–':`<span class="${v>0?'up':v<0?'dn':''}">${v>0?'+':''}${(+v).toFixed(d)}${suf}</span>`;
const usd=v=>{if(v==null||isNaN(v))return'–';const a=Math.abs(v);return (a>=1e9?(v/1e9).toFixed(2)+' tỷ':a>=1e6?(v/1e6).toFixed(2)+' tr':a>=1e3?(v/1e3).toFixed(1)+' K':(+v).toFixed(2))+' $';};
const vn=ms=>{if(!ms)return'–';const d=new Date(+ms+7*3600e3);const p=n=>String(n).padStart(2,'0');return `${p(d.getUTCHours())}:${p(d.getUTCMinutes())} ${p(d.getUTCDate())}/${p(d.getUTCMonth()+1)}`;};
const until=ms=>{const s=(ms-Date.now())/1000;if(s<0)return'đã qua';const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return h>=48?Math.floor(h/24)+' ngày':h? h+' giờ '+m+' phút':m+' phút';};
const trendTxt=v=>v>0?'<span class="up">TĂNG</span>':v<0?'<span class="dn">GIẢM</span>':'<span class="mut">chưa rõ</span>';
function toast(h,ms=3500){const t=document.createElement('div');t.innerHTML=h;$('#toast').appendChild(t);setTimeout(()=>t.remove(),ms);}
function ticketText(p,kind){if(!p)return'';const wk=G.dong_cuoi_tuan_luc?`Đóng lệnh trước ${vn(G.dong_cuoi_tuan_luc)} (giờ VN, trước cuối tuần) nếu chưa chạm SL/TP; `:'';
 return `${SYM} ${p.huong} – ${kind} (Binance Futures)
Kết luận: ${G.ket_luan} · ${G.nguon_ket_luan} · độ tin cậy ${G.do_tin_cay}
Vào: ${px(p.vao)}${kind==='LỆNH CHỜ'?' (lệnh giới hạn)':' (quanh giá hiện tại)'}
Cắt lỗ (SL): ${px(p.sl)} (${(+p.rui_ro_pct_gia).toFixed(2)}%)
Chốt lời (TP): ${px(p.tp)} (R:R ${p.rr})
Khối lượng: ${p.kl_xau} ${BASEA()} (~${usd(p.gia_tri_usdt)}) · Đòn bẩy x${p.don_bay} · Ký quỹ ~${usd(p.ky_quy_usdt)}
Rủi ro nếu chạm SL: ~${usd(p.rui_ro_usdt)} · Lời nếu chạm TP: ~${usd(p.loi_muc_tieu_usdt)}
${G.diem_sai?G.diem_sai.mo_ta+'\n':''}${wk}giữ tối đa 72 giờ.
Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.`;}
async function copyT(which){const p=which==='cho'?G.ke_hoach_cho:G.ke_hoach;const t=ticketText(p,which==='cho'?'LỆNH CHỜ':'VÀO NGAY');try{await navigator.clipboard.writeText(t);toast('Đã sao chép phiếu lệnh');}catch(e){prompt('Sao chép phiếu lệnh:',t);}}
function tkHtml(p,title,which){if(!p)return'';return `<div class="tk"><h4>${title}</h4><div class="ticket num"><div><div class="k">Vào</div><div class="v">${px(p.vao)}</div></div>
 <div><div class="k">Cắt lỗ SL (${(+p.rui_ro_pct_gia).toFixed(2)}%)</div><div class="v dn">${px(p.sl)}</div></div>
 <div><div class="k">Chốt lời TP · R:R</div><div class="v up">${px(p.tp)} · ${p.rr}</div></div>
 <div><div class="k">Khối lượng</div><div class="v">${p.kl_xau} ${BASEA()}</div></div>
 <div><div class="k">Giá trị · đòn bẩy</div><div class="v">${usd(p.gia_tri_usdt)} · x${p.don_bay}</div></div>
 <div><div class="k">Ký quỹ</div><div class="v">${usd(p.ky_quy_usdt)}</div></div>
 <div><div class="k">Rủi ro / lời mục tiêu</div><div class="v"><span class="dn">−${usd(p.rui_ro_usdt)}</span> / <span class="up">+${usd(p.loi_muc_tieu_usdt)}</span></div></div>
 <div><div class="k">Thanh lý ước tính</div><div class="v ${p.thanh_ly_an_toan?'':'dn'}">${px(p.gia_thanh_ly_uoc_tinh)}${p.thanh_ly_an_toan?'':' ⚠'}</div></div>
 </div>${p.giam_khoi_luong?`<div class="block">⚠ Cắt lỗ hẹp: đã GIẢM khối lượng để ký quỹ không vượt giới hạn – rủi ro thực ~${usd(p.rui_ro_usdt)} (thấp hơn mục tiêu)</div>`:''}
 ${p.lech_atr!=null&&which==='ngay'&&G.nguon_ket_luan==='THIẾT LẬP'?`<div class="small mut" style="margin-top:6px">Giá vào neo lúc tín hiệu (đóng nến 1h). Giá hiện tại ${px(p.gia_hien_tai)} – đã đi ${(+p.lech_atr).toFixed(2)} ATR theo hướng lệnh${p.lech_atr>0.5?' → <b class="dn">không đuổi lệnh</b>':''}.</div>`:''}
 <div style="margin-top:6px"><button class="btn ${which==='ngay'?'pri':''}" onclick="copyT('${which}')">Sao chép phiếu</button></div></div>`;}
function renderVerdict(){const g=G,v=g.ket_luan,c=v==='LONG'?'L':v==='SHORT'?'S':'N';const m=g.thi_truong||{};
 const tc=g.do_tin_cay,tcc=tc==='TRUNG BÌNH'?'hi':tc==='THẤP'?'lo':'no',st=g.trang_thai_vao,stc=st==='CÓ THỂ VÀO'?'ok':/KHÔNG|BỎ/.test(st)?'no':'lo';
 const sc=g.diem_huong??0,parts=g.thanh_phan_huong||{};const w=Math.abs(sc)/5*50;
 let h=`<div class="vtop"><span class="vbig ${c}">${esc(v)}</span><span class="tag on">${esc(g.phien.ten)}</span>
 <div class="px num"><b>${px(g.gia)}</b>${nb(m.pct24)} <span class="mut small">24h</span></div></div>
 <div class="badges"><span class="badge ${g.nguon_ket_luan==='THIẾT LẬP'?'hi':''}">Nguồn: ${esc(g.nguon_ket_luan)}</span><span class="badge ${tcc}">Độ tin cậy: ${esc(tc)}</span><span class="badge ${stc}">${esc(st)}</span></div>
 <div class="note">${esc(g.ghi_chu)}</div>
 <div class="small mut">Điểm hướng ${sc>0?'+':''}${sc}/5 (−5 = giảm mạnh, +5 = tăng mạnh)</div>
 <div class="meter"><b style="${sc>=0?'left:50%':'right:50%'};width:${w}%;background:${sc>=0?'var(--long)':'var(--short)'}"></b></div>
 <div class="tickets">${tkHtml(g.ke_hoach,'Phương án 1 – vào ngay quanh giá hiện tại','ngay')}${tkHtml(g.ke_hoach_cho,'Phương án 2 – lệnh chờ giá tốt hơn (hồi về EMA20 1h)','cho')}</div>
 ${g.diem_sai?`<div class="block" style="${g.diem_sai.da_vi_pham?'':'background:var(--soft);color:var(--ink)'}">🎯 Điểm sai: ${esc(g.diem_sai.mo_ta)}</div>`:''}
 <div class="small mut" style="margin-top:6px">${g.dong_cuoi_tuan_luc?`Đóng lệnh lúc <b>${vn(g.dong_cuoi_tuan_luc)}</b> (trước cuối tuần) nếu chưa chạm SL/TP · `:''}giữ tối đa 72 giờ · SL / TP theo bội số ATR(1h) của ${g.nguon_ket_luan==='THIẾT LẬP'?'thiết lập kích hoạt':'mục hướng nghiêng'} (vang/config.yaml)</div>`;
 if(g.chan&&g.chan.length)h+=`<div class="block">⛔ ${g.chan.map(esc).join('<br>⛔ ')}</div>`;
 const old=g.tuoi_giay!=null&&g.chu_ky_giay&&g.tuoi_giay>2*g.chu_ky_giay;
 if(g.loi_moi_nhat||old||g.dang_chay===false)h=`<div class="block" style="margin-bottom:8px">⚠ ${g.dang_chay===false?'Phân tích nền đang TẮT – kết quả bên dưới là của lần chạy trước. ':''}${old?`Kết quả đã cũ (${Math.round(g.tuoi_giay/60)} phút trước) – KHÔNG dùng để vào lệnh. `:''}${g.loi_moi_nhat?'Lượt phân tích gần nhất lỗi: '+esc(g.loi_moi_nhat):''}</div>`+h;
 const vd=$('#vd');vd.className='card verdict '+c;vd.innerHTML=h;}
function renderKpis(){const g=G,m=g.thi_truong||{},b=g.bien_dong||{},x=g.xu_huong||{},nx=(g.su_kien||[]).find(e=>e.t>Date.now());
 const fu=m.funding;const k=(t,v,s)=>`<div class="kpi"><div class="k">${t}</div><div class="v num">${v}</div>${s?`<div class="s">${s}</div>`:''}</div>`;
 $('#kpis').innerHTML=k('Xu hướng D1 · H4',`${trendTxt(x.d1)} · ${trendTxt(x.h4)}`,`Động lực 20 ngày ${nb(x.dong_luc_20n_pct,1)} · 60 ngày ${nb(x.dong_luc_60n_pct,1)}`)+
 k('Biến động (ATR)',`${px(b.atr_1h)} / giờ`,`${(+b.atr_1h_pct).toFixed(2)}% mỗi giờ · ${b.atr_d1_pct?(+b.atr_d1_pct).toFixed(2)+'% mỗi ngày':''}`)+
 k(`Funding (kỳ ${g.ky_funding_gio||'?'} giờ)`,nb(fu!=null?fu*100:null,4),`quy năm ${nb(fu!=null&&g.ky_funding_gio?fu*24/g.ky_funding_gio*365*100:null,1)} · kỳ tới ${vn(m.funding_tiep)}`)+
 k('Mark − index (basis)',nb(m.basis_pct,3),`volume 24h ${usd(m.vol24)}`)+
 k('Tin lớn tiếp theo',nx?esc(nx.ten.split('(')[0]):'–',nx?`${vn(nx.t)} · còn ${until(nx.t)}`:'')+
 (g.dong_cuoi_tuan_luc?k('Đóng cửa cuối tuần',vn(g.dong_cuoi_tuan_luc),`còn ${until(g.dong_cuoi_tuan_luc)} – đóng mọi lệnh trước mốc này`)
  :k('Giao dịch 24/7','không luật cuối tuần',`cao / thấp 24h: ${px(m.cao24)} / ${px(m.thap24)}`));}
function bars(){const raw=G.nen||[];if(TF===1)return raw.slice(-24*7);const out=[];let cur=null;
 for(const r of raw){const b=Math.floor(r[0]/(4*3600e3))*4*3600e3;if(!cur||cur[0]!==b){if(cur)out.push(cur);cur=[b,r[1],r[2],r[3],r[4]];}else{cur[2]=Math.max(cur[2],r[2]);cur[3]=Math.min(cur[3],r[3]);cur[4]=r[4];}}
 if(cur)out.push(cur);return out.slice(-120);}
function drawChart(){const cv=$('#cv'),dpr=window.devicePixelRatio||1,W=cv.clientWidth,Hh=cv.clientHeight;cv.width=W*dpr;cv.height=Hh*dpr;
 const ctx=cv.getContext('2d');ctx.scale(dpr,dpr);ctx.clearRect(0,0,W,Hh);const B=bars();if(!B.length)return;
 const cs=getComputedStyle(document.documentElement);const col=n=>cs.getPropertyValue(n).trim();
 const st=G.thiet_lap||{},d20=(st.pha_dinh_day_20n||{}).dieu_kien||{},as=(st.pha_bien_phien_a||{}).dieu_kien||{},p=G.ke_hoach;
 let lo=Math.min(...B.map(b=>b[3])),hi=Math.max(...B.map(b=>b[2]));
 const lv=[[as.bien_tren,'#8a5cf6'],[as.bien_duoi,'#8a5cf6']].concat(p?[[p.sl,col('--short')],[p.tp,col('--long')]]:[]);
 for(const [y] of lv){if(y&&y>lo-(hi-lo)*.3&&y<hi+(hi-lo)*.3){lo=Math.min(lo,y);hi=Math.max(hi,y);}}
 const pad=(hi-lo)*.06;lo-=pad;hi+=pad;const L=8,R=W-62,T=8,Bt=Hh-22;const X=i=>L+(i+.5)*(R-L)/B.length,Y=v=>T+(hi-v)/(hi-lo)*(Bt-T);
 ctx.font='11px system-ui';ctx.fillStyle=col('--mut');ctx.strokeStyle=col('--line');ctx.lineWidth=1;
 for(let k=0;k<=4;k++){const v=lo+(hi-lo)*k/4,y=Y(v);ctx.beginPath();ctx.moveTo(L,y);ctx.lineTo(R,y);ctx.stroke();ctx.fillText(px(v),R+4,y+4);}
 const step=Math.ceil(B.length/6);for(let i=0;i<B.length;i+=step){ctx.fillText(vn(B[i][0]).split(' ')[1],X(i)-14,Hh-6);}
 const w=Math.max(1,(R-L)/B.length*.65);
 B.forEach((b,i)=>{const up=b[4]>=b[1];ctx.strokeStyle=ctx.fillStyle=up?col('--long'):col('--short');ctx.beginPath();ctx.moveTo(X(i),Y(b[2]));ctx.lineTo(X(i),Y(b[3]));ctx.stroke();
  const y1=Y(Math.max(b[1],b[4])),y2=Y(Math.min(b[1],b[4]));ctx.fillRect(X(i)-w/2,y1,w,Math.max(1,y2-y1));});
 if(TF===1&&G.ema_1h){const e=G.ema_1h.slice(-B.length);ctx.strokeStyle='#b8860b';ctx.lineWidth=1.5;ctx.beginPath();e.forEach((v,i)=>i?ctx.lineTo(X(i),Y(v)):ctx.moveTo(X(i),Y(v)));ctx.stroke();}
 const hline=(y,c,lab,dash)=>{if(!y||y<lo||y>hi)return;ctx.setLineDash(dash||[5,4]);ctx.strokeStyle=c;ctx.lineWidth=1.2;ctx.beginPath();ctx.moveTo(L,Y(y));ctx.lineTo(R,Y(y));ctx.stroke();ctx.setLineDash([]);
  ctx.fillStyle=c;ctx.fillText(lab,L+4,Y(y)-3);};
 hline(d20.dinh_20n,'#2f5bea','Đỉnh 20 ngày');hline(d20.day_20n,'#2f5bea','Đáy 20 ngày');
 hline(as.bien_tren,'#8a5cf6','Biên trên phiên Á',[2,3]);hline(as.bien_duoi,'#8a5cf6','Biên dưới phiên Á',[2,3]);
 if(p){hline(p.sl,col('--short'),'Cắt lỗ',[]);hline(p.tp,col('--long'),'Chốt lời',[]);hline(p.vao,col('--ink'),'Vào',[1,2]);}
 const last=B[B.length-1][4];ctx.fillStyle=col('--gold');ctx.fillRect(R+1,Y(last)-8,61,16);ctx.fillStyle='#fff';ctx.fillText(px(last),R+4,Y(last)+4);}
function btRow(n,s){if(!s||!s.so_lenh)return `<tr><td>${n}</td><td colspan="4" class="mut">không có lệnh</td></tr>`;
 return `<tr><td>${n}</td><td>${s.so_lenh}</td><td>${s.thang_pct}%</td><td class="${s.tb_R>0?'up':'dn'}">${s.tb_R>0?'+':''}${s.tb_R}R</td><td>${s.t_stat}</td></tr>`;}
function renderSetups(){const st=G.thiet_lap||{},kc=(G.kiem_chung||{}).thiet_lap||{};
 $('#setups').innerHTML=Object.entries(st).map(([k,s])=>{const d=s.dieu_kien||{},b=kc[k]||{};let cond='';
  if(k==='xu_huong_hoi')cond=`<span class="k">Xu hướng D1 / H4</span><span class="v">${trendTxt(d.xu_huong_d1)} / ${trendTxt(d.xu_huong_h4)}</span>
   <span class="k">EMA20 (1h)</span><span class="v num">${px(d.ema20_1h)} (${nb(d.cach_ema20_pct)})</span>
   <span class="k">Kích hoạt khi</span><span class="v small">D1 và H4 cùng hướng, nến 1h chạm EMA20 rồi đóng theo xu hướng</span>`;
  if(k==='pha_dinh_day_20n')cond=`<span class="k">Đỉnh 20 ngày</span><span class="v num">${px(d.dinh_20n)} (${nb(d.cach_dinh_pct)})</span>
   <span class="k">Đáy 20 ngày</span><span class="v num">${px(d.day_20n)} (${nb(d.cach_day_pct)})</span>
   <span class="k">Kích hoạt khi</span><span class="v small">nến 1h đóng trên đỉnh → LONG; dưới đáy → SHORT</span>`;
  if(k==='pha_bien_phien_a')cond=`<span class="k">Biên phiên Á hôm nay</span><span class="v num">${d.bien_da_xong?`${px(d.bien_duoi)} – ${px(d.bien_tren)}`:'đang hình thành (tới 14h VN)'}</span>
   <span class="k">Xu hướng H4</span><span class="v">${trendTxt(d.xu_huong_h4)}</span>
   <span class="k">Trạng thái</span><span class="v small">${d.da_pha_hom_nay?'đã phá biên hôm nay – chờ ngày mai':d.trong_khung_gio?'đang trong giờ chờ phá biên (14–23h VN)':'ngoài giờ (chỉ xét 14–23h VN)'}</span>`;
  if(k==='huong_nghieng')cond=`<span class="k">Điểm hướng</span><span class="v num"><b>${d.diem>0?'+':''}${d.diem}</b>/5 (cần |điểm| ≥ ${d.diem_toi_thieu})</span>
   <span class="k">Kích hoạt khi</span><span class="v small">mỗi ngày làm việc lúc 20h giờ VN theo hướng nghiêng · chỉ ghi nhật ký, không gửi thông báo</span>`;
  const sig=s.tin_hieu;const tg=!s.bat?'<span class="tag off">ĐANG TẮT</span>':sig?`<span class="tag ${sig>0?'L':'S'}">${sig>0?'LONG':'SHORT'} – VỪA KÍCH HOẠT</span>`:'<span class="tag">chờ</span>';
  const rows=(b.bang||[]).filter(([n])=>!/cấu hình đang dùng/.test(n)||(b.bang.length&&0)).map(([n,x])=>btRow(n.replace(SYM+' ',''),x)).join('')||'<tr><td colspan="5" class="mut">chưa có kết quả kiểm chứng – chạy python -m vang.backtest</td></tr>';
  return `<div class="card sec"><h3>${esc(s.ten)} ${tg}</h3><div class="kv">${cond}</div>
  <div class="small mut" style="margin:8px 0 4px">Kiểm chứng (SL ${b.sl_atr_chon??'–'}×ATR, R:R ${b.rr_chon??'–'} – tham số tốt nhất trong 12 tổ hợp trên dữ liệu trong mẫu, nên số trong mẫu bị thổi phồng; hãy nhìn số NGOÀI MẪU · đã tính phí, trượt giá, funding):</div>
  <table><tr><th>Giai đoạn</th><th>Lệnh</th><th>Thắng</th><th>TB/lệnh</th><th>t</th></tr>${rows}</table></div>`;}).join('');}
function renderMacro(){const m=G.vi_mo;if(!m){$('#macro').innerHTML='<h3>Bối cảnh vĩ mô</h3><div class="mut">Chưa tải được dữ liệu FRED.</div>';return;}
 const r=(t,x,unit,inv,hint)=>x?`<span class="k">${t}</span><span class="v num"><b>${(+x.gia_tri).toFixed(unit==='%'?2:1)}${unit==='%'?'%':''}</b> · 5 phiên ${nb(unit==='%'?x.doi_5p:x.doi_5p_pct,2,unit==='%'?'':'%')} · 20 phiên ${nb(unit==='%'?x.doi_20p:x.doi_20p_pct,2,unit==='%'?'':'%')}</span>`:'';
 const ry=m.lai_suat_thuc_10y,u=m.usd_rong,c=m.tuong_quan_60p||{};
 const tgt=SYM==='XAUUSDT'?'vàng':'tài sản rủi ro như coin';const bias=[];if(ry&&ry.doi_20p!=null)bias.push(ry.doi_20p>0?`lãi suất thực <b class="dn">tăng</b> (thường bất lợi cho ${tgt})`:`lãi suất thực <b class="up">giảm</b> (thường có lợi cho ${tgt})`);
 if(u&&u.doi_20p_pct!=null)bias.push(u.doi_20p_pct>0?'USD <b class="dn">mạnh lên</b> (thường bất lợi)':'USD <b class="up">yếu đi</b> (thường có lợi)');
 $('#macro').innerHTML=`<h3>Bối cảnh vĩ mô <span class="tag">FRED · ngày ${esc(ry&&ry.ngay)}</span>${m.du_lieu_cu?'<span class="tag S">dữ liệu cũ</span>':''}</h3>
 <div class="kv">${r('Lãi suất thực 10 năm (TIPS)',ry,'%')}${r('Lợi suất 10 năm',m.loi_suat_10y,'%')}${r('Chỉ số USD rộng',u,'')}${r('Lạm phát kỳ vọng 10 năm',m.lam_phat_ky_vong_10y,'%')}
 <span class="k">Tương quan 60 phiên</span><span class="v num">vàng–lãi suất thực ${c.corr_lai_suat_thuc!=null?(+c.corr_lai_suat_thuc).toFixed(2):'–'} · vàng–USD ${c.corr_usd!=null?(+c.corr_usd).toFixed(2):'–'}</span></div>
 <div class="small" style="margin-top:8px">20 phiên qua: ${bias.join('; ')||'–'}.</div>
 <div class="small mut" style="margin-top:4px">Lưu ý: đây là quan hệ <b>cùng lúc</b>; trong kiểm chứng, xu hướng lãi suất thực <b>không giúp đoán trước</b> giá vàng (với coin cũng chưa được kiểm chứng). Dùng để hiểu bối cảnh, không dùng làm tín hiệu.</div>`;}
function renderPos(){const p=G.vi_the||{},so=p.so_lenh||{},m=G.thi_truong||{};const ls=x=>x?`${(+x.ty_le).toFixed(2)} (${(x.long_pct*100).toFixed(0)}% long)`:'–';
 $('#pos').innerHTML=`<h3>Vị thế & dòng lệnh trên Binance</h3><div class="kv">
 <span class="k">Open interest</span><span class="v num">${p.oi?Math.round(p.oi).toLocaleString('en-US')+' oz':'–'} · ${usd(p.oi_usdt)}</span>
 <span class="k">OI 4h · 24h</span><span class="v num">${nb(p.oi_4h_pct)} · ${nb(p.oi_24h_pct)}</span>
 <span class="k">Funding TB 7 ngày</span><span class="v num">${nb(p.funding_tb_7d!=null?p.funding_tb_7d*100:null,4)} / kỳ</span>
 <span class="k">L/S toàn thị trường</span><span class="v num">${ls(p.ls_toan_thi_truong)}</span>
 <span class="k">L/S top trader (vị thế)</span><span class="v num">${ls(p.ls_top_vi_the)}</span>
 <span class="k">Mua chủ động 4 giờ</span><span class="v num">${p.taker_4h_mua_pct!=null?(+p.taker_4h_mua_pct).toFixed(1)+'%':'–'}</span>
 <span class="k">Sổ lệnh ±0,1% bid/ask</span><span class="v num">${usd(so['bid_0.1'])} / ${usd(so['ask_0.1'])}</span>
 <span class="k">Sổ lệnh ±0,25% bid/ask</span><span class="v num">${usd(so['bid_0.25'])} / ${usd(so['ask_0.25'])}</span></div>
 <div class="small mut" style="margin-top:8px">${SYM==='XAUUSDT'?'Với vàng (11 tháng dữ liệu), các chỉ số này không dự báo được giá':'Chưa kiểm chứng khả năng dự báo với coin này'} – chỉ để biết tâm lý đám đông.</div>`;}
function renderEvents(){const ev=G.su_kien||[];
 $('#events').innerHTML=`<h3>Lịch tin lớn <span class="tag">giờ Việt Nam</span></h3>${ev.length?ev.map(e=>`<div class="ev"><span>${esc(e.ten)}</span><span class="num">${vn(e.t)} · <span class="mut">${until(e.t)}</span></span></div>`).join(''):'<div class="mut">Chưa có</div>'}
 <div class="small mut" style="margin-top:8px">FOMC lấy tự động từ trang của Fed. NFP là <b>ước tính</b> (thứ 6 đầu tháng). CPI và tin khác: thêm vào <code>vi_mo.tin_them</code> trong vang/config.yaml. Phần mềm không mở lệnh mới trong ±3 giờ quanh tin.</div>`;}
function renderRefs(){const r=(G.thi_truong||{}).tham_chieu||{},g=G.gia,gold=SYM==='XAUUSDT';
 const nm={PAXGUSDT:'PAXG (vàng token hóa)',XAUTUSDT:'XAUT (vàng token hóa)',XAGUSDT:'Bạc XAG'};
 const row=s=>{const x=r[s];if(!x)return'';const extra=gold?(s!=='XAGUSDT'?` · lệch ${nb((x.gia/g-1)*100,2)} so với XAU`:''):` · ${BASEA()}/${s.replace('USDT','')} = ${(g/x.gia).toFixed(g/x.gia>=10?2:5)}`;
  return `<span class="k">${nm[s]||s.replace('USDT','')}</span><span class="v num">${pxd(x.gia)} ${nb(x.pct24)}${extra}</span>`;};
 $('#refs').innerHTML=`<h3>So sánh</h3><div class="kv">${Object.keys(r).map(row).join('')}
 ${gold?`<span class="k">Tỷ lệ vàng / bạc</span><span class="v num">${G.ty_le_vang_bac?(+G.ty_le_vang_bac).toFixed(1):'–'}</span>`:''}
 <span class="k">Đỉnh / đáy 30 ngày</span><span class="v num">${px(G.bien_dong.cao_30n)} / ${px(G.bien_dong.thap_30n)}</span></div>
 <div class="small mut" style="margin-top:8px">${gold?'PAXG, XAUT là token vàng giao dịch như coin (cả cuối tuần). XAUUSDT bám giá vàng thế giới và có thanh khoản lớn nhất.':'Tỷ giá so với các coin lớn khác cho biết coin này đang mạnh hay yếu tương đối.'}</div>`;}
function renderJournal(){const j=G.nhat_ky||{},L=j.danh_sach||[],name={xu_huong_hoi:'Xu hướng hồi',pha_dinh_day_20n:'Phá đỉnh/đáy 20n',pha_bien_phien_a:'Phá biên phiên Á',huong_nghieng:'Hướng nghiêng'};
 $('#journal').innerHTML=`<div class="small" style="margin-bottom:8px">Đã đóng: <b>${j.so_da_dong||0}</b> lệnh · tổng <b>${(+j.tong_R||0).toFixed(2)}R</b>${j.tb_R!=null?` · TB ${(+j.tb_R).toFixed(2)}R · thắng ${(+j.thang_pct).toFixed(0)}%`:''}</div>
 ${L.length?`<table><tr><th>Thời điểm (VN)</th><th>Thiết lập</th><th>Hướng</th><th>Vào</th><th>Cắt lỗ</th><th>Chốt lời</th><th>Trạng thái</th><th>Kết quả</th></tr>
 ${L.map(s=>`<tr><td>${vn(s.t+3600e3)}</td><td>${name[s.setup]||s.setup}</td><td><span class="tag ${s.huong>0?'L':'S'}">${s.huong>0?'LONG':'SHORT'}</span></td><td>${px(s.vao)}</td><td>${px(s.sl)}</td><td>${px(s.tp)}</td>
 <td>${esc(s.ly_do_dong||s.trang_thai)}</td><td>${s.R!=null?`<b class="${s.R>0?'up':'dn'}">${s.R>0?'+':''}${(+s.R).toFixed(2)}R</b>`:'–'}</td></tr>`).join('')}</table>`:'<div class="mut">Chưa có tín hiệu nào từ khi bật – tín hiệu mới sẽ tự ghi ở đây.</div>'}`;}
function render(){if(!G||G.error){$('#vd').innerHTML=`<div class="mut">${esc((G&&G.error)||'Chưa có dữ liệu')}</div>`;return;}
 const gold=SYM==='XAUUSDT';$('#ttl').textContent=`${G.ten||SYM} · ${SYM}`;document.title=`${G.ten||SYM} ${SYM} – Binance Scanner`;
 $('#logo').textContent=gold?'Au':BASEA().slice(0,3);$('#kGold').style.display=gold?'':'none';$('#kCrypto').style.display=gold?'none':'';
 $('#kSum').textContent=gold?'Kiến thức giao dịch vàng trên Binance & phương pháp':`Kiến thức giao dịch ${G.ten||SYM} & phương pháp`;
 renderVerdict();renderKpis();renderSetups();renderMacro();renderPos();renderEvents();renderRefs();renderJournal();drawChart();
 $('#sub').textContent=`Cập nhật ${vn(G.time)} (giờ VN) · ${G.trang_thai.so_nen} nến 1h · ${G.trang_thai.loi.length?G.trang_thai.loi.length+' nguồn lỗi':'mọi nguồn OK'}${gold?' · 1 hợp đồng = 1 ounce':''}`;}
async function loadCGOne(){try{const d=await (await fetch('/api/chuyengia')).json();const r=(d.rows||[]).find(x=>x.sym===SYM);const el=$('#cgOne');
 if(!r){el.innerHTML='<h3>🧠 Chuyên gia thường trực</h3><div class="mut">Đang phân tích…</div>';return;}
 const p=r.ke_hoach;const kc=(r.kiem_chung||[]).map(([n,x])=>`${esc(n.replace(SYM+' ',''))}: ${x.so_lenh} lệnh, <b class="${x.tb_R>0?'up':'dn'}">${x.tb_R>0?'+':''}${x.tb_R}R</b>/lệnh`).join(' · ');
 el.innerHTML=`<h3>🧠 Chuyên gia thường trực ${r.sym===d.chon?'<span class="tag on">⭐ LỆNH ƯU TIÊN</span>':''}<span class="tag">${esc(r.trang_thai)}</span><span class="tag">Độ tin cậy: ${esc(r.do_tin_cay||'–')}</span></h3>
 <div style="font-weight:700;font-size:16px;margin:4px 0">${esc(r.ket_luan)}</div>
 ${p?`<div class="ticket num"><div><div class="k">Vào</div><div class="v">${px(p.vao)}</div></div><div><div class="k">Cắt lỗ (${(+p.rui_ro_pct_gia).toFixed(2)}%)</div><div class="v dn">${px(p.sl)}</div></div>
 <div><div class="k">Chốt lời (2R)</div><div class="v up">${px(p.tp)}</div></div><div><div class="k">Khối lượng · đòn bẩy</div><div class="v">${p.kl} ${BASEA()} · x${p.don_bay}</div></div>
 <div class="full">Rủi ro ~${usd(p.rui_ro_usdt)} · lời mục tiêu ~${usd(p.loi_muc_tieu_usdt)} · ký quỹ ~${usd(p.ky_quy_usdt)} · thanh lý ước tính ${px(p.gia_thanh_ly_uoc_tinh)}${p.giam_khoi_luong?' · ⚠ đã giảm khối lượng':''}</div></div>`:''}
 ${(r.ghi_chu||[]).map(x=>`<div class="small mut" style="margin-top:4px">• ${esc(x)}</div>`).join('')}
 ${(r.canh_bao||[]).map(x=>`<div class="block">⚠ ${esc(x)}</div>`).join('')}
 <div class="small mut" style="margin-top:6px">Kiểm chứng quy tắc này với ${esc(r.ten)}: ${kc||'chưa có'}. Điểm xu hướng lớn ${r.diem>0?'+':''}${r.diem}/4.</div>`;}catch(e){}}
async function loadTabs(){try{const L=await (await fetch('/api/taisan')).json();$('#tabs').innerHTML=L.map(a=>`<a class="tab ${a.sym===SYM?'on':''}" href="/vang?s=${a.sym}">${esc(a.ten)}<small>${a.gia?pxd(a.gia):''} ${a.ket_luan?`<b class="${a.ket_luan==='LONG'?'up':'dn'}">${a.ket_luan}</b>`:''}</small></a>`).join('');}catch(e){}}
async function load(){try{const r=await fetch('/api/vang?s='+SYM);G=await r.json();render();}catch(e){}loadTabs();loadCGOne();}
$('#bRun').onclick=async()=>{$('#bRun').disabled=true;$('#bRun').textContent='Đang phân tích…';try{await fetch('/api/vang/run?s='+SYM,{method:'POST'});
 for(let i=0;i<30;i++){await new Promise(r=>setTimeout(r,1500));const s=await (await fetch('/api/vang/status')).json();if(!s.busy)break;}await load();toast('Đã cập nhật');}
 finally{$('#bRun').disabled=false;$('#bRun').textContent='Phân tích ngay';}};
$$('.chip[data-tf]').forEach(c=>c.onclick=()=>{TF=+c.dataset.tf;$$('.chip[data-tf]').forEach(x=>x.classList.toggle('on',x===c));drawChart();});
window.addEventListener('resize',()=>G&&drawChart());
try{const t=localStorage.getItem('th_theme');if(t)document.documentElement.setAttribute('data-theme',t);}catch(e){}
load();setInterval(load,60000);
</script></body></html>"""
