# -*- coding: utf-8 -*-
"""Trang chính: KẾT LUẬN CUỐI CÙNG (gộp Bộ quét chính + 6 tiêu chí + Long/Short) – một bảng, một kết luận cho mỗi coin."""

PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kết luận tổng hợp – Binance Scanner</title>
<link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/icon.png">
<style>
:root{--bg:#f4f6fa;--card:#fff;--ink:#141a26;--mut:#5d6779;--line:#e3e7ef;--soft:#eef1f6;
--long:#0f9d6b;--longbg:#e3f6ee;--short:#d8394b;--shortbg:#fbe6e9;--warn:#b7791f;--warnbg:#fdf3e1;
--pri:#2f5bea;--pribg:#e8eeff;--neu:#8a93a5;--shadow:0 1px 2px rgba(20,26,38,.06),0 4px 14px rgba(20,26,38,.05)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0e121a;--card:#161c27;--ink:#e7ebf3;--mut:#95a0b4;
--line:#252d3b;--soft:#1c2330;--long:#2fcf8f;--longbg:#11302a;--short:#ff6577;--shortbg:#3a1820;--warn:#f0b450;--warnbg:#33281a;
--pri:#7c9bff;--pribg:#1d2747;--neu:#6f7a8e;--shadow:0 1px 2px rgba(0,0,0,.3)}}
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
a{color:var(--pri)}button{font:inherit;color:inherit}
.num{font-variant-numeric:tabular-nums}
.wrap{max-width:1280px;margin:0 auto;padding:0 16px}
/* thanh trên */
header{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.top{display:flex;align-items:center;gap:12px;padding:10px 0;flex-wrap:wrap}
.logo{width:34px;height:34px;border-radius:9px;background:linear-gradient(135deg,var(--pri),#8a5cf6);display:grid;place-items:center;color:#fff;font-weight:800}
.ttl{flex:1;min-width:180px}.ttl b{font-size:16px;display:block}.ttl small{color:var(--mut)}
.btn{border:1px solid var(--line);background:var(--card);border-radius:9px;padding:7px 12px;cursor:pointer;white-space:nowrap}
.btn:hover{border-color:var(--pri)}.btn.pri{background:var(--pri);border-color:var(--pri);color:#fff;font-weight:600}
.btn.on{background:var(--longbg);border-color:var(--long);color:var(--long);font-weight:600}
.btn:disabled{opacity:.55;cursor:wait}
.menu{position:relative}.menu .dd{display:none;position:absolute;right:0;top:calc(100% + 6px);background:var(--card);border:1px solid var(--line);
border-radius:12px;box-shadow:var(--shadow);min-width:240px;padding:6px;z-index:30}
.menu.open .dd{display:block}.dd button,.dd a{display:block;width:100%;text-align:left;border:0;background:none;padding:8px 10px;border-radius:8px;
cursor:pointer;text-decoration:none;color:var(--ink)}.dd button:hover,.dd a:hover{background:var(--soft)}.dd hr{border:0;border-top:1px solid var(--line);margin:4px 0}
.dd .sub{font-size:12px;color:var(--mut);padding:4px 10px 2px;text-transform:uppercase;letter-spacing:.04em}
/* tiến trình */
.prog{display:flex;gap:8px;padding:0 0 10px;flex-wrap:wrap}
.eng{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--mut);background:var(--card);border:1px solid var(--line);border-radius:999px;padding:3px 10px;max-width:100%}
.eng span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dot{width:8px;height:8px;border-radius:50%;background:var(--neu);flex:none}.dot.run{background:var(--pri);animation:pl 1s infinite}.dot.ok{background:var(--long)}.dot.err{background:var(--short)}
@keyframes pl{50%{opacity:.3}}
main{padding:16px 0 40px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}
h2{font-size:15px;margin:22px 0 10px;display:flex;align-items:center;gap:8px}h2 small{font-weight:400;color:var(--mut)}
/* thị trường + đếm */
.hero{display:grid;grid-template-columns:1.3fr 2fr;gap:12px}
.mkt{padding:14px 16px}.mkt .k{font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
.mkt .v{font-size:22px;font-weight:700;margin:2px 0}.mkt .row{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--mut)}
.counts{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.cnt{padding:12px 14px;cursor:pointer;border-left:4px solid var(--neu)}.cnt:hover{border-color:var(--pri)}
.cnt .n{font-size:26px;font-weight:800}.cnt .l{font-size:12px;color:var(--mut)}
.cnt.m{border-left-color:var(--long)}.cnt.k{border-left-color:var(--pri)}.cnt.t{border-left-color:var(--warn)}.cnt.x{border-left-color:var(--short)}
/* thẻ kết luận */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:12px}
.vc{padding:14px 16px;display:flex;flex-direction:column;gap:10px;border-top:4px solid var(--neu)}
.vc.L{border-top-color:var(--long)}.vc.S{border-top-color:var(--short)}
.vh{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.vh .sym{font-size:18px;font-weight:800}
.tag{font-size:12px;font-weight:700;border-radius:6px;padding:2px 8px;white-space:nowrap}
.tag.L{background:var(--longbg);color:var(--long)}.tag.S{background:var(--shortbg);color:var(--short)}
.tag.lv{background:var(--soft);color:var(--ink)}.tag.lv.MẠNH{background:var(--long);color:#fff}.tag.lv.KHÁ{background:var(--pri);color:#fff}
.tag.lv.THEO{background:var(--warnbg);color:var(--warn)}.tag.lv.MÂU{background:var(--shortbg);color:var(--short)}
.px{margin-left:auto;text-align:right}.px b{display:block}.up{color:var(--long)}.dn{color:var(--short)}
.votes{display:flex;gap:6px;flex-wrap:wrap}
.vt{display:flex;align-items:center;gap:5px;font-size:12px;border:1px solid var(--line);border-radius:8px;padding:3px 8px;background:var(--soft)}
.vt i{font-style:normal;font-weight:800}.vt.L i{color:var(--long)}.vt.S i{color:var(--short)}.vt.N i{color:var(--neu)}.vt.X{opacity:.5}
.meter{height:8px;border-radius:5px;background:var(--soft);position:relative;overflow:hidden}
.meter::after{content:"";position:absolute;left:50%;top:0;bottom:0;width:1px;background:var(--line)}
.meter b{position:absolute;top:0;bottom:0;border-radius:5px}
.plan{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;background:var(--soft);border-radius:10px;padding:8px 10px}
.plan div{min-width:0}.plan .k{font-size:11px;color:var(--mut)}.plan .v{font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.plan .full{grid-column:1/-1;font-size:12px;color:var(--mut)}
.why{margin:0;padding-left:18px;font-size:13px;color:var(--mut)}.why li{margin:1px 0}
.risk{font-size:12px;background:var(--warnbg);color:var(--warn);border-radius:8px;padding:5px 9px}
.acts{display:flex;gap:6px;margin-top:auto}.acts .btn{flex:1;padding:6px 8px;font-size:13px}
.empty{padding:26px;text-align:center;color:var(--mut)}
/* bảng */
.tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px}
.chip{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 11px;cursor:pointer;font-size:13px}
.chip.on{background:var(--ink);color:var(--card);border-color:var(--ink)}
input.q{flex:1;min-width:160px;border:1px solid var(--line);background:var(--card);border-radius:9px;padding:7px 11px;color:var(--ink)}
.tw{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;font-size:12px;color:var(--mut);font-weight:600;padding:9px 10px;border-bottom:1px solid var(--line);cursor:pointer;white-space:nowrap;user-select:none}
th.r,td.r{text-align:right}td{padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap}
tbody tr{cursor:pointer}tbody tr:hover{background:var(--soft)}td.rs{white-space:normal;color:var(--mut);font-size:12px;min-width:240px}
.bar{width:90px;display:inline-block;vertical-align:middle}
.mini{display:inline-flex;gap:3px}.mini i{font-style:normal;width:20px;height:20px;border-radius:6px;display:grid;place-items:center;font-size:11px;font-weight:800;background:var(--soft);color:var(--neu)}
.mini i.L{background:var(--longbg);color:var(--long)}.mini i.S{background:var(--shortbg);color:var(--short)}.mini i.X{opacity:.35}
.more{text-align:center;padding:10px}
/* ngăn chi tiết */
.ov{position:fixed;inset:0;background:rgba(10,14,22,.45);z-index:40;display:none}.ov.open{display:block}
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(560px,100%);background:var(--bg);z-index:41;transform:translateX(100%);transition:transform .2s;overflow-y:auto;border-left:1px solid var(--line)}
.drawer.open{transform:none}.dh{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 16px;display:flex;gap:8px;align-items:center;z-index:2}
.db{padding:14px 16px;display:flex;flex-direction:column;gap:12px}.sec{padding:12px 14px}.sec h3{margin:0 0 8px;font-size:14px;display:flex;gap:8px;align-items:center}
.kv{display:grid;grid-template-columns:1fr 1fr;gap:4px 14px;font-size:13px}.kv .k{color:var(--mut)}
.crit{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;font-size:12px}.crit span{border-radius:7px;padding:4px 6px;background:var(--soft);color:var(--mut)}
.crit span.ok{background:var(--longbg);color:var(--long);font-weight:600}
.mods{display:flex;flex-direction:column;gap:5px}.mods .m{display:grid;grid-template-columns:96px 1fr 44px;gap:8px;align-items:center;font-size:12px}
.lnk{display:flex;gap:8px;flex-wrap:wrap}.lnk a{font-size:13px}
details{padding:12px 16px}summary{cursor:pointer;font-weight:600}.meth{font-size:13px;color:var(--mut)}.meth table{font-size:12px;margin:8px 0}
.meth td,.meth th{padding:5px 8px;white-space:normal;cursor:default}
.disc{font-size:12px;color:var(--mut);text-align:center;margin-top:18px}
.cg{padding:14px 16px;margin-bottom:12px;border-left:5px solid #8a5cf6}.cg h3{margin:0 0 4px;font-size:15px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.cg .sum{font-weight:600;margin:4px 0 10px}.cgt{width:100%;border-collapse:collapse;font-size:13px}.cgt td,.cgt th{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
.cgt th{font-size:12px;color:var(--mut);font-weight:600}.cgt tr.pick{background:color-mix(in srgb,#8a5cf6 10%,transparent)}.cgw{overflow-x:auto}
.st{font-size:11px;font-weight:700;border-radius:6px;padding:2px 7px;background:var(--soft);color:var(--mut)}.st.ok{background:var(--longbg);color:var(--long)}.st.wait{background:#efe8ff;color:#6b3fd1}.st.no{background:var(--shortbg);color:var(--short)}
.toast{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);z-index:60;display:flex;flex-direction:column;gap:6px;align-items:center;pointer-events:none}
.toast div{background:var(--ink);color:var(--card);padding:9px 14px;border-radius:10px;font-size:13px;box-shadow:var(--shadow);max-width:92vw;pointer-events:auto}
.stale{background:var(--warnbg);color:var(--warn);border-radius:10px;padding:8px 12px;font-size:13px;margin-bottom:10px;display:none}
@media (max-width:860px){.hero{grid-template-columns:1fr}.counts{grid-template-columns:repeat(2,1fr)}.hide-m{display:none}}
@media (max-width:520px){.grid{grid-template-columns:1fr}.ttl small{display:none}.top .btn{padding:7px 9px}.plan{grid-template-columns:repeat(2,1fr)}}
</style></head><body>
<header><div class="wrap">
 <div class="top">
  <div class="logo">∑</div>
  <div class="ttl"><b>Kết luận tổng hợp</b><small id="sub">Gộp 3 bộ phân tích · Bộ quét chính · 6 tiêu chí · Long/Short</small></div>
  <a class="btn" id="bGold" href="/vang" title="Bảng điều khiển giao dịch vàng XAUUSDT"><b style="color:#b8860b">Au</b> Vàng & coin lớn <span id="goldMini" class="num"></span></a>
  <button class="btn pri" id="bScan">Quét ngay</button>
  <button class="btn" id="bAuto">Tự động</button>
  <div class="menu" id="menu"><button class="btn" id="bMenu" aria-label="Thêm">⚙ Thêm ▾</button>
   <div class="dd">
    <div class="sub">Chi tiết từng bộ</div>
    <a href="/">⚡ Màn hình giao dịch (coin nóng)</a><a href="/coin-nong">🔥 Thống kê coin tăng nóng</a><a href="/vang">Vàng XAUUSDT</a><a href="/vang?s=BTCUSDT">BTC · ETH · BNB · SOL (bảng riêng)</a><a href="/bo-quet">Bộ quét chính (báo cáo đầy đủ)</a><a href="/long-short">Long/Short – 5 module</a><a href="/6-tieu-chi">6 tiêu chí</a>
    <hr><div class="sub">Công cụ</div>
    <button id="mReview">Kiểm chứng tín hiệu cũ</button><a href="/review">Xem trang kiểm chứng</a>
    <a href="/cau-hinh">Cấu hình</a><a href="/khoa-api">Thông báo (Telegram, lịch)</a>
    <button id="mWidget" class="dsk">Bảng tín hiệu nổi</button><button id="mBoot" class="win" style="display:none">Khởi động cùng Windows</button>
    <button id="mUnl" class="dsk">Lịch mở khóa token</button><button id="mDir" class="dsk">Thư mục kết quả</button>
    <button id="mTheme">Giao diện: tự động</button>
    <hr><button id="mQuit">Thoát phần mềm</button>
   </div></div>
 </div>
 <div class="prog" id="prog"></div>
</div></header>
<main class="wrap">
 <div class="stale" id="stale"></div>
 <section class="card cg" id="cnPanel" style="display:none"></section>
 <section class="card cg" id="cgPanel"><h3>🧠 Chuyên gia thường trực</h3><div class="sum">Đang phân tích…</div></section>
 <section class="hero">
  <div class="card mkt" id="mkt"><div class="k">Bối cảnh thị trường · BTC</div><div class="v">–</div><div class="row">Chưa có dữ liệu – bấm “Quét ngay”.</div></div>
  <div class="counts" id="counts"></div>
 </section>
 <h2>Kết luận cuối cùng <small id="h2s">coin có ít nhất 2/3 bộ cùng hướng, không bộ nào ngược</small></h2>
 <div class="grid" id="cards"></div>
 <h2>Toàn bộ coin <small id="tcount"></small></h2>
 <div class="tools">
  <span class="chip" data-f="ALL">Tất cả</span><span class="chip on" data-f="ACT">Có tín hiệu</span><span class="chip" data-f="MẠNH">Mạnh</span>
  <span class="chip" data-f="KHÁ">Khá</span><span class="chip" data-f="THEO DÕI">Theo dõi</span><span class="chip" data-f="MÂU THUẪN">Mâu thuẫn</span>
  <span class="chip" data-s="1">Long</span><span class="chip" data-s="-1">Short</span>
  <input class="q" id="q" placeholder="Tìm coin… (vd: SOL)">
 </div>
 <div class="card tw"><table><thead><tr>
  <th data-k="sym">Coin</th><th class="r" data-k="gia">Giá</th><th class="r" data-k="pct24">24h</th><th data-k="huong">Kết luận</th>
  <th data-k="bac">Mức</th><th data-k="diem">Điểm tổng hợp</th><th title="Bộ quét chính · 6 tiêu chí · Long/Short">Phiếu 3 bộ</th><th class="hide-m">Lý do chính</th>
 </tr></thead><tbody id="tb"></tbody></table><div class="more" id="more"></div></div>
 <details class="card" style="margin-top:22px"><summary>Phương pháp – kết luận được tạo ra như thế nào?</summary><div class="meth">
  <p>Mỗi bộ phân tích bỏ <b>một phiếu</b> độc lập cho mỗi coin, theo đúng luật của chính nó:</p>
  <table><tr><th>Bộ</th><th>Bỏ phiếu LONG/SHORT khi</th><th>Độ mạnh phiếu</th><th>Kiểm chứng lịch sử</th></tr>
  <tr><td><b>Bộ quét chính</b></td><td>Coin trong danh sách SẮP TĂNG / SUY YẾU với nhãn MẠNH hoặc CÂN NHẮC, không cờ đỏ, hướng kỹ thuật không ngược</td><td>điểm /100 (+0.15 nếu đã xác nhận)</td><td>xem trang Kiểm chứng</td></tr>
  <tr><td><b>6 tiêu chí</b></td><td>Một chiều đạt ≥ 4/6, trạng thái CÓ THỂ VÀO và hơn hẳn chiều kia</td><td>điểm /6</td><td>6 tháng, 120 coin: xấp xỉ hòa vốn</td></tr>
  <tr><td><b>Long/Short (5 module)</b></td><td>Tổng điểm vượt ±25, ≥ 3 module đồng thuận, không bị phủ quyết</td><td>|tổng| /50 (+ nếu có thiết lập chờ / tín hiệu kích hoạt)</td><td>263 tín hiệu, +0.25R/lệnh ngoài mẫu – khoảng tin cậy còn chạm 0</td></tr></table>
  <p><b>Mức kết luận:</b> MẠNH = 3/3 bộ cùng hướng · KHÁ = 2/3 · THEO DÕI = 1 bộ (hoặc bị rủi ro chung giới hạn) · MÂU THUẪN = có phiếu hai hướng → đứng ngoài · ĐỨNG NGOÀI = không phiếu nào.</p>
  <p><b>Rủi ro chung</b> (hạ tối đa về THEO DÕI): BTC chặn hướng altcoin, còn dưới 2 giờ tới tin vĩ mô, biến động cực đoan, cờ đỏ của bộ quét chính.</p>
  <p><b>Điểm tổng hợp</b> (−100…+100) = tổng có dấu độ mạnh các phiếu chia 3 – chỉ để xếp hạng, <b>không phải xác suất thắng</b>.</p>
  <p><b>Phương án lệnh</b> lấy từ bộ có phiếu cùng hướng, ưu tiên Long/Short (điểm sai + mục tiêu theo cấu trúc) → 6 tiêu chí → Bộ quét chính.</p>
  <p><b>Dữ liệu thị trường</b> (ngăn chi tiết): bộ thu thập chạy nền – quét nhanh mọi cặp mỗi 5 phút; mỗi 15 phút lấy chi tiết (nến, OI, funding, long/short, taker, sổ lệnh) cho top 30 theo biến động + volume, BTC/ETH và các coin đang có kết luận; nghe thanh lý liên tục. Chỉ để tham khảo thêm – <b>không tham gia bỏ phiếu</b>.</p>
  <p><b>Trung thực:</b> từng bộ đã được kiểm chứng riêng; <b>kết luận gộp chưa được backtest</b>. Hãy coi MẠNH/KHÁ là danh sách ưu tiên để tự kiểm tra biểu đồ, không phải lệnh tự động.</p>
 </div></details>
 <div class="disc">Phần mềm chỉ đọc dữ liệu công khai của Binance – không đặt lệnh, không dùng API key.<br><b>Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</b></div>
</main>
<div class="ov" id="ov"></div><aside class="drawer" id="dr" aria-hidden="true"></aside>
<div class="toast" id="toast"></div>
<script>
const $=q=>document.querySelector(q), $$=q=>[...document.querySelectorAll(q)];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const REG={xu_huong_tang:'Xu hướng tăng',xu_huong_giam:'Xu hướng giảm',di_ngang:'Đi ngang',cuc_doan:'Biến động cực đoan',khong_ro:'Chưa rõ'};
const ENG=[['chinh','Bộ quét chính','Q'],['q6','6 tiêu chí','6'],['ls','Long/Short','L']];
let TM=null, D=null, ST={}, F={lv:'ACT',side:0,q:'',k:'bac',dir:-1,lim:60}, lastAlert=null, busyPrev=false;
function px(v){if(v==null||isNaN(v))return'–';v=+v;const a=Math.abs(v);const d=a>=1000?2:a>=100?3:a>=1?4:a>=0.01?5:7;return v.toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:Math.min(d,2)});}
function pc(v,s=true){if(v==null||isNaN(v))return'–';return (s&&v>0?'+':'')+(+v).toFixed(2)+'%';}
function tm(ms){if(!ms)return'–';const d=new Date(ms<1e12?ms*1000:ms);return d.toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'})+' '+d.toLocaleDateString('vi-VN',{day:'2-digit',month:'2-digit'});}
function ago(ms){if(!ms)return'chưa quét';ms=ms<1e12?ms*1000:ms;const m=Math.round((Date.now()-ms)/60000);return m<1?'vừa xong':m<60?m+' phút trước':Math.round(m/60)+' giờ trước';}
function toast(h,ms=3500){const t=document.createElement('div');t.innerHTML=h;$('#toast').appendChild(t);setTimeout(()=>t.remove(),ms);}
async function post(u,b={}){try{const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});return await r.json();}catch(e){toast('Không kết nối được phần mềm');return null;}}
const side=d=>d>0?'L':d<0?'S':'N', sideTxt=d=>d>0?'LONG':d<0?'SHORT':'ĐỨNG NGOÀI';
const lvCls=m=>m.split(' ')[0];
function meter(v){v=Math.max(-100,Math.min(100,+v||0));const w=Math.abs(v)/2;const c=v>=0?'var(--long)':'var(--short)';
 return `<div class="meter" title="Điểm tổng hợp ${v}"><b style="${v>=0?'left:50%':'right:50%'};width:${w}%;background:${c}"></b></div>`;}
function voteOf(r,k){const v=r.phieu&&r.phieu[k];if(!v)return{c:'X',t:'chưa phân tích coin này'};
 const c=v.phieu>0?'L':v.phieu<0?'S':'N';
 let t=v.phieu>0?'LONG':v.phieu<0?'SHORT':'không bỏ phiếu';
 if(k==='chinh')t+=` · ${v.nhan||''} (${v.danh_sach}, ${v.diem??'–'}/100)`;
 if(k==='q6')t+=` · ${v.huong} ${v.diem}/6 · ${v.trang_thai||''}`;
 if(k==='ls')t+=` · tổng ${v.tong} · ${v.ket_luan}`+(v.trang_thai?` · ${v.trang_thai}`:'');
 return{c,t};}
function mini(r){return '<span class="mini">'+ENG.map(([k,n,a])=>{const o=voteOf(r,k);return `<i class="${o.c}" title="${esc(n+': '+o.t)}">${o.c==='L'?'▲':o.c==='S'?'▼':o.c==='X'?'·':'–'}</i>`;}).join('')+'</span>';}
function chips(r){return '<div class="votes">'+ENG.map(([k,n])=>{const o=voteOf(r,k);return `<span class="vt ${o.c}" title="${esc(o.t)}"><i>${o.c==='L'?'▲':o.c==='S'?'▼':o.c==='X'?'·':'–'}</i>${n}</span>`;}).join('')+'</div>';}
function planBox(p,full){if(!p)return'<div class="plan"><div class="full">Chưa có phương án lệnh cho chiều này.</div></div>';
 const z=p.vung&&p.vung[0]!=null?`${px(Math.min(p.vung[0],p.vung[1]))} – ${px(Math.max(p.vung[0],p.vung[1]))}`:px(p.vao);
 let h=`<div class="plan num"><div><div class="k">Vùng vào</div><div class="v" title="${z}">${z}</div></div>
 <div><div class="k">Cắt lỗ${p.sl_pct!=null?' ('+(+p.sl_pct).toFixed(1)+'%)':''}</div><div class="v dn">${px(p.sl)}</div></div>
 <div><div class="k">Mục tiêu</div><div class="v up">${px(p.tp1)}${p.tp2&&p.tp2!==p.tp1?' / '+px(p.tp2):''}</div></div>`;
 if(full){h+=`<div><div class="k">R:R</div><div class="v">${p.rr!=null?(+p.rr).toFixed(2):'–'}</div></div>
 <div><div class="k">Đòn bẩy · ký quỹ</div><div class="v">${p.don_bay?'x'+p.don_bay:'–'} · ${p.ky_quy!=null?(+p.ky_quy).toFixed(1)+' USDT':'–'}</div></div>
 <div><div class="k">Khối lượng</div><div class="v">${p.kl_usdt!=null?(+p.kl_usdt).toFixed(1)+' USDT':'–'}</div></div>`;
 if(p.diem_sai!=null)h+=`<div class="full">Điểm sai (luận điểm hỏng): <b>${px(p.diem_sai)}</b>${p.rui_ro_usdt!=null?' · rủi ro '+(+p.rui_ro_usdt).toFixed(1)+' USDT':''}</div>`;}
 h+=`<div class="full">Nguồn phương án: <b>${esc(p.nguon)}</b> · ${esc(p.quan_ly||'')}</div></div>`;return h;}
function ticket(r){const p=r.ke_hoach||{};const z=p.vung?`${px(Math.min(p.vung[0],p.vung[1]))} – ${px(Math.max(p.vung[0],p.vung[1]))}`:px(p.vao);
 return `${r.sym} ${sideTxt(r.huong)} – KẾT LUẬN ${r.muc} (${r.so_phieu}/3 bộ đồng ý, điểm ${r.diem})
Vùng vào: ${z}
Cắt lỗ: ${px(p.sl)}${p.sl_pct!=null?' ('+(+p.sl_pct).toFixed(1)+'%)':''}
Mục tiêu: ${px(p.tp1)}${p.tp2&&p.tp2!==p.tp1?' / '+px(p.tp2):''}${p.rr!=null?' · R:R '+(+p.rr).toFixed(2):''}
${p.don_bay?'Đòn bẩy x'+p.don_bay+' · ':''}${p.kl_usdt!=null?'Khối lượng '+(+p.kl_usdt).toFixed(1)+' USDT':''}
Quản lý: ${p.quan_ly||''}
Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.`;}
async function copyT(sym){const r=D.rows.find(x=>x.sym===sym);if(!r)return;const t=ticket(r);
 try{await navigator.clipboard.writeText(t);toast('Đã sao chép phiếu lệnh '+esc(sym));}catch(e){prompt('Sao chép phiếu lệnh:',t);}}
function card(r){const s=side(r.huong);
 return `<div class="card vc ${s}"><div class="vh"><span class="sym">${esc(r.sym.replace('USDT',''))}</span>
 <span class="tag ${s}">${sideTxt(r.huong)}</span><span class="tag lv ${lvCls(r.muc)}">${r.muc} · ${r.so_phieu}/3</span>
 <div class="px num"><b>${px(r.gia)}</b><span class="${r.pct24>0?'up':r.pct24<0?'dn':''}">${pc(r.pct24)}</span></div></div>
 ${chips(r)}
 <div><div style="display:flex;justify-content:space-between;font-size:12px;color:var(--mut)"><span>Điểm tổng hợp</span><b class="num">${r.diem>0?'+':''}${r.diem}</b></div>${meter(r.diem)}</div>
 ${planBox(r.ke_hoach,false)}
 ${r.ly_do&&r.ly_do.length?'<ul class="why">'+r.ly_do.slice(0,3).map(x=>`<li>${esc(x)}</li>`).join('')+'</ul>':''}
 ${r.rui_ro&&r.rui_ro.length?`<div class="risk">⚠ ${r.rui_ro.map(esc).join(' · ')}</div>`:''}
 <div class="acts"><button class="btn" onclick="copyT('${r.sym}')">Sao chép phiếu lệnh</button><button class="btn pri" onclick="openD('${r.sym}')">Chi tiết</button></div></div>`;}
function usd(v){if(v==null||isNaN(v))return'–';v=+v;const a=Math.abs(v);return (v<0?'−':'')+(a>=1e12?(a/1e12).toFixed(2)+' nghìn tỷ':a>=1e9?(a/1e9).toFixed(2)+' tỷ':a>=1e6?(a/1e6).toFixed(2)+' tr':a>=1e3?(a/1e3).toFixed(1)+' K':a.toFixed(0))+' $';}
const nb=(v,d=2,suf='%')=>v==null||isNaN(v)?'–':`<span class="${v>0?'up':v<0?'dn':''}">${v>0?'+':''}${(+v).toFixed(d)}${suf}</span>`;
function renderMkt2(){const el=$('#mkt2');if(!el)return;const t=TM&&TM.thi_truong;if(!t){el.innerHTML='';return;}
 const g=k=>t[k]&&t[k].gia_tri;const fg=g('fear_greed');
 const fgl=fg==null?'':fg<25?'sợ hãi cực độ':fg<45?'sợ hãi':fg<=55?'trung lập':fg<=75?'tham lam':'tham lam cực độ';
 el.innerHTML=`<span title="Fear &amp; Greed (alternative.me)">Fear &amp; Greed: <b>${fg??'–'}</b> ${fgl}</span><span>BTC.D: <b>${g('btc_dominance')!=null?(+g('btc_dominance')).toFixed(1)+'%':'–'}</b></span>
 <span>Vốn hóa: <b>${usd(g('total_mcap_usd'))}</b> ${nb(g('mcap_change_24h_pct'))}</span>`;}
function secTD(d){if(!d||d.error)return `<h3>Dữ liệu thị trường</h3><div style="color:var(--mut);font-size:13px">${esc((d&&d.error)||'Chưa có dữ liệu')}</div>`;
 const g=d.gia,o=d.oi,f=d.funding,c=d.cvd||{},r=d.ty_le_long_short||{},sl=d.so_lenh,l=d.thanh_ly||{},p=d.co_pump||{};
 const rr=x=>x?`${(+x.ty_le).toFixed(2)} <span style="color:var(--mut)">(${(x.long_pct*100).toFixed(0)}% long)</span>`:'–';
 const dd=x=>x?`${nb(x.cach_dinh_pct,1)} / ${nb(x.cach_day_pct,1)}`:'–';
 const liq=x=>x?`<span class="dn">L ${usd(x.long_usd)}</span> · <span class="up">S ${usd(x.short_usd)}</span>${x.do_phu_pct!=null&&x.do_phu_pct<95?` <span style="color:var(--mut)">(phủ ${x.do_phu_pct.toFixed(0)}%)</span>`:''}`:'–';
 return `<h3>Dữ liệu thị trường ${p.pump?'<span class="tag S">CỜ PUMP</span>':''}${d.co_chi_tiet?'':'<span class="tag lv" title="Coin chưa nằm trong nhóm lấy dữ liệu chi tiết – sẽ có ở lượt sau">đang bổ sung</span>'}</h3>
 <div class="kv">
 <span class="k">Giá 1h · 4h · 24h · 7d</span><span class="num">${nb(g.thay_doi_pct['1h'])} · ${nb(g.thay_doi_pct['4h'])} · ${nb(g.thay_doi_pct['24h'])} · ${nb(g.thay_doi_pct['7d'],1)}</span>
 <span class="k">Cách đỉnh / đáy 7d</span><span class="num">${dd(g.dinh_day['7d'])}</span>
 <span class="k">Cách đỉnh / đáy 30d</span><span class="num">${dd(g.dinh_day['30d'])}</span>
 <span class="k">Basis (mark/index)</span><span class="num">${nb(g.basis_pct,3)}</span>
 <span class="k">OI · giá trị</span><span class="num">${usd(o.gia_tri_usdt)}</span>
 <span class="k">OI 1h · 4h · 24h</span><span class="num">${nb(o.thay_doi_pct['1h'])} · ${nb(o.thay_doi_pct['4h'])} · ${nb(o.thay_doi_pct['24h'])}</span>
 <span class="k">OI / volume 24h</span><span class="num">${o.oi_tren_volume_24h!=null?(+o.oi_tren_volume_24h).toFixed(2):'–'}</span>
 <span class="k">Funding (kỳ ${f.ky_gio}h)</span><span class="num">${nb(f.hien_tai!=null?f.hien_tai*100:null,4)} · TB 7d ${nb(f.tb_7d!=null?f.tb_7d*100:null,4)}</span>
 <span class="k">Funding quy năm</span><span class="num">${nb(f.quy_nam_pct,1)}</span>
 <span class="k">Volume 24h · đột biến</span><span class="num">${usd(d.volume.usdt_24h)} · ×${d.volume.he_so_dot_bien!=null?(+d.volume.he_so_dot_bien).toFixed(2):'–'}</span>
 <span class="k">CVD 1h · 4h (% vol)</span><span class="num">${nb(c['1h']&&c['1h'].pct_volume,1)} · ${nb(c['4h']&&c['4h'].pct_volume,1)}</span>
 <span class="k">L/S top tài khoản</span><span class="num">${rr(r.top_tai_khoan)}</span>
 <span class="k">L/S top vị thế</span><span class="num">${rr(r.top_vi_the)}</span>
 <span class="k">L/S toàn thị trường</span><span class="num">${rr(r.toan_thi_truong)}</span>
 <span class="k">Sổ lệnh bid / ask ±1%</span><span class="num">${sl?`${usd(sl.bid_1)} / ${usd(sl.ask_1)}${sl.du_1pct?'':' <span style="color:var(--mut)">(chỉ phủ ±'+Math.min(sl.phu_bid_pct,sl.phu_ask_pct).toFixed(2)+'%)</span>'}`:'–'}</span>
 <span class="k">Thanh lý 1h</span><span class="num">${liq(l['1h'])}</span>
 <span class="k">Thanh lý 24h</span><span class="num">${liq(l['24h'])}</span>
 </div>
 ${p.pump?'<div class="risk" style="margin-top:8px">Cờ pump: tăng mạnh + OI tăng + funding dương cao – rủi ro đảo chiều/thanh lý dây chuyền.</div>':''}
 ${d.canh_bao&&d.canh_bao.length?`<div style="font-size:12px;color:var(--mut);margin-top:8px">ⓘ ${d.canh_bao.map(esc).join(' · ')}</div>`:''}
 <div style="font-size:12px;color:var(--mut);margin-top:4px">Cập nhật: ${esc(d.cap_nhat_vn.chi_tiet||d.cap_nhat_vn.ticker||'–')} · L = long bị thanh lý, S = short bị thanh lý (ước tính thấp)</div>`;}
async function loadTD(sym){const el=$('#tdSec');if(!el)return;try{const d=await (await fetch('/api/thitruong/coin?s='+encodeURIComponent(sym))).json();
 if($('#tdSec')&&$('#tdSec').dataset.sym===sym)$('#tdSec').innerHTML=secTD(d);}catch(e){el.innerHTML=secTD({error:'Không đọc được dữ liệu'});}}
function renderTop(){const o=D||{rows:[],dem:{}};const dm=o.dem||{};
 const C=[['MẠNH','m','3/3 bộ đồng ý'],['KHÁ','k','2/3 bộ đồng ý'],['THEO DÕI','t','1 bộ / có rủi ro'],['MÂU THUẪN','x','các bộ trái chiều']];
 $('#counts').innerHTML=C.map(([m,c,l])=>`<div class="card cnt ${c}" data-lv="${m}"><div class="n num">${dm[m]||0}</div><div class="l"><b>${m}</b> · ${l}</div></div>`).join('');
 $$('#counts .cnt').forEach(e=>e.onclick=()=>{F.lv=e.dataset.lv;syncChips();renderTable();$('#q').scrollIntoView({behavior:'smooth',block:'center'});});
 const b=o.btc;
 if(b){const m=(b.modules||{}).btc||{};const t=(b.ticker||{});
  const reg=REG[b.che_do]||b.che_do||'–';
  const bs=m.diem??0;const lab=bs<=-50?'<span class="dn">chặn LONG altcoin</span>':bs>=50?'<span class="up">chặn SHORT altcoin</span>':'trung tính với altcoin';
  $('#mkt').innerHTML=`<div class="k">Bối cảnh thị trường · BTC</div><div class="v num">${px(t.price||b.gia)} <span style="font-size:14px" class="${t.pct24>0?'up':'dn'}">${pc(t.pct24)}</span></div>
  <div class="row"><span>Chế độ: <b>${esc(reg)}</b></span><span>Điểm BTC: <b class="${bs>0?'up':bs<0?'dn':''}">${bs>0?'+':''}${bs}</b> → ${lab}</span></div>
  <div class="row" style="margin-top:4px">${(m.ly_do||[]).slice(0,3).map(esc).join(' · ')}</div><div class="row" id="mkt2" style="margin-top:6px"></div>`;}
 else $('#mkt').insertAdjacentHTML('beforeend','<div class="row" id="mkt2" style="margin-top:6px"></div>');
 renderMkt2();
 const cards=o.rows.filter(r=>r.muc==='MẠNH'||r.muc==='KHÁ');
 $('#cards').innerHTML=cards.length?cards.map(card).join(''):`<div class="card empty" style="grid-column:1/-1">${o.rows.length?
  'Hiện <b>chưa có coin nào</b> được ít nhất 2/3 bộ đồng ý cùng hướng → <b>đứng ngoài là quyết định đúng</b>.<br>Các coin chỉ 1 bộ ủng hộ nằm trong bảng bên dưới (mức THEO DÕI).':
  'Chưa có kết quả. Bấm <b>Quét ngay</b> – cả 3 bộ sẽ chạy (khoảng 1–3 phút).'}</div>`;}
function rowsF(){if(!D)return[];let a=D.rows;
 if(F.lv==='ACT')a=a.filter(r=>r.muc!=='ĐỨNG NGOÀI');else if(F.lv!=='ALL')a=a.filter(r=>r.muc===F.lv);
 if(F.side)a=a.filter(r=>r.huong===F.side);
 if(F.q){const q=F.q.toUpperCase();a=a.filter(r=>r.sym.includes(q));}
 const k=F.k,d=F.dir;a=[...a].sort((x,y)=>{let u=x[k],v=y[k];if(k==='diem'){u=Math.abs(u);v=Math.abs(v);}
  if(k==='bac'&&u===v){return Math.abs(y.diem)-Math.abs(x.diem);}
  if(u==null)return 1;if(v==null)return -1;return (u>v?1:u<v?-1:0)*d;});return a;}
function renderTable(){const a=rowsF();$('#tcount').textContent=D?`${a.length} / ${D.rows.length} coin đã phân tích`:'';
 $('#tb').innerHTML=a.slice(0,F.lim).map(r=>{const s=side(r.huong);return `<tr onclick="openD('${r.sym}')">
 <td><b>${esc(r.sym.replace('USDT',''))}</b></td><td class="r num">${px(r.gia)}</td><td class="r num ${r.pct24>0?'up':r.pct24<0?'dn':''}">${pc(r.pct24)}</td>
 <td>${r.huong?`<span class="tag ${s}">${sideTxt(r.huong)}</span>`:'<span style="color:var(--mut)">Đứng ngoài</span>'}</td>
 <td><span class="tag lv ${lvCls(r.muc)}">${r.muc}</span></td>
 <td><span class="bar">${meter(r.diem)}</span> <span class="num" style="font-size:12px">${r.diem>0?'+':''}${r.diem}</span></td>
 <td>${mini(r)}</td><td class="rs hide-m">${esc((r.rui_ro&&r.rui_ro.length?'⚠ '+r.rui_ro[0]+' · ':'')+(r.ly_do||[]).slice(0,2).join(' · '))}</td></tr>`;}).join('')
 ||`<tr><td colspan="8" class="empty">Không có coin nào khớp bộ lọc.</td></tr>`;
 $('#more').innerHTML=a.length>F.lim?`<button class="btn" id="bMore">Xem thêm ${Math.min(100,a.length-F.lim)} coin</button>`:'';
 if($('#bMore'))$('#bMore').onclick=()=>{F.lim+=100;renderTable();};}
function syncChips(){$$('.chip[data-f]').forEach(c=>c.classList.toggle('on',c.dataset.f===F.lv));$$('.chip[data-s]').forEach(c=>c.classList.toggle('on',+c.dataset.s===F.side));}
// ---- ngăn chi tiết
function secMain(v){if(!v)return'<div class="card sec"><h3>Bộ quét chính</h3><div style="color:var(--mut);font-size:13px">Coin này không nằm trong danh sách SẮP TĂNG / SUY YẾU của lượt quét gần nhất.</div></div>';
 const c=v.phieu>0?'L':v.phieu<0?'S':'N';
 return `<div class="card sec"><h3>Bộ quét chính <span class="tag ${c}">${v.phieu>0?'LONG':v.phieu<0?'SHORT':'không bỏ phiếu'}</span></h3>
 <div class="kv"><span class="k">Danh sách</span><span>${esc(v.danh_sach)}</span><span class="k">Nhãn</span><span>${esc(v.nhan)}</span>
 <span class="k">Điểm</span><span class="num">${v.diem??'–'}/100</span><span class="k">Hướng kỹ thuật</span><span class="num">${v.huong_ky_thuat??'–'}</span>
 <span class="k">Đã xác nhận</span><span>${v.xac_nhan?'Có':'Chưa'}</span><span class="k">Cờ đỏ</span><span>${v.co_do?'<b class="dn">Có</b>':'Không'}</span></div>
 ${v.ly_do&&v.ly_do.length?'<ul class="why" style="margin-top:6px">'+v.ly_do.map(x=>`<li>${esc(x)}</li>`).join('')+'</ul>':''}</div>`;}
function secQ6(v){if(!v)return'<div class="card sec"><h3>6 tiêu chí</h3><div style="color:var(--mut);font-size:13px">Coin này không đạt điểm tối thiểu để vào danh sách của lượt quét gần nhất.</div></div>';
 const n=['Xu hướng 1d/4h','Sát hỗ trợ/kháng cự','OI xác nhận','Funding thuận','Phá cấu trúc / phân kỳ 1h','R:R ≥ 2'];
 const c=v.phieu>0?'L':v.phieu<0?'S':'N';
 return `<div class="card sec"><h3>6 tiêu chí <span class="tag ${c}">${v.phieu?(v.phieu>0?'LONG':'SHORT'):'không bỏ phiếu'}</span></h3>
 <div class="kv" style="margin-bottom:8px"><span class="k">Chiều tốt nhất</span><span>${esc(v.huong)} · <b>${v.diem}/6</b></span><span class="k">Trạng thái</span><span>${esc(v.trang_thai||'–')}</span></div>
 <div class="crit">${n.map((x,i)=>`<span class="${v.tieu_chi[i]?'ok':''}">${v.tieu_chi[i]?'✓':'✗'} ${x}</span>`).join('')}</div>
 ${v.canh_bao&&v.canh_bao.length?`<div class="risk" style="margin-top:8px">${v.canh_bao.map(esc).join(' · ')}</div>`:''}</div>`;}
function secLS(v){if(!v)return'<div class="card sec"><h3>Long/Short (5 module)</h3><div style="color:var(--mut);font-size:13px">Coin này không thuộc nhóm thanh khoản được bộ Long/Short phân tích.</div></div>';
 const name={btc:'Bối cảnh BTC',wyckoff:'Wyckoff',phai_sinh:'Phái sinh',order_flow:'Order flow',coin_nong:'Coin nóng'};
 const c=v.phieu>0?'L':v.phieu<0?'S':'N';
 const mods=Object.keys(name).map(m=>{const s=(v.modules||{})[m];if(s==null)return'';const w=Math.min(50,Math.abs(s)/2);
  return `<div class="m"><span>${name[m]}</span><div class="meter"><b style="${s>=0?'left:50%':'right:50%'};width:${w}%;background:${s>=0?'var(--long)':'var(--short)'}"></b></div><span class="num" style="text-align:right">${s>0?'+':''}${s}</span></div>`;}).join('');
 const why=Object.keys(name).flatMap(m=>((v.ly_do||{})[m]||[]).slice(0,2)).slice(0,6);
 return `<div class="card sec"><h3>Long/Short (5 module) <span class="tag ${c}">${esc(v.ket_luan)}</span>${v.trang_thai?`<span class="tag lv">${esc(v.trang_thai)}${v.hang?' · hạng '+esc(v.hang):''}</span>`:''}</h3>
 <div class="kv" style="margin-bottom:8px"><span class="k">Tổng điểm</span><span class="num"><b>${v.tong>0?'+':''}${v.tong}</b> (ngưỡng ±25)</span><span class="k">Chế độ thị trường</span><span>${esc(REG[v.che_do]||v.che_do||'–')}</span></div>
 <div class="mods">${mods}</div>
 ${why.length?'<ul class="why" style="margin-top:8px">'+why.map(x=>`<li>${esc(x)}</li>`).join('')+'</ul>':''}
 ${v.phu_quyet&&v.phu_quyet.length?`<div class="risk" style="margin-top:8px">Phủ quyết: ${v.phu_quyet.map(esc).join(' · ')}</div>`:''}
 ${v.phan_bien&&v.phan_bien.length?`<div style="font-size:12px;color:var(--mut);margin-top:6px">Phản biện: ${v.phan_bien.map(esc).join(' · ')}</div>`:''}</div>`;}
function openD(sym){if(!D)return;const r=D.rows.find(x=>x.sym===sym);if(!r){toast('Không có '+esc(sym)+' trong kết quả gần nhất');return;}
 const s=side(r.huong),P=r.phieu||{};
 $('#dr').innerHTML=`<div class="dh"><b style="font-size:18px">${esc(r.sym)}</b><span class="tag ${s}">${sideTxt(r.huong)}</span>
 <span class="tag lv ${lvCls(r.muc)}">${r.muc}</span><span style="flex:1"></span><button class="btn" onclick="closeD()" aria-label="Đóng">✕</button></div>
 <div class="db"><div class="card sec"><h3>Kết luận cuối cùng</h3>
 <div class="kv" style="margin-bottom:8px"><span class="k">Giá · 24h</span><span class="num">${px(r.gia)} · <span class="${r.pct24>0?'up':'dn'}">${pc(r.pct24)}</span></span>
 <span class="k">Đồng thuận</span><span><b>${r.so_phieu}/3</b> bộ cùng hướng (${r.so_bo} bộ đã phân tích)</span>
 <span class="k">Điểm tổng hợp</span><span class="num"><b>${r.diem>0?'+':''}${r.diem}</b> / ±100</span></div>${meter(r.diem)}
 <div style="margin-top:10px">${chips(r)}</div>
 ${r.rui_ro&&r.rui_ro.length?`<div class="risk" style="margin-top:8px">⚠ Rủi ro chung (giới hạn ở THEO DÕI): ${r.rui_ro.map(esc).join(' · ')}</div>`:''}
 ${r.muc==='MÂU THUẪN'?'<div class="risk" style="margin-top:8px">Các bộ cho tín hiệu trái chiều → đứng ngoài, chờ thống nhất.</div>':''}
 ${r.huong?`<div style="margin-top:10px">${planBox(r.ke_hoach,true)}</div>`:''}
 ${r.ly_do&&r.ly_do.length?'<ul class="why" style="margin-top:8px">'+r.ly_do.map(x=>`<li>${esc(x)}</li>`).join('')+'</ul>':''}
 ${r.huong&&r.ke_hoach?`<div class="acts" style="margin-top:10px"><button class="btn pri" onclick="copyT('${r.sym}')">Sao chép phiếu lệnh</button></div>`:''}</div>
 <div class="card sec" id="tdSec" data-sym="${esc(r.sym)}"><h3>Dữ liệu thị trường</h3><div style="color:var(--mut);font-size:13px">Đang tải…</div></div>
 ${secLS(P.ls)}${secQ6(P.q6)}${secMain(P.chinh)}
 <div class="lnk">${['XAUUSDT','BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT'].includes(r.sym)?`<a href="/vang?s=${r.sym}"><b>Bảng điều khiển riêng ${esc(r.sym)} (SL/TP) →</b></a>`:''}<a href="/long-short#${encodeURIComponent(r.sym)}">Biểu đồ &amp; nhật ký Long/Short →</a><a href="/6-tieu-chi">Bảng 6 tiêu chí →</a>
 <a href="/bo-quet?coin=${encodeURIComponent(r.sym)}&side=${r.huong>0?'LONG':'SHORT'}">Báo cáo bộ quét chính →</a>
 <a href="https://www.binance.com/vi/futures/${encodeURIComponent(r.sym)}" target="_blank" rel="noopener">Mở trên Binance ↗</a></div>
 <div class="disc">Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</div></div>`;
 $('#dr').classList.add('open');$('#ov').classList.add('open');$('#dr').setAttribute('aria-hidden','false');
 history.replaceState(null,'',`?coin=${encodeURIComponent(r.sym)}`);loadTD(r.sym);}
function closeD(){$('#dr').classList.remove('open');$('#ov').classList.remove('open');$('#dr').setAttribute('aria-hidden','true');history.replaceState(null,'',location.pathname);}
// ---- trạng thái + dữ liệu
function renderStatus(){const s=ST;const busy=s.busy||s.q6_busy||s.ls_busy;
 const e=(n,b,m)=>{const err=/^Lỗi/.test(m||'');return `<span class="eng"><i class="dot ${b?'run':err?'err':(m&&!/^Chưa/.test(m))?'ok':''}"></i><b>${n}</b><span title="${esc(m)}">${esc(m||'–')}</span></span>`;};
 $('#prog').innerHTML=e('Bộ quét chính',s.busy,s.message)+e('6 tiêu chí',s.q6_busy,s.q6_msg)+e('Long/Short',s.ls_busy,s.ls_msg)+(TM?e('Dữ liệu thị trường',TM.busy,TM.on?TM.message:'Lỗi: '+(TM.message||'chưa chạy')):'');
 $('#bScan').disabled=!!busy;$('#bScan').textContent=busy?'Đang quét…':'Quét ngay';
 $('#bAuto').classList.toggle('on',!!s.auto);$('#bAuto').textContent='Tự động: '+(s.auto?'BẬT':'TẮT')+(s.interval_min?` (${s.interval_min}′)`:'');
 $('#sub').textContent=D&&D.time?`Cập nhật ${ago(D.time)} · ${D.rows.length} coin · gộp Bộ quét chính + 6 tiêu chí + Long/Short`:'Gộp 3 bộ phân tích thành một kết luận';
 if(s.windows){$('#mBoot').style.display='';$('#mBoot').textContent='Khởi động cùng Windows: '+(s.startup?'BẬT':'TẮT');}
 if(s.mobile)$$('.dsk').forEach(x=>x.style.display='none');
 if(s.alerts&&s.alerts.length){const mx=Math.max(...s.alerts.map(a=>a.id));
  if(lastAlert!==null)s.alerts.filter(a=>a.id>lastAlert).forEach(a=>toast(`<b>${esc(a.title)}</b><br>${esc(a.body)}`,9000));lastAlert=mx;}
 else if(lastAlert===null)lastAlert=0;
 if(busyPrev&&!busy)loadData();busyPrev=!!busy;
 const st=$('#stale');const old=D&&D.time&&Date.now()-D.time>3*3600e3;
 st.style.display=s.failed||old?'block':'none';
 st.textContent=s.failed?'Lượt quét gần nhất gặp lỗi – kết quả bên dưới có thể đã cũ. Kiểm tra mạng rồi bấm “Quét ngay”.':old?`Kết quả đã cũ (${ago(D.time)}) – bấm “Quét ngay” để cập nhật.`:'';}
function cgStCls(s){return s==='CÓ THỂ VÀO'?'ok':s==='CHỜ KÍCH HOẠT'?'wait':/HỦY|KHÔNG|LỖI/.test(s)?'no':'';}
function cgFmt(v){if(v==null||isNaN(v))return'–';v=+v;const a=Math.abs(v);return v.toLocaleString('en-US',{maximumFractionDigits:a>=100?2:a>=1?3:5});}
async function loadCN(){try{const d=await (await fetch('/api/coinnong')).json();const el=document.getElementById('cnPanel');if(!el)return;
 const cs=(d.coin||[]).filter(c=>c.dac_trung&&c.dac_trung.tang24>=0.3);el.style.display='block';
 el.innerHTML=`<h3>🔥 Coin tăng nóng <span class="st">${cs.length} coin ≥30%/24h · <a href="/coin-nong">Phân tích chi tiết →</a></span></h3>`+
 (cs.length?cs.slice(0,6).map(c=>`<div class="sum"><b>${esc(c.sym)}</b> +${(c.dac_trung.tang24*100).toFixed(0)}% · <b>${esc(c.ket_luan)}</b> · lịch sử: ${Math.round((c.lich_su.giam_72h||0)*100)}% lần giảm sau 72h, ${Math.round((c.lich_su.tang_them_50||0)*100)}% lần còn tăng thêm ≥50%</div>`).join(''):'<div class="sum">Hiện không có coin nào tăng ≥30%/24h.</div>')+
 '<div style="font-size:12px;color:var(--mut);margin-top:6px">Kiểm chứng 4.325 lần tăng nóng: không cách short/long nào có lãi ổn định sau phí – xem trang chi tiết. Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</div>';}catch(e){}}
async function loadCG(){try{const d=await (await fetch('/api/chuyengia')).json();const el=document.getElementById('cgPanel');if(!el)return;
 const rows=d.rows||[];
 el.innerHTML=`<h3>🧠 Chuyên gia thường trực <span class="st">Vàng · BTC · ETH · BNB · SOL · cập nhật mỗi 5 phút</span></h3>
 <div class="sum">${esc(d.tom_tat||'')}</div>
 ${rows.length?`<div class="cgw"><table class="cgt"><tr><th>Tài sản</th><th>Quyết định</th><th>Trạng thái</th><th>Độ tin cậy</th><th>Vào</th><th>Cắt lỗ</th><th>Chốt lời</th><th></th></tr>
 ${rows.map(r=>{const p=r.ke_hoach||{};return `<tr class="${r.sym===d.chon?'pick':''}"><td><b>${esc(r.ten)}</b>${r.sym===d.chon?' ⭐':''}</td>
 <td style="white-space:normal;min-width:220px">${esc(r.ket_luan)}</td><td><span class="st ${cgStCls(r.trang_thai)}">${esc(r.trang_thai)}</span></td>
 <td>${esc(r.do_tin_cay||'–')}</td><td>${cgFmt(p.vao)}</td><td class="dn">${cgFmt(p.sl)}</td><td class="up">${cgFmt(p.tp)}</td>
 <td><a href="/vang?s=${r.sym}">Chi tiết →</a></td></tr>`;}).join('')}</table></div>`:''}
 <div class="small" style="font-size:12px;color:var(--mut);margin-top:6px">Quy tắc: theo xu hướng lớn (khung ngày), chỉ vào khi nhịp hồi thất bại (nến 4h đóng lại qua EMA50 4h); cắt lỗ sau đỉnh/đáy 24h, chốt lời 2R, rủi ro 1% vốn. Chỉ vào MỘT lệnh ⭐. Độ tin cậy theo kiểm chứng 2020–2026 – xem Chi tiết. Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</div>`;}catch(e){}}
async function loadGold(){try{const g=await (await fetch('/api/vang')).json();if(g&&g.gia){const v=g.ket_luan;
 $('#goldMini').innerHTML=` ${(+g.gia).toFixed(0)} · <b class="${v==='LONG'?'up':v==='SHORT'?'dn':''}">${v==='CHỜ THIẾT LẬP'?'chờ':v==='ĐỨNG NGOÀI'?'đứng ngoài':v}</b>`;}}catch(e){}}
async function loadTM(){try{TM=await (await fetch('/api/thitruong')).json();renderMkt2();renderStatus();}catch(e){}}
async function loadStatus(){try{ST=await (await fetch('/api/status')).json();renderStatus();}catch(e){}}
async function loadData(){try{const t=await (await fetch('/api/tonghop')).text();const o=t?JSON.parse(t):null;
 if(o&&o.rows){const ch=!D||D.time!==o.time;D=o;if(ch){renderTop();renderTable();renderStatus();}}else if(!D){renderTop();renderTable();}}catch(e){}}
// ---- sự kiện
$('#bScan').onclick=async()=>{const r=await post('/api/scan');if(r){toast(r.started?'Đã bắt đầu quét cả 3 bộ (1–3 phút)…':'Đang có lượt quét chạy');loadStatus();}};
$('#bAuto').onclick=async()=>{const r=await post('/api/auto',{on:!ST.auto});if(r){ST.auto=r.auto;renderStatus();toast('Tự động quét: '+(r.auto?'BẬT':'TẮT'));}};
$('#bMenu').onclick=e=>{e.stopPropagation();$('#menu').classList.toggle('open');};
document.addEventListener('click',e=>{if(!$('#menu').contains(e.target))$('#menu').classList.remove('open');});
$('#mReview').onclick=async()=>{const r=await post('/api/review');if(r)toast(r.started?'Đang kiểm chứng tín hiệu cũ – xem kết quả ở “Xem trang kiểm chứng”.':'Đang có tác vụ chạy');};
$('#mWidget').onclick=()=>post('/api/widget/open');
$('#mBoot').onclick=async()=>{const r=await post('/api/startup',{on:!ST.startup});if(r){toast(esc(r.msg));ST.startup=r.startup;renderStatus();}};
$('#mUnl').onclick=()=>post('/api/open',{what:'unlocks'});$('#mDir').onclick=()=>post('/api/open',{what:'folder'});
$('#mQuit').onclick=async()=>{if(confirm('Thoát phần mềm? Quét tự động và thông báo sẽ dừng.')){await post('/api/quit');document.body.innerHTML='<p style="font-family:sans-serif;text-align:center;margin-top:20vh">Đã thoát phần mềm. Có thể đóng tab này.</p>';}};
function theme(){let t='';try{t=localStorage.getItem('th_theme')||'';}catch(e){}
 if(t)document.documentElement.setAttribute('data-theme',t);else document.documentElement.removeAttribute('data-theme');
 $('#mTheme').textContent='Giao diện: '+(t==='light'?'sáng':t==='dark'?'tối':'tự động');}
$('#mTheme').onclick=()=>{let t='';try{t=localStorage.getItem('th_theme')||'';}catch(e){}t=t===''?'light':t==='light'?'dark':'';
 try{t?localStorage.setItem('th_theme',t):localStorage.removeItem('th_theme');}catch(e){}theme();};
theme();
$$('.chip[data-f]').forEach(c=>c.onclick=()=>{F.lv=c.dataset.f;F.lim=60;syncChips();renderTable();});
$$('.chip[data-s]').forEach(c=>c.onclick=()=>{const v=+c.dataset.s;F.side=F.side===v?0:v;syncChips();renderTable();});
$('#q').oninput=e=>{F.q=e.target.value.trim();F.lim=60;renderTable();};
$$('th[data-k]').forEach(h=>h.onclick=()=>{const k=h.dataset.k;F.dir=F.k===k?-F.dir:(k==='sym'?1:-1);F.k=k;renderTable();});
$('#ov').onclick=closeD;document.addEventListener('keydown',e=>{if(e.key==='Escape'){closeD();$('#menu').classList.remove('open');}});
(async()=>{await loadData();await loadStatus();renderTop();renderTable();
 const u=new URLSearchParams(location.search);const c=(u.get('coin')||'').toUpperCase();if(c)openD(c);
 loadTM();loadGold();loadCG();loadCN();setInterval(loadCG,30000);setInterval(loadCN,60000);setInterval(loadGold,60000);setInterval(loadStatus,3000);setInterval(loadData,20000);setInterval(loadTM,15000);})();
</script></body></html>"""
