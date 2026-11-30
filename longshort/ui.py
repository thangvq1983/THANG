# -*- coding: utf-8 -*-
"""Giao diện bảng điều khiển bộ quyết định Long/Short (một trang, đọc JSON từ /api/longshort)."""

PAGE = r"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Quyết định Long/Short</title><link rel="icon" href="/icon.png"><style>
:root{--bg:#0d1217;--card:#151c24;--card2:#1b242e;--fg:#e8edf1;--mut:#8b98a5;--line:#263240;--up:#2ecc71;--upbg:#14301f;--dn:#ff5d5d;--dnbg:#38191a;
--y:#f5c542;--ybg:#352d12;--acc:#4f8cff;--accbg:#18284a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,"Segoe UI",Roboto,sans-serif}
header{position:sticky;top:0;z-index:20;background:rgba(13,18,23,.96);backdrop-filter:blur(6px);border-bottom:1px solid var(--line);padding:10px 16px}
.hd{display:flex;gap:10px;align-items:center;flex-wrap:wrap}h1{font-size:18px;margin:0}.sub{color:var(--mut);font-size:12.5px}
button{font:inherit;border-radius:8px;border:1px solid var(--line);background:var(--card2);color:var(--fg);padding:7px 12px;cursor:pointer}
button.pri{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600}button:disabled{opacity:.5}
a{color:#7fb3ff;text-decoration:none}nav{display:flex;gap:4px;margin-top:8px;overflow-x:auto}nav a{padding:7px 12px;border-radius:8px;color:var(--mut);white-space:nowrap}
nav a.on{background:var(--card2);color:var(--fg);font-weight:600}main{padding:14px 16px 60px;max-width:1400px;margin:0 auto}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-bottom:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr));gap:12px}
.k{color:var(--mut);font-size:12px}.up{color:var(--up)}.dn{color:var(--dn)}.y{color:var(--y)}.mut{color:var(--mut)}
.b{display:inline-block;font-weight:800;font-size:11.5px;padding:2px 8px;border-radius:6px}.bL{background:var(--upbg);color:var(--up)}.bS{background:var(--dnbg);color:var(--dn)}
.bN{background:#262d35;color:var(--mut)}.gA{background:#14301f;color:#7dffb0;border:1px solid #2d6b48}.gB{background:var(--ybg);color:var(--y)}.gC{background:#262d35;color:var(--mut)}
table{border-collapse:collapse;width:100%}th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}th{color:var(--mut);font-weight:600;font-size:12.5px;position:sticky;top:0;background:var(--card)}
tr.r{cursor:pointer}tr.r:hover td{background:#18212b}.wrap{overflow-x:auto}
.ms{display:inline-block;min-width:38px;text-align:center;border-radius:5px;padding:1px 5px;font-size:12px;font-variant-numeric:tabular-nums}
.bar{position:relative;width:110px;height:8px;background:#222c37;border-radius:4px;display:inline-block;vertical-align:middle;margin-right:6px}
.bar i{position:absolute;top:0;bottom:0;border-radius:4px}.bar .mid{position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:#556}
.plan{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;background:var(--card2);border-radius:10px;padding:10px;margin:8px 0}
.plan b{display:block;font-size:15px;font-variant-numeric:tabular-nums}.why li{margin:3px 0}.why{margin:4px 0;padding-left:18px}
.warn{color:var(--y);font-size:13px}.veto{color:#ff9b9b;font-size:12.5px}pre.tk{white-space:pre-wrap;background:#0a0f14;border:1px solid var(--line);border-radius:8px;padding:10px;font:13px/1.6 system-ui,sans-serif}
.flt{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}.flt button.on{background:var(--accbg);border-color:var(--acc)}
#ov{position:fixed;inset:0;background:rgba(0,0,0,.6);z-index:50;display:none;overflow:auto;padding:20px 10px}#ov .box{max-width:1100px;margin:0 auto;background:var(--bg);border:1px solid var(--line);border-radius:14px;padding:14px}
svg text{fill:#8b98a5;font:11px system-ui,sans-serif}.disc{border:1px solid #6b2d2d;background:#2a1515;color:#ffb3b3;border-radius:10px;padding:10px 12px;font-weight:600;margin-top:16px}
.stat{display:inline-block;margin-right:16px}.stat b{font-size:16px}input,select{font:inherit;background:var(--card2);color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:4px 6px}
.empty{color:var(--mut);padding:18px;text-align:center}
</style></head><body>
<header><div class="hd"><a href="/">← Trang chính</a><h1>Quyết định Long / Short</h1><button class="pri" id="bScan">Quét ngay</button>
<span class="sub" id="st">Đang tải…</span></div>
<nav id="nav"><a data-t="sig" class="on">Tín hiệu</a><a data-t="rank">Xếp hạng</a><a data-t="setup">Thiết lập chờ</a><a data-t="log">Nhật ký</a><a data-t="sys">Hệ thống</a><a data-t="help">Cách hoạt động</a></nav></header>
<main id="main"></main>
<div id="ov"><div class="box" id="ovb"></div></div>
<script>
'use strict';
const $=s=>document.querySelector(s);
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let D=null,tab='sig',flt='all';
const MN={btc:'BTC',wyckoff:'Wyckoff',phai_sinh:'Phái sinh',order_flow:'Order flow',coin_nong:'Nóng'};
const KIEU={pha_B:'Pha B (chưa có sự kiện)',khac:'–',coin_nong:'Coin nóng cạn đà',Spring:'Spring',UTAD:'UTAD',LPS:'LPS',LPSY:'LPSY',SOS:'SOS',SOW:'SOW','Đáy cao dần':'Đáy cao dần','Đỉnh thấp dần':'Đỉnh thấp dần'};
const kv=k=>KIEU[k]||k;
const REG={xu_huong_tang:'Xu hướng tăng',xu_huong_giam:'Xu hướng giảm',di_ngang:'Đi ngang',cuc_doan:'Biến động cực đoan',khong_ro:'Chưa rõ'};
function fp(x){if(x==null||x!==x)return '–';const a=Math.abs(x);const d=a>=1000?1:a>=100?2:a>=1?4:a>=0.1?5:a>=0.01?6:8;return (+x).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d})}
function pc(x,d){return x==null?'–':(x>=0?'+':'')+(+x).toFixed(d==null?2:d)+'%'}
function fq(x){if(x==null)return '–';return x>=100?Math.round(x).toLocaleString('en-US'):x>=1?(+x).toFixed(2):(+x).toFixed(4)}
function tm(ms){const d=new Date(ms);return d.toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'})}
function dirB(d){return d>0?'<span class="b bL">LONG</span>':d<0?'<span class="b bS">SHORT</span>':'<span class="b bN">ĐỨNG NGOÀI</span>'}
function concl(r){return r.ket_luan==='LONG'?'<span class="b bL">LONG</span>':r.ket_luan==='SHORT'?'<span class="b bS">SHORT</span>':'<span class="b bN">ĐỨNG NGOÀI</span>'}
function ms(v){const a=Math.min(1,Math.abs(v)/100);const c=v>0?`rgba(46,204,113,${.15+.6*a})`:v<0?`rgba(255,93,93,${.15+.6*a})`:'#222c37';return `<span class="ms" style="background:${c}">${v>0?'+':''}${v}</span>`}
function bar(v){const w=Math.min(50,Math.abs(v)/2);return `<span class="bar"><span class="mid"></span><i style="${v>=0?'left:50%':'right:50%'};width:${w}%;background:${v>=0?'var(--up)':'var(--dn)'}"></i></span><b>${v>0?'+':''}${(+v).toFixed(0)}</b>`}
function gradeB(g){return `<span class="b g${g}">HẠNG ${g}</span>`}
const ADV={A:'Hạng A: vào lệnh với rủi ro đầy đủ',B:'Hạng B: vào NỬA khối lượng hoặc chờ thêm xác nhận',C:'Hạng C: CHỈ THEO DÕI – không vào lệnh'};

async function load(){try{D=await (await fetch('/api/longshort')).json()}catch(e){D=null}render()}
async function status(){try{const s=await (await fetch('/api/longshort/status')).json();$('#bScan').disabled=s.busy;
  $('#st').textContent=(s.busy?(s.message||'Đang quét…'):s.message||'')+(D&&D.time?' · kết quả lúc '+tm(D.time):'');if(window.__wasBusy&&!s.busy)load();window.__wasBusy=s.busy}catch(e){}}
$('#bScan').onclick=async()=>{await fetch('/api/longshort/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});status()};
$('#nav').onclick=e=>{const a=e.target.closest('a');if(!a)return;tab=a.dataset.t;document.querySelectorAll('#nav a').forEach(x=>x.classList.toggle('on',x===a));render()};

function ticket(r,p){if(!p)return '';const L=r.huong>0,base=r.sym.replace(/USDT$/,'');
 return [(L?'MUA (LONG) ':'BÁN (SHORT) ')+r.sym+' · Ký quỹ Cô lập · Đòn bẩy '+p.don_bay+'x',
 'Vào lệnh: Limit '+fp(p.vao)+' (vùng '+fp(p.vung_vao[0])+'–'+fp(p.vung_vao[1])+')',
 'Khối lượng: '+fq(p.kl_coin)+' '+base+' ≈ '+fq(p.kl_usdt)+' USDT · ký quỹ ≈ '+fq(p.ky_quy)+' USDT'+(p.nong_giam_nua?' (coin nóng: đã giảm một nửa)':''),
 'Stop (Stop Market): '+fp(p.stop)+' – sau điểm sai '+fp(p.diem_sai)+' + 0.5 ATR → mất ≈ '+fq(p.rui_ro_usdt)+' USDT',
 'Mục tiêu: '+fp(p.muc_tieu)+' ('+p.nguon_muc_tieu+') · R:R sau phí + funding '+(+p.rr).toFixed(2),
 'Giá thanh lý ước tính '+fp(p.gia_thanh_ly)+(p.thanh_ly_an_toan?' (xa hơn stop ≥ 2 ATR ✓)':' ⚠ quá gần stop – giảm khối lượng / đòn bẩy'),
 'Mất hiệu lực nếu giá '+(L?'xuống dưới ':'lên trên ')+fp(p.diem_sai)].join('\n')}

function sigCard(s){const r=s.res||s;const p=r.ke_hoach||{};const st=s.thong_ke,br=s.rong;
 const why=Object.entries(r.modules).map(([m,v])=>`<li><b>${MN[m]} ${v.diem>0?'+':''}${v.diem}</b> – ${esc(v.ly_do.join('; '))}</li>`).join('');
 const prob=st&&st.n?`Quá khứ cùng loại (${esc(REG[r.che_do]||r.che_do)}, ${esc(kv(r.kieu))}): <b>${st.n}</b> tín hiệu · thắng <b>${st.thang.toFixed(0)}%</b> · TB <b>${st.R_tb>=0?'+':''}${st.R_tb.toFixed(2)}R</b>`+(st.lo!=null?` · khoảng tin cậy 95% [${st.lo.toFixed(2)}; ${st.hi.toFixed(2)}]R`:'')
   :'Quá khứ cùng loại: <b>chưa đủ dữ liệu</b>'+(br&&br.n?` (cùng hướng + hạng: ${br.n} tín hiệu, thắng ${br.thang.toFixed(0)}%, TB ${br.R_tb.toFixed(2)}R)`:'');
 return `<div class="card"><div class="hd">${dirB(r.huong)} <b style="font-size:17px">${esc(r.sym)}</b> ${gradeB(s.hang||'C')} <span class="mut">tổng điểm</span> ${bar(r.tong)}
  <span class="mut">${esc(REG[r.che_do]||r.che_do)} · ${esc(kv(r.kieu))}</span> <span class="mut" style="margin-left:auto">${tm(r.t)}</span></div>
  <div style="margin:6px 0;font-weight:700" class="${(s.hang||'C')==='C'?'mut':(s.hang==='A'?'up':'y')}">${ADV[s.hang||'C']}</div>
  ${s.chi_theo_doi?'<div class="veto">⚠ Nhóm này đang tự chuyển sang CHỈ THEO DÕI: kết quả thật gần đây thấp hơn cận dưới backtest</div>':''}
  ${(s.thieu||[]).length?`<div class="k">Chưa đạt hạng A vì: ${esc(s.thieu.join('; '))}</div>`:''}
  <div class="plan"><div><span class="k">Vào lệnh</span><b>${fp(p.vao)}</b></div><div><span class="k">Stop</span><b class="dn">${fp(p.stop)}</b><span class="k">−${(+p.rui_ro_pct).toFixed(2)}%</span></div>
  <div><span class="k">Mục tiêu</span><b class="up">${fp(p.muc_tieu)}</b></div><div><span class="k">R:R sau phí</span><b>${(+p.rr).toFixed(2)}</b></div>
  <div><span class="k">Khối lượng</span><b>${fq(p.kl_coin)}</b><span class="k">≈ ${fq(p.kl_usdt)} USDT</span></div><div><span class="k">Đòn bẩy · ký quỹ</span><b>${p.don_bay}x</b><span class="k">${fq(p.ky_quy)} USDT</span></div></div>
  <div class="k">${prob}</div>
  ${(r.phan_bien||[]).map(x=>`<div class="warn">⚠ Phản biện: ${esc(x)}</div>`).join('')}
  <details><summary>Lý do từng module</summary><ul class="why">${why}</ul></details>
  <details><summary>📋 Phiếu lệnh</summary><pre class="tk">${esc(ticket(r,p))}</pre><button data-cp="${esc(ticket(r,p))}">Sao chép</button></details>
  <div style="margin-top:6px"><button data-coin="${esc(r.sym)}">Xem chi tiết + biểu đồ</button></div></div>`}

function render(){const m=$('#main');if(!D||!D.rows){m.innerHTML='<div class="empty">Chưa có kết quả. Bấm <b>Quét ngay</b> (lần đầu khoảng 2–4 phút).</div>'+disc();return}
 if(tab==='sig'){const fresh=(D.moi||[]);const recent=(D.signals||[]).filter(s=>D.time-s.ts<24*3600e3);
  const b=D.btc;let h=b?`<div class="card"><b>BỐI CẢNH BTC</b> ${ms(b.modules.btc.diem)} <span class="mut">${esc(b.modules.btc.ly_do.join(' · '))}</span></div>`:'';
  h+=fresh.length?'<h3>Tín hiệu mới ở lượt quét này</h3><div class="grid">'+fresh.map(sigCard).join('')+'</div>':'';
  h+='<h3>Tín hiệu trong 24 giờ qua</h3>'+(recent.length?'<div class="wrap card"><table><tr><th>Lúc</th><th>Coin</th><th>Hướng</th><th>Hạng</th><th>Vào</th><th>Stop</th><th>Mục tiêu</th><th>R:R</th><th>Chạy thử</th></tr>'+recent.map(s=>`<tr class="r" data-coin="${esc(s.symbol)}"><td>${tm(s.ts)}</td><td><b>${esc(s.symbol)}</b></td><td>${dirB(s.direction)}</td><td>${gradeB(s.grade)}</td><td>${fp(s.entry)}</td><td class="dn">${fp(s.stop)}</td><td class="up">${fp(s.target)}</td><td>${(+s.rr).toFixed(2)}</td><td>${s.paper_result?(s.paper_r==null?'không vào được (giá đã vượt stop/mục tiêu)':esc(s.paper_result)+' '+(+s.paper_r).toFixed(2)+'R'):'đang chạy'}</td></tr>`).join('')+'</table></div>'
   :'<div class="empty">Chưa có tín hiệu nào trong 24 giờ. Đứng ngoài là kết quả mặc định: phần mềm chỉ ra Long/Short khi nhiều lớp dữ liệu độc lập cùng chỉ một hướng <b>và</b> có nến kích hoạt.</div>');
  const near=D.rows.slice(0,10);
  h+='<h3>Gần ngưỡng nhất</h3><div class="wrap card">'+rankTable(near)+'</div>';m.innerHTML=h+disc();}
 else if(tab==='rank'){const rows=D.rows.filter(r=>flt==='all'||(flt==='L'&&r.tong>0)||(flt==='S'&&r.tong<0)||(flt==='N'&&r.nong));
  m.innerHTML=`<div class="flt">${[['all','Tất cả'],['L','Nghiêng Long'],['S','Nghiêng Short'],['N','Coin tăng nóng']].map(([k,t])=>`<button data-f="${k}" class="${flt===k?'on':''}">${t}</button>`).join('')}
  <span class="k" style="align-self:center">Ngưỡng Long ≥ +${D.cfg.nguong_long} · Short ≤ ${D.cfg.nguong_short} · ${D.rows.length} coin</span></div><div class="wrap card">${rankTable(rows)}</div>`+disc();}
 else if(tab==='setup'){const ss=D.setups||[];m.innerHTML='<div class="card k">Thiết lập = tổng điểm đã vượt ngưỡng, đang <b>chờ nến H1 kích hoạt</b> (tự hết hạn sau 6 nến H1). Chỉ khi có nến kích hoạt mới thành tín hiệu.</div>'+(ss.length?'<div class="wrap card"><table><tr><th>Lúc</th><th>Coin</th><th>Hướng</th><th>Tổng điểm</th><th>Chế độ</th><th>Kiểu</th><th>Trạng thái</th><th>Hết hạn</th></tr>'+ss.map(s=>`<tr class="r" data-coin="${esc(s.symbol)}"><td>${tm(s.ts)}</td><td><b>${esc(s.symbol)}</b></td><td>${dirB(s.direction)}</td><td>${bar(s.total_score)}</td><td>${esc(REG[s.regime]||s.regime)}</td><td>${esc(kv(s.kind))}</td><td>${esc(s.status)}</td><td>${tm(s.expires_at)}</td></tr>`).join('')+'</table></div>':'<div class="empty">Chưa có thiết lập nào.</div>')+disc();}
 else if(tab==='log'){logTab(m)} else if(tab==='sys'){sysTab(m)} else helpTab(m);
}
function rankTable(rows){return '<table><tr><th>Coin</th><th>Kết luận</th><th>Tổng điểm</th>'+Object.values(MN).map(x=>`<th>${x}</th>`).join('')+'<th>Chế độ</th><th>Kiểu</th><th>Phủ quyết / ghi chú</th></tr>'+
 rows.map(r=>`<tr class="r" data-coin="${esc(r.sym)}"><td><b>${esc(r.sym.replace(/USDT$/,''))}</b>${r.nong?' 🔥':''}</td><td>${concl(r)}</td><td>${bar(r.tong)}</td>${Object.keys(MN).map(k=>`<td>${ms(r.modules[k].diem)}</td>`).join('')}<td class="mut">${esc(REG[r.che_do]||r.che_do)}</td><td class="mut">${esc(kv(r.kieu))}</td><td class="veto" style="white-space:normal;min-width:220px">${esc((r.phu_quyet||[]).slice(0,2).join('; '))}</td></tr>`).join('')+'</table>'}
function disc(){return '<div class="disc">⚠ Không có phần mềm nào chọn đúng hướng một cách chắc chắn. Đây là công cụ tham khảo, không phải khuyến nghị đầu tư; phần mềm KHÔNG đặt lệnh. Chưa dùng tiền thật cho tới khi chạy thử trên giấy đủ 4–8 tuần và kỳ vọng vẫn dương sau phí.</div>'}

function logTab(m){const ss=D.signals||[];
 const done=ss.filter(s=>s.paper_r!=null);const avg=done.length?done.reduce((a,s)=>a+s.paper_r,0)/done.length:null;
 const win=done.length?done.filter(s=>s.paper_r>0).length/done.length*100:null;
 let h=`<div class="card"><span class="stat"><span class="k">Tín hiệu đã ghi</span><br><b>${ss.length}</b></span><span class="stat"><span class="k">Chạy thử trên giấy đã đóng</span><br><b>${done.length}</b></span>
 <span class="stat"><span class="k">Thắng</span><br><b>${win==null?'–':win.toFixed(0)+'%'}</b></span><span class="stat"><span class="k">Lời/lỗ TB (R, sau phí)</span><br><b>${avg==null?'–':(avg>=0?'+':'')+avg.toFixed(2)}</b></span></div>`;
 h+=weekly(done);
 h+='<div class="wrap card"><table><tr><th>Lúc</th><th>Coin</th><th>Hướng</th><th>Hạng</th><th>Vào/Stop/Mục tiêu</th><th>Chạy thử</th><th>Bạn có vào?</th><th>Kết quả thật (R)</th><th>Ghi chú</th><th></th></tr>'+
 ss.map(s=>`<tr><td>${tm(s.ts)}</td><td><b>${esc(s.symbol)}</b></td><td>${dirB(s.direction)}</td><td>${gradeB(s.grade)}</td><td>${fp(s.entry)} / <span class="dn">${fp(s.stop)}</span> / <span class="up">${fp(s.target)}</span></td>
 <td>${s.paper_result?(s.paper_r==null?'không vào được (giá đã vượt stop/mục tiêu)':esc(s.paper_result)+' '+(+s.paper_r).toFixed(2)+'R'):'đang chạy'}</td><td><select id="tk${s.id}"><option value="0" ${!s.taken?'selected':''}>Không</option><option value="1" ${s.taken?'selected':''}>Có</option></select></td>
 <td><input id="r${s.id}" type="number" step="any" style="width:80px" value="${s.r_multiple??''}"></td><td><input id="n${s.id}" style="width:160px" value="${esc(s.notes||'')}"></td><td><button data-save="${s.id}">Lưu</button></td></tr>`).join('')+'</table></div>';
 m.innerHTML=h+disc()}
function weekly(done){if(!done.length)return '';const now=Date.now(),wk=done.filter(s=>now-s.ts<7*864e5);const rows=Object.keys(MN).map(k=>{
  const agree=wk.filter(s=>{try{const d=JSON.parse(s.data).diem[k];return d&&Math.sign(d)===Math.sign(s.direction)}catch(e){return false}});
  const w=agree.length?agree.filter(s=>s.paper_r>0).length/agree.length*100:null;return `<td>${MN[k]}</td><td>${agree.length}</td><td>${w==null?'–':w.toFixed(0)+'%'}</td>`});
 return '<div class="card"><b>Báo cáo tuần</b> <span class="k">– tỷ lệ thắng của các tín hiệu mà từng module cùng hướng (7 ngày, chạy thử trên giấy)</span><table><tr><th>Module</th><th>Số tín hiệu cùng hướng</th><th>Thắng</th></tr>'+rows.map(x=>`<tr>${x}</tr>`).join('')+'</table></div>'}
function sysTab(m){const s=D.trang_thai||{};const tre=Object.entries(s.tre||{});const hc=s.hieu_chuan||{};
 m.innerHTML=`<div class="card"><span class="stat"><span class="k">Coin theo dõi</span><br><b>${s.so_coin}</b></span><span class="stat"><span class="k">Đã phân tích</span><br><b>${s.phan_tich}</b></span>
 <span class="stat"><span class="k">Thời gian quét</span><br><b>${(+s.giay).toFixed(0)} giây</b></span><span class="stat"><span class="k">Request</span><br><b>${s.request}</b></span>
 <span class="stat"><span class="k">Nguồn dữ liệu</span><br><b>${esc(s.nguon)}</b></span><span class="stat"><span class="k">Luồng thanh lý (WebSocket)</span><br><b>${s.thanh_ly?'đang kết nối ✓':'chưa đủ dữ liệu / chưa kết nối'}</b></span></div>
 <div class="card"><b>Kho tín hiệu quá khứ (hiệu chuẩn)</b><div class="k">${hc.so_tin_hieu?hc.so_tin_hieu+' tín hiệu backtest từ '+tm(hc.tu)+' tới '+tm(hc.den):'chưa có'}</div></div>
 <div class="card"><b>Nhóm đang tự chuyển sang chỉ theo dõi</b><div class="k">${Object.keys(s.nhom_chi_theo_doi||{}).length?esc(JSON.stringify(s.nhom_chi_theo_doi)):'không có'}</div></div>
 <div class="card"><b>Dữ liệu trễ / thiếu nến</b>${tre.length?'<ul>'+tre.map(([k,v])=>`<li>${esc(k)}: ${esc(v)}</li>`).join('')+'</ul>':'<div class="k">không có</div>'}</div>
 <div class="card"><b>Lỗi gần nhất</b>${(s.loi||[]).length?'<ul>'+s.loi.map(x=>`<li>${esc(x)}</li>`).join('')+'</ul>':'<div class="k">không có</div>'}</div>`+disc()}
function helpTab(m){m.innerHTML=`<div class="card"><b>Phần mềm làm gì?</b><p>Với mỗi coin (đủ thanh khoản, niêm yết ≥ 30 ngày), 5 module chấm điểm <b>độc lập</b> từ −100 (nghiêng Short) đến +100 (nghiêng Long):</p><ol>
 <li><b>Bối cảnh BTC</b> – xu hướng BTC D1/H4 (cấu trúc đỉnh đáy, EMA50/200), cờ rủi ro tin.</li><li><b>Wyckoff</b> – máy trạng thái trên H4: SC/AR/ST, Spring, SOS, LPS (và đối xứng: BC, UTAD, SOW, LPSY).</li>
 <li><b>Phái sinh</b> – giá & OI 4h, funding theo phân vị 30 ngày của chính coin, thanh lý, nhỏ lẻ vs tài khoản lớn.</li><li><b>Order flow</b> – hấp thụ tại vùng then chốt (delta 15 phút), CVD spot xác nhận/phân kỳ.</li>
 <li><b>Coin tăng nóng</b> – chỉ tìm điểm Short khi coin tăng > 30%/24h có dấu hiệu cạn đà và gãy cấu trúc.</li></ol>
 <p><b>Bộ quyết định</b> cộng điểm theo trọng số, cần ≥ 3 module cùng dấu và không module nào ngược mạnh, áp các điều kiện phủ quyết (BTC, đa khung, chế độ thị trường, R:R sau phí ≥ 2, thanh khoản, dữ liệu trễ, giới hạn lỗ ngày).
 Vượt ngưỡng chỉ tạo <b>thiết lập</b>; tín hiệu chỉ phát khi có <b>nến H1 kích hoạt</b>. Hạng A chỉ khi nhóm tín hiệu cùng loại trong quá khứ có ≥ 50 mẫu và cận dưới khoảng tin cậy dương sau phí.</p>
 <p><b>Quản lý rủi ro</b>: khối lượng = vốn × % rủi ro / |vào − stop|; đòn bẩy thấp nhất đủ ký quỹ; coin nóng nửa khối lượng; tối đa 3 vị thế; dừng khi lỗ ngày chạm giới hạn (ghi kết quả ở tab Nhật ký).</p>
 <p>Mọi ngưỡng nằm trong <code>longshort/config.yaml</code>. Kết quả kiểm chứng: <code>longshort/KET_QUA_BACKTEST.md</code>.</p></div>`+disc()}

document.addEventListener('click',async e=>{const c=e.target.closest('[data-coin]');if(c&&!e.target.closest('button[data-cp]')){openCoin(c.dataset.coin);return}
 const f=e.target.closest('[data-f]');if(f){flt=f.dataset.f;render();return}
 const cp=e.target.closest('[data-cp]');if(cp){navigator.clipboard&&navigator.clipboard.writeText(cp.dataset.cp).then(()=>cp.textContent='Đã chép ✓');return}
 const sv=e.target.closest('[data-save]');if(sv){const id=sv.dataset.save;const body={id:+id,taken:$('#tk'+id).value==='1',r:$('#r'+id).value===''?null:+$('#r'+id).value,notes:$('#n'+id).value};
   const r=await (await fetch('/api/longshort/journal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})).json();sv.textContent=r.ok?'Đã lưu ✓':'Lỗi';return}
 if(e.target.id==='ov'){$('#ov').style.display='none'}});

async function openCoin(sym){$('#ov').style.display='block';$('#ovb').innerHTML='<div class="empty">Đang tải '+esc(sym)+'…</div>';
 let c;try{c=await (await fetch('/api/longshort/chart?s='+encodeURIComponent(sym))).json()}catch(e){c=null}
 const r=(D.rows||[]).find(x=>x.sym===sym);if(!r||!c||c.error){$('#ovb').innerHTML='<div class="empty">Không có dữ liệu cho '+esc(sym)+'. <button onclick="document.getElementById(\'ov\').style.display=\'none\'">Đóng</button></div>';return}
 const why=Object.entries(r.modules).map(([m,v])=>`<li><b>${MN[m]} ${v.diem>0?'+':''}${v.diem}</b> – ${esc(v.ly_do.join('; '))}</li>`).join('');
 const mtf=r.da_khung;const dd=d=>d>0?'<span class="up">tăng</span>':d<0?'<span class="dn">giảm</span>':'<span class="mut">ngang</span>';
 $('#ovb').innerHTML=`<div class="hd"><b style="font-size:18px">${esc(sym)}</b> ${concl(r)} ${bar(r.tong)} <span class="mut">${esc(REG[r.che_do]||r.che_do)} · ADX ${r.che_do_ct.adx==null?'–':(+r.che_do_ct.adx).toFixed(0)} · kiểu ${esc(kv(r.kieu))}</span>
  <button style="margin-left:auto" onclick="document.getElementById('ov').style.display='none'">Đóng ✕</button></div>
  <div class="k">Đa khung: D1 ${dd(mtf.D1)} · H4 ${dd(mtf.H4)} · H1 ${dd(mtf.H1)} · ${r.dong_thuan?'đồng thuận ✓':'chưa đồng thuận'}</div>
  ${(r.phu_quyet||[]).map(x=>`<div class="veto">⛔ ${esc(x)}</div>`).join('')}${(r.phan_bien||[]).map(x=>`<div class="warn">⚠ ${esc(x)}</div>`).join('')}
  <div class="card">${chartH4(c,r)}</div><div class="grid"><div class="card">${lineChart(c.oi.map(x=>[x[0],x[1]]),'OI (72 giờ)')}</div><div class="card">${funChart(c.funding)}</div>
  <div class="card">${cvdChart(c)}</div><div class="card">${liqChart(r)}</div></div>
  <div class="card"><b>Lý do từng module</b><ul class="why">${why}</ul></div>
  ${r.ke_hoach?`<div class="card"><b>Phương án lệnh nếu kích hoạt</b><pre class="tk">${esc(ticket(r,r.ke_hoach))}</pre></div>`:''}`}

function chartH4(c,r){const k=c.k4h.slice(-120);if(!k.length)return '';const W=1040,Hh=330,P=46;const wd=r.modules.wyckoff.chi_tiet||{};
 let lo=Math.min(...k.map(x=>x.l)),hi=Math.max(...k.map(x=>x.h));const pl=r.ke_hoach;[wd.bien_duoi,wd.bien_tren].forEach(v=>{if(v){lo=Math.min(lo,v);hi=Math.max(hi,v)}});
 const y=v=>24+(hi-v)/(hi-lo||1)*(Hh-44),bw=(W-P-10)/k.length,x=i=>P+i*bw+bw/2;let s=`<b>Biểu đồ H4 (120 nến)</b><svg viewBox="0 0 ${W} ${Hh}" width="100%">`;
 for(let j=0;j<=4;j++){const v=lo+(hi-lo)*j/4;s+=`<line x1="${P}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="#1e2833"/><text x="2" y="${y(v)+4}">${fp(v)}</text>`}
 if(wd.bien_duoi&&wd.bien_tren){s+=`<rect x="${P}" width="${W-P}" y="${y(wd.bien_tren)}" height="${y(wd.bien_duoi)-y(wd.bien_tren)}" fill="${wd.loai==='tích lũy'?'rgba(46,204,113,.07)':'rgba(255,93,93,.07)'}" stroke="#335" stroke-dasharray="4 4"/>`}
 k.forEach((b,i)=>{const up=b.c>=b.o,col=up?'#2ecc71':'#ff5d5d';s+=`<line x1="${x(i)}" x2="${x(i)}" y1="${y(b.h)}" y2="${y(b.l)}" stroke="${col}"/><rect x="${x(i)-bw*0.35}" width="${bw*0.7}" y="${y(Math.max(b.o,b.c))}" height="${Math.max(1,Math.abs(y(b.o)-y(b.c)))}" fill="${col}"/>`});
 const t0=k[0].t;(wd.su_kien||[]).forEach(e=>{const i=k.findIndex(b=>b.t===e.t);if(i<0)return;s+=`<circle cx="${x(i)}" cy="${y(e.gia)}" r="4" fill="#f5c542"/><text x="${x(i)+5}" y="${y(e.gia)-6}" style="fill:#f5c542;font-weight:700">${esc(e.ten)}</text>`});
 if(pl){[['vao',pl.vao,'#4f8cff','Vào'],['stop',pl.stop,'#ff5d5d','Stop'],['tg',pl.muc_tieu,'#2ecc71','Mục tiêu']].forEach(([n,v,col,t])=>{if(v>=lo&&v<=hi)s+=`<line x1="${P}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="${col}" stroke-dasharray="6 4"/><text x="${W-70}" y="${y(v)-3}" style="fill:${col}">${t} ${fp(v)}</text>`})}
 return s+'</svg><div class="k">Vùng '+esc(wd.loai||'')+' (khung đứt nét), chấm vàng = sự kiện Wyckoff; đường xanh/đỏ = vào/stop/mục tiêu.</div>'}
function lineChart(pts,title,col){if(!pts||pts.length<2)return `<b>${title}</b><div class="k">chưa có dữ liệu</div>`;const W=500,H=150;const v=pts.map(p=>p[1]);const lo=Math.min(...v),hi=Math.max(...v);
 const x=i=>30+i*(W-40)/(pts.length-1),y=a=>10+(hi-a)/(hi-lo||1)*(H-30);return `<b>${title}</b><svg viewBox="0 0 ${W} ${H}" width="100%"><polyline fill="none" stroke="${col||'#4f8cff'}" stroke-width="2" points="${pts.map((p,i)=>x(i)+','+y(p[1])).join(' ')}"/><text x="0" y="14">${fq(hi)}</text><text x="0" y="${H-8}">${fq(lo)}</text></svg>`}
function funChart(f){if(!f||!f.length)return '<b>Funding</b><div class="k">chưa có dữ liệu</div>';const W=500,H=150,v=f.map(x=>x[1]),m=Math.max(...v.map(Math.abs))||1,bw=(W-40)/v.length;
 return '<b>Funding 30 ngày (%/8h)</b><svg viewBox="0 0 '+W+' '+H+'" width="100%"><line x1="30" x2="'+W+'" y1="75" y2="75" stroke="#334"/>'+v.map((a,i)=>`<rect x="${30+i*bw}" width="${Math.max(1,bw-1)}" y="${a>=0?75-a/m*60:75}" height="${Math.abs(a)/m*60}" fill="${a>=0?'#2ecc71':'#ff5d5d'}"/>`).join('')+`<text x="0" y="14">${(+m).toFixed(3)}</text></svg>`}
function cvdChart(c){const cum=a=>{let s=0;return a.map(b=>{s+=2*b.tbq-b.qv;return [b.t,s]})};const f=cum(c.k1h.slice(-72)),sp=cum((c.s1h||[]).slice(-72));
 return lineChart(f,'CVD futures (72 giờ)','#f5c542')+(sp.length>1?lineChart(sp,'CVD spot (72 giờ)','#4f8cff'):'<div class="k">Không có cặp spot</div>')}
function liqChart(r){const cl=r.cum_thanh_ly||[];if(!cl.length)return '<b>Cụm thanh lý ước tính</b><div class="k">chưa có</div>';const m=Math.max(...cl.map(x=>x[1]));
 return '<b>Cụm thanh lý ước tính (lớn nhất)</b><div class="k">Binance không công bố vị trí thanh lý – đây là ước tính từ OI mới và tỷ lệ mua/bán.</div>'+cl.slice().sort((a,b)=>b[0]-a[0]).map(x=>`<div style="display:flex;gap:8px;align-items:center;font-size:12.5px"><span style="width:90px;text-align:right">${fp(x[0])}</span><span style="display:inline-block;height:10px;width:${x[1]/m*220}px;background:${x[2]==='long'?'#ff5d5d':'#2ecc71'};border-radius:3px"></span><span class="mut">${x[2]} ~${(x[1]/1e6).toFixed(2)}M</span></div>`).join('')}

document.addEventListener('keydown',e=>{if(e.key==='Escape')$('#ov').style.display='none'});
load();status();setInterval(status,3000);setInterval(load,60000);
</script></body></html>"""
