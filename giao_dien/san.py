# -*- coding: utf-8 -*-
"""Màn hình chính kiểu sàn giao dịch: danh sách coin SẮP NÓNG / ĐANG NÓNG / ĐÃ NÓNG + biểu đồ nến + phân tích."""

PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Coin Nóng – màn hình giao dịch</title>
<link rel="icon" href="/icon.png">
<script src="/static/lwc.js"></script>
<style>
:root{--bg:#0b0e11;--p1:#161a1e;--p2:#1e2329;--p3:#2b3139;--tx:#eaecef;--mu:#848e9c;--up:#0ecb81;--dn:#f6465d;--y:#f0b90b;--ln:#2b3139;--b:#3b82f6}
:root[data-theme="light"]{--bg:#f5f5f5;--p1:#fff;--p2:#f5f5f5;--p3:#eaecef;--tx:#1e2329;--mu:#707a8a;--up:#03a66d;--dn:#cf304a;--y:#c99400;--ln:#eaecef}
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{background:var(--bg);color:var(--tx);font:13px/1.4 "IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
a{color:inherit;text-decoration:none}button{font:inherit;color:inherit;cursor:pointer}.num{font-variant-numeric:tabular-nums}
.up{color:var(--up)}.dn{color:var(--dn)}.mu{color:var(--mu)}.y{color:var(--y)}
header{height:48px;display:flex;align-items:center;gap:16px;padding:0 16px;background:var(--p1);border-bottom:1px solid var(--ln)}
.brand{font-weight:800;font-size:16px;color:var(--y);white-space:nowrap}
nav{display:flex;gap:14px;overflow-x:auto;flex:1;scrollbar-width:none}nav a{color:var(--mu);white-space:nowrap}nav a:hover{color:var(--y)}
.st{color:var(--mu);font-size:12px;white-space:nowrap}
.grid{display:grid;grid-template-columns:310px minmax(0,1fr) 350px;gap:1px;background:var(--ln);height:calc(100vh - 48px)}
.pane{background:var(--p1);min-height:0;display:flex;flex-direction:column}
.tabs{display:flex;border-bottom:1px solid var(--ln)}.tabs button{flex:1;background:none;border:0;padding:10px 4px;color:var(--mu);font-weight:600;border-bottom:2px solid transparent}
.tabs button.on{color:var(--tx);border-bottom-color:var(--y)}.tabs small{display:block;font-weight:400;font-size:11px}
.srch{margin:8px;padding:7px 10px;border-radius:6px;border:1px solid var(--ln);background:var(--p2);color:var(--tx)}
.desc{padding:0 10px 8px;color:var(--mu);font-size:11.5px}
.list{overflow-y:auto;flex:1}.row{display:grid;grid-template-columns:1fr auto auto;gap:6px;padding:7px 10px;cursor:pointer;align-items:center}
.row:hover{background:var(--p2)}.row.on{background:var(--p3)}.row .s{font-weight:600}.row .m{grid-column:1/4;font-size:11.5px;color:var(--mu)}
.row .r{text-align:right;min-width:62px}
.bar{display:inline-block;height:6px;border-radius:3px;vertical-align:middle}
.chd{display:flex;align-items:center;gap:22px;padding:8px 16px;border-bottom:1px solid var(--ln);flex-wrap:wrap}
.chd .sym{font-size:18px;font-weight:700}.chd .px{font-size:20px;font-weight:700}.kv{display:flex;flex-direction:column}.kv span:first-child{color:var(--mu);font-size:11px}
.tfs{display:flex;gap:2px;padding:6px 12px;border-bottom:1px solid var(--ln);align-items:center}.tfs button{background:none;border:0;padding:4px 9px;border-radius:4px;color:var(--mu)}
.tfs button.on{color:var(--tx);background:var(--p3)}.tfs .lg{margin-left:auto;color:var(--mu);font-size:11.5px}
#chart{flex:1;min-height:320px;position:relative}
.side{overflow-y:auto;padding:12px 14px}.side h4{margin:14px 0 8px;font-size:13px;color:var(--mu);font-weight:600;text-transform:uppercase;letter-spacing:.03em}
.box{background:var(--p2);border-radius:8px;padding:10px 12px;margin-bottom:10px}
.tag{display:inline-block;padding:2px 8px;border-radius:4px;font-weight:700;font-size:12px}
.tag.no{background:color-mix(in srgb,var(--dn) 18%,transparent);color:var(--dn)}.tag.ok{background:color-mix(in srgb,var(--up) 18%,transparent);color:var(--up)}
.tag.w{background:color-mix(in srgb,var(--y) 18%,transparent);color:var(--y)}
.pr{display:grid;grid-template-columns:1fr 54px;gap:4px 8px;align-items:center;margin:6px 0}.pr .t{font-size:12px}.pr .v{text-align:right;font-weight:700}
.track{grid-column:1/3;height:6px;background:var(--p3);border-radius:3px;overflow:hidden}.track i{display:block;height:100%}
.plan{border-left:3px solid var(--up)}.plan.s{border-left-color:var(--dn)}.plan table{width:100%;border-collapse:collapse}.plan td{padding:3px 0}.plan td:last-child{text-align:right}
.plan .hd{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px}
.btn{border:1px solid var(--ln);background:var(--p3);border-radius:5px;padding:4px 10px}.btn.on{border-color:var(--y);color:var(--y)}
ul{margin:4px 0;padding-left:18px}li{margin:2px 0}.warn li{color:var(--y)}.flag li{color:var(--dn);font-weight:600}
.note{font-size:11.5px;color:var(--mu)}
.load{position:absolute;inset:0;display:grid;place-items:center;color:var(--mu)}
@media (max-width:1100px){.grid{grid-template-columns:270px minmax(0,1fr)}.grid>.side{grid-column:1/3}}
@media (max-width:760px){.grid{display:block;height:auto}.pane{min-height:auto}.list{max-height:46vh}#chart{height:58vh}header{gap:10px;padding:0 10px}.st{display:none}
 .chd{gap:12px;padding:8px 12px}}
</style></head><body>
<header><div class="brand">⚡ Coin Nóng</div>
<nav><a href="/tong-hop">Tổng hợp cũ</a><a href="/coin-nong">Thống kê coin nóng</a><a href="/vang">Vàng & coin lớn</a><a href="/long-short">Long/Short</a><a href="/6-tieu-chi">6 tiêu chí</a><a href="/cau-hinh">Cấu hình</a><a href="#" id="theme">Sáng/Tối</a></nav>
<div class="st" id="st">Đang tải…</div></header>
<div class="grid">
 <section class="pane">
  <div class="tabs" id="tabs">
   <button data-t="sap_nong">Sắp nóng<small id="n_sap_nong">–</small></button>
   <button data-t="dang_nong">Đang nóng<small id="n_dang_nong">–</small></button>
   <button data-t="da_nong">Đã nóng<small id="n_da_nong">–</small></button>
   <button data-t="tin">Tin sàn<small id="n_tin">–</small></button>
   <button data-t="tat_ca">Tất cả<small id="n_tat_ca">–</small></button></div>
  <input class="srch" id="q" placeholder="Tìm coin (vd: BTC)">
  <div class="desc" id="desc"></div>
  <div class="list" id="list"></div>
 </section>
 <section class="pane">
  <div class="chd" id="chd"><span class="sym">–</span></div>
  <div class="tfs" id="tfs"><button data-f="5m">5m</button><button data-f="15m">15m</button><button data-f="1h">1h</button><button data-f="4h">4h</button><button data-f="1d">1D</button>
   <span class="lg"><span class="y">━ EMA20</span> &nbsp;<span style="color:#7b61ff">━ EMA50</span> &nbsp;<span style="color:#00b4d8">━ OI (USDT, 30 ngày)</span> &nbsp;┅ cắt lỗ / chốt lời</span></div>
  <div id="chart"><div class="load" id="cload">Chọn một coin</div></div>
 </section>
 <section class="pane side" id="side"><div class="note">Đang tải dữ liệu…</div></section>
</div>
<script>
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const P=(v,d=1)=>v==null||isNaN(v)?'–':(v*100).toFixed(d)+'%';
const SP=(v,d=1)=>v==null||isNaN(v)?'–':(v>0?'+':'')+(v*100).toFixed(d)+'%';
const fx=v=>{if(v==null||isNaN(v))return'–';const a=Math.abs(v);return(+v).toLocaleString('en-US',{minimumFractionDigits:a>=1000?1:a>=1?2:a>=0.01?4:6,maximumFractionDigits:a>=1000?1:a>=1?4:a>=0.01?5:8});};
const big=v=>v>=1e9?(v/1e9).toFixed(2)+'B':v>=1e6?(v/1e6).toFixed(1)+'M':v>=1e3?(v/1e3).toFixed(0)+'K':(+v||0).toFixed(0);
const ls={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
const U=new URLSearchParams(location.search);
let D=null,TAB=ls.get('tab')||'sap_nong',SYM=U.get('s')||ls.get('sym')||'',TF=U.get('tf')||ls.get('tf')||'1h',CT=null,lines=[],SHOW={LONG:false,SHORT:true};
const DESC={sap_nong:'Coin đi ngang hoặc tăng nhẹ (24h từ −10% đến +30%), xếp theo điểm “sắp biến động mạnh”. Kiểm chứng: báo trước biến động chứ KHÔNG báo hướng (đã thử 28 chỉ báo kể cả OI, long/short, funding – đoán hướng ~50%) – dòng dưới là xác suất tăng ≥30% / giảm ≥20% trong 24h.',
 dang_nong:'Tăng ≥30% so với 24h trước (nến 1h đã đóng), giá còn gần đỉnh. Xác suất từ 4.325 lần tăng nóng thật.',
 da_nong:'Đã tăng nóng trong 72 giờ qua và giá đã rời đỉnh – theo dõi pha giảm. “Gãy cấu trúc” = nến 1h đóng dưới đáy nến đỉnh.',tat_ca:'Mọi cặp USDT, xếp theo khối lượng 24h.',
 tin:'Tin niêm yết / hủy niêm yết của Binance trong 3 ngày qua (cập nhật mỗi phút), chỉ coin có hợp đồng vĩnh cửu. Tin HỦY NIÊM YẾT SPOT là kịch bản duy nhất có lợi thế qua kiểm chứng: SHORT vào 30–120 phút sau tin, giữ 8 giờ, cắt lỗ +15%.'};
const TT={'CÓ THỂ SHORT':'dn','CHỜ':'y','HẾT CỬA SỔ':'mu','CHỈ ĐỂ BIẾT':'mu'};
const ago=m=>m<60?m+' phút trước':m<1440?Math.floor(m/60)+' giờ '+(m%60)+' phút trước':Math.floor(m/1440)+' ngày trước';
const hm=ms=>new Date(ms).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'});
function tinRows(){return ((D&&D.tin&&D.tin.su_kien)||[]).map(e=>{const r=rowOf(e.sym)||{};return Object.assign({},r,e,{gia:r.gia??e.gia,pct24:r.pct24??0});});}
function th(){const t=ls.get('theme');if(t)document.documentElement.dataset.theme=t;}th();
$('#theme').onclick=e=>{e.preventDefault();const cur=document.documentElement.dataset.theme||'dark';
 const n=cur==='light'?'dark':'light';document.documentElement.dataset.theme=n;ls.set('theme',n);if(CT){CT.remove();CT=null;loadChart(true);}};
function oiTxt(o){if(!o)return'';const tk=o.taker1;return `<br>OI 24h <b class="${o.oi24>=0?'up':'dn'}">${SP(o.oi24,0)}</b>`+
 (tk!=null?` · mua/bán CĐ <b class="${tk>=1.05?'up':tk<=0.95?'dn':''}">${tk.toFixed(2)}</b>`:'')+(o.glob!=null?` · TK long/short ${o.glob.toFixed(2)}`:'');}
function metric(t,r){
 if(t==='tin')return `<span class="${TT[r.trang_thai]||'mu'}"><b>${esc(r.trang_thai)}</b></span> · ${esc(r.ten_loai)} · ${ago(r.phut)}`;
 if(t==='sap_nong'){const x=r.xs||{};const w1=Math.min(100,x.tang30*400),w2=Math.min(100,x.giam20*300);
  return `<span class="up">↑30% ${P(x.tang30)}</span> · <span class="dn">↓20% ${P(x.giam20)}</span> · nhóm top ${(100-(x.phan_vi||[0])[0]*100).toFixed(1)}%`;}
 if(t==='dang_nong')return `<span class="${/KHÔNG/.test(r.ket_luan)?'dn':'y'}">${esc(r.ket_luan)}</span> · còn tăng ≥50%: ${P((r.lich_su||{}).tang_them_50,0)}${oiTxt(r.oi)}`;
 if(t==='da_nong')return `${r.gio_tu_su_kien}h trước tăng ${SP(r.tang_luc_nong,0)} · cách đỉnh ${SP(r.cach_dinh,0)}${r.gay_cau_truc?' · <span class="dn">gãy cấu trúc</span>':''}${oiTxt(r.oi)}`;
 return `Vol ${big(r.vol24)} · funding ${(r.funding*100).toFixed(4)}%`;}
function renderList(){if(!D)return;const q=$('#q').value.trim().toUpperCase();
 for(const t of ['sap_nong','dang_nong','da_nong','tat_ca'])$('#n_'+t).textContent=(D[t]||[]).length;
 const TR=tinRows(),nsh=TR.filter(e=>e.trang_thai==='CÓ THỂ SHORT'||e.trang_thai==='CHỜ').length;$('#n_tin').innerHTML=nsh?`<b class="dn">${nsh} cơ hội</b>`:TR.length;
 $$('#tabs button').forEach(b=>b.classList.toggle('on',b.dataset.t===TAB));$('#desc').textContent=DESC[TAB];
 let rs=(TAB==='tin'?TR:(D[TAB]||[])).filter(r=>!q||r.sym.includes(q));if(q&&!rs.length)rs=(D.tat_ca||[]).filter(r=>r.sym.includes(q));
 $('#list').innerHTML=rs.length?rs.slice(0,300).map(r=>`<div class="row ${r.sym===SYM?'on':''}" data-s="${r.sym}"><span class="s">${esc(r.sym.replace(/USDT$/,''))}<span class="mu">/USDT</span></span>
  <span class="r num">${fx(r.gia)}</span><span class="r num ${r.pct24>=0?'up':'dn'}">${r.pct24>=0?'+':''}${(+r.pct24).toFixed(2)}%</span><span class="m">${metric(TAB,r)}</span></div>`).join('')
  :`<div class="desc" style="padding:16px 10px">${TAB==='tin'?esc((D.tin&&D.tin.msg)||'')+' – chưa có tin niêm yết/hủy niêm yết nào trong 3 ngày qua với coin có hợp đồng vĩnh cửu.':D.chua_co?'Đang tải dữ liệu lần đầu (khoảng 2–3 phút)…':'Hiện không có coin nào trong danh sách này.'}</div>`;}
$('#tabs').onclick=e=>{const b=e.target.closest('button');if(!b)return;TAB=b.dataset.t;ls.set('tab',TAB);renderList();};
$('#q').oninput=renderList;
$('#list').onclick=e=>{const r=e.target.closest('.row');if(r)pick(r.dataset.s);};
async function loadData(){try{D=await(await fetch('/api/san')).json();}catch(e){$('#st').textContent='Mất kết nối phần mềm';return;}
 $('#st').textContent=D.message||'';renderList();
 if(!SYM){const f=(D.dang_nong[0]||D.sap_nong[0]||D.tat_ca[0]||{}).sym||'BTCUSDT';pick(f);}else if(!CT&&D.tat_ca&&D.tat_ca.length)pick(SYM);
 if(SYM)header();}
function rowOf(s){if(!D)return null;for(const t of ['dang_nong','da_nong','sap_nong','tat_ca']){const r=(D[t]||[]).find(x=>x.sym===s);if(r)return r;}return null;}
function header(){const r=rowOf(SYM)||{};const c=r.pct24>=0?'up':'dn';
 $('#chd').innerHTML=`<span class="sym">${esc(SYM.replace(/USDT$/,''))}<span class="mu">/USDT Vĩnh cửu</span></span><span class="px num ${c}" id="px">${fx(r.gia)}</span>
 <div class="kv"><span>Thay đổi 24h</span><span class="num ${c}">${r.pct24>=0?'+':''}${(+r.pct24||0).toFixed(2)}%</span></div>
 <div class="kv"><span>KL 24h (USDT)</span><span class="num">${big(r.vol24)}</span></div>
 <div class="kv"><span>Funding</span><span class="num ${r.funding>=0.0005?'dn':''}">${((r.funding||0)*100).toFixed(4)}%</span></div>
 <a class="btn" style="margin-left:auto" target="_blank" rel="noopener" href="https://www.binance.com/vi/futures/${encodeURIComponent(SYM)}">Mở trên sàn ↗</a>`;}
function pick(s){SYM=s;ls.set('sym',s);history.replaceState(null,'','?s='+s+'&tf='+TF);renderList();header();loadChart(true);loadSide();}
$('#tfs').onclick=e=>{const b=e.target.closest('button');if(!b)return;TF=b.dataset.f;ls.set('tf',TF);history.replaceState(null,'','?s='+SYM+'&tf='+TF);loadChart(true);};
// ---------------------------------------------------------------- biểu đồ nến
let cs,vs,e20,e50,lastT=0;const TZ=-new Date().getTimezoneOffset()*60;
function css(v){return getComputedStyle(document.documentElement).getPropertyValue(v).trim();}
function mk(){const el=$('#chart');CT=LightweightCharts.createChart(el,{autoSize:true,layout:{background:{color:css('--p1')},textColor:css('--mu'),fontSize:11},
 grid:{vertLines:{color:css('--p2')},horzLines:{color:css('--p2')}},rightPriceScale:{borderColor:css('--ln')},timeScale:{borderColor:css('--ln'),timeVisible:true,secondsVisible:false},
 crosshair:{mode:0}});
 cs=CT.addCandlestickSeries({upColor:css('--up'),downColor:css('--dn'),borderVisible:false,wickUpColor:css('--up'),wickDownColor:css('--dn'),priceFormat:{type:'price',precision:6,minMove:0.000001}});
 vs=CT.addHistogramSeries({priceScaleId:'vol',priceFormat:{type:'volume'}});CT.priceScale('vol').applyOptions({scaleMargins:{top:0.82,bottom:0}});
 e20=CT.addLineSeries({color:css('--y'),lineWidth:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
 e50=CT.addLineSeries({color:'#7b61ff',lineWidth:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
 ois=CT.addLineSeries({color:'#00b4d8',lineWidth:2,priceScaleId:'oi',priceLineVisible:false,lastValueVisible:true,title:'OI',priceFormat:{type:'volume'}});
 CT.priceScale('oi').applyOptions({scaleMargins:{top:0.62,bottom:0.2},visible:false});}
let ois=null;
async function loadOI(){if(!SYM||!ois)return;const s=SYM,tf=TF;let d;try{d=await(await fetch(`/api/oi?s=${s}&tf=${tf}&limit=500`)).json();}catch(e){return;}
 if(s!==SYM||tf!==TF)return;ois.setData(Array.isArray(d)?d.filter(x=>x[1]!=null).map(x=>({time:x[0]/1000+TZ,value:x[1]})):[]);}
function emaS(d,n){const k=2/(n+1);let e=null;return d.map(x=>{e=e==null?x.close:e+k*(x.close-e);return{time:x.time,value:e};});}
function prec(p){const a=Math.abs(p);const d=a>=1000?1:a>=1?(a>=100?2:4):a>=0.01?5:a>=0.0001?7:8;return{type:'price',precision:d,minMove:Math.pow(10,-d)};}
async function loadChart(full){if(!SYM)return;$('#cload')&&($('#cload').textContent='Đang tải biểu đồ…');
 let k;try{k=await(await fetch(`/api/nen?s=${SYM}&tf=${TF}&limit=${full?600:3}`)).json();}catch(e){return;}
 if(!Array.isArray(k)||!k.length){if($('#cload'))$('#cload').textContent=(k&&k.error)||'Không có dữ liệu';return;}
 $$('#tfs button').forEach(b=>b.classList.toggle('on',b.dataset.f===TF));
 const d=k.map(x=>({time:x[0]/1000+TZ,open:x[1],high:x[2],low:x[3],close:x[4],v:x[5]}));
 if(full){if(!CT)mk();$('#cload')&&$('#cload').remove();cs.applyOptions({priceFormat:prec(d[d.length-1].close)});
  cs.setData(d);vs.setData(d.map(x=>({time:x.time,value:x.v,color:x.close>=x.open?'rgba(14,203,129,.35)':'rgba(246,70,93,.35)'})));
  e20.setData(emaS(d,20));e50.setData(emaS(d,50));ois.setData([]);loadOI();CT.timeScale().scrollToRealTime();window._D=d;}
 else if(window._D){for(const x of d){const L=window._D;if(x.time>=L[L.length-1].time){if(x.time===L[L.length-1].time)L[L.length-1]=x;else L.push(x);
  cs.update(x);vs.update({time:x.time,value:x.v,color:x.close>=x.open?'rgba(14,203,129,.35)':'rgba(246,70,93,.35)'});}}
  e20.setData(emaS(window._D,20));e50.setData(emaS(window._D,50));}
 const last=d[d.length-1].close;const px=$('#px');if(px)px.textContent=fx(last);document.title=fx(last)+' '+SYM.replace(/USDT$/,'')+' – Coin Nóng';drawLines();}
function drawLines(){if(!cs||!S)return;lines.forEach(l=>cs.removePriceLine(l));lines=[];const kh=S.ke_hoach||{};
 const add=(p,c,t,st=2)=>lines.push(cs.createPriceLine({price:p,color:c,lineWidth:1,lineStyle:st,axisLabelVisible:true,title:t}));
 if(S.dinh24)add(S.dinh24,css('--mu'),'Đỉnh 24h',1);
 const tp=tinRows().find(e=>e.sym===SYM&&e.ke_hoach);if(tp){add(tp.ke_hoach.sl,css('--dn'),'Tin: SL short',0);}
 for(const side of ['LONG','SHORT'])if(SHOW[side]&&kh[side]){const p=kh[side];add(p.sl,css('--dn'),side+' SL');if(p.tp2)add(p.tp2,css('--up'),side+' TP 2R');}}
// ---------------------------------------------------------------- phân tích bên phải
let S=null;
function prob(t,v,base,col){return `<div class="pr"><span class="t">${t}${base!=null?` <span class="mu">(bình thường ${P(base)})</span>`:''}</span><span class="v ${col}">${P(v)}</span>
 <div class="track"><i style="width:${Math.min(100,(v||0)*100)}%;background:var(--${col})"></i></div></div>`;}
function lists(c,w){return (c&&c.length?`<ul class="flag">${c.map(x=>`<li>⛔ ${esc(x)}</li>`).join('')}</ul>`:'')+(w&&w.length?`<ul class="warn">${w.map(x=>`<li>⚠ ${esc(x)}</li>`).join('')}</ul>`:'');}
function infoBox(i){if(!i)return `<div class="box"><span class="tag w">KHÔNG TRONG DANH SÁCH</span><div class="note" style="margin-top:6px">Coin này hiện không sắp/đang/đã tăng nóng (hoặc chưa đủ 30 ngày dữ liệu để chấm điểm).</div></div>`;
 if(i.danh_sach==='sap_nong'){const x=i.xs||{},f=i.dac_trung||{};return `<div class="box"><span class="tag w">SẮP BIẾN ĐỘNG MẠNH · top ${(100-x.phan_vi[0]*100).toFixed(1)}%</span>
  <div class="note" style="margin:6px 0">Trong ${x.n?.toLocaleString('en-US')} lần có điểm tương tự (07/2025–11/2026), trong 24h sau đó:</div>
  ${prob('Giá tăng thêm ≥ 30%',x.tang30,x.goc_tang30,'up')}${prob('Giá giảm ≥ 20%',x.giam20,x.goc_giam20,'dn')}${prob('Tăng ≥ 10% (chạm)',x.tang10,null,'up')}${prob('Giảm ≥ 10% (chạm)',x.giam10,null,'dn')}
  <div class="note">Trung vị biến động 24h: <b>${SP(x.r24_tv)}</b> · trung bình ${SP(x.r24_tb)}. Giai đoạn 2024-01..2025-06: tăng ≥30% ${P(x.trong_mau_tang30)}, giảm ≥20% ${P(x.trong_mau_giam20)}.</div>
  <div class="note" style="margin-top:6px">Đặc điểm: tăng 4h ${SP(f.tang4h)} · 24h ${SP(f.tang24)} · 7 ngày ${SP(f.tang7d)} · volume 4h gấp ${(+f.vol4x).toFixed(1)}× · biên độ 72h ${P(f.bien_do72h,0)} · mua chủ động 4h ${P(f.mua_chu_dong4h,0)} · cách đỉnh 30 ngày ${SP(f.cach_dinh30d,0)}</div>
  <div class="box" style="background:var(--p3);margin:8px 0 0"><b>Hướng: CHƯA XÁC ĐỊNH ĐƯỢC.</b> <span class="note">Đã kiểm chứng 28 chỉ báo (giá, khối lượng, lực mua chủ động, OI, tỷ lệ long/short top trader và toàn thị trường, funding) trên 238 nghìn lần “sắp biến động”: mô hình tốt nhất đoán đúng hướng ~50% ngoài mẫu – như tung đồng xu; long hay short theo nó đều lỗ sau phí. Chờ giá phá đỉnh 24h rồi mới long cũng đã thử: vẫn lỗ. Nếu vẫn vào lệnh, giữ rủi ro nhỏ (≤1% vốn) và luôn đặt cắt lỗ.</span></div>
  ${lists([],i.canh_bao)}</div>`;}
 if(i.danh_sach==='dang_nong'){const l=i.lich_su||{},f=i.dac_trung||{};return `<div class="box"><span class="tag ${/KHÔNG/.test(i.ket_luan)?'no':'w'}">ĐANG NÓNG ${SP(f.tang24,0)} · ${esc(i.ket_luan)}</span>
  ${lists(i.co_cam,i.canh_bao)}<div class="note" style="margin:6px 0">Trong ${i.so_mau} lần tăng nóng tương tự:</div>
  ${prob('Giá thấp hơn sau 72h',l.giam_72h,null,'dn')}${prob('Còn tăng thêm ≥ 20% trong 72h',l.tang_them_20,null,'up')}${prob('Còn tăng thêm ≥ 50% trong 72h',l.tang_them_50,null,'up')}
  <div class="note">Trung vị: 24h ${SP(l.trungvi_24h)} · 72h ${SP(l.trungvi_72h)} · 7 ngày ${SP(l.trungvi_7d)}. Nếu short, xác suất giá chạm cắt lỗ gợi ý trong 72h: <b class="dn">${P((i.neu_short||{}).xac_suat_cham_sl_72h,0)}</b>.</div></div>`;}
 const l=i.lich_su||{};return `<div class="box"><span class="tag ${i.gay_cau_truc?'no':'w'}">ĐÃ NÓNG ${i.gio_tu_su_kien}h trước · cách đỉnh ${SP(i.cach_dinh,0)}</span>
  <div class="note" style="margin:6px 0">Tăng ${SP(i.tang_luc_nong,0)} lúc nóng; so với giá lúc đó: ${SP(i.so_voi_luc_nong)}. ${i.gay_cau_truc?'<b class="dn">Đã gãy cấu trúc 1h</b> (cạn đà).':'Chưa gãy cấu trúc 1h.'}</div>
  ${lists([],i.canh_bao)}<div class="note">Trong ${i.so_mau} lần tăng nóng tương tự (tính từ lúc nóng):</div>
  ${prob('Giá thấp hơn sau 72h',l.giam_72h,null,'dn')}${prob('Giá thấp hơn sau 7 ngày',l.giam_7d,null,'dn')}${prob('Còn tăng thêm ≥ 20% trong 72h',l.tang_them_20,null,'up')}
  <div class="note">Trung vị 72h ${SP(l.trungvi_72h)} · 7 ngày ${SP(l.trungvi_7d)}.</div></div>`;}
function tinBox(s){const ev=tinRows().filter(e=>e.sym===s);if(!ev.length)return'';const K=(D.tin||{}).kiem_chung||{},Q=K.quy_tac||{};
 const st=x=>x?`TB <b class="${x.tb>0?'up':'dn'}">${x.tb>0?'+':''}${x.tb}%</b>/lệnh, thắng ${x.thang}%, ${x.n} lệnh / ${x.so_tin} tin, khoảng tin cậy 90% [${x.ktc90[0]}%, ${x.ktc90[1]}%]`:'–';
 return ev.map(e=>{const p=e.ke_hoach,v=K.vao_60||{};return `<div class="box plan s"><div class="hd"><b class="${TT[e.trang_thai]||''}">📰 ${esc(e.ten_loai)} · ${esc(e.trang_thai)}</b><span class="mu">${ago(e.phut)}</span></div>
 <div class="note" style="margin:4px 0">${e.link?`<a class="y" target="_blank" rel="noopener" href="${esc(e.link)}">${esc(e.tieu_de)} ↗</a>`:esc(e.tieu_de)}</div>
 <div style="margin:6px 0">${esc(e.huong_dan)}</div>
 ${e.loai==='HUY_SPOT'?`<div class="note">Cửa sổ vào: <b>${hm(e.vao_tu_ms)} – ${hm(e.vao_den_ms)}</b></div>`:''}
 ${p?`<table class="num"><tr><td class="mu">Giá vào (hiện tại)</td><td>${fx(p.vao)}</td></tr><tr><td class="mu">Cắt lỗ</td><td class="dn">${fx(p.sl)} (+${p.sl_pct}%)</td></tr>
 <tr><td class="mu">Thoát lệnh</td><td>sau ${p.giu_gio} giờ (~${hm(p.thoat_luc_ms)}), không đặt chốt lời</td></tr>
 <tr><td class="mu">Giá trị lệnh (mất ${S&&S.rui_ro_pct||1}% vốn nếu chạm cắt lỗ)</td><td>${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT</td></tr>
 <tr><td class="mu">Đòn bẩy tối đa an toàn</td><td>x${p.don_bay_toi_da}</td></tr></table>`:''}
 ${e.loai==='HUY_SPOT'?`<div class="note" style="margin-top:6px"><b>Kiểm chứng</b> (short vào 60 phút sau tin, giữ ${Q.giu_gio} giờ, cắt lỗ +${Q.sl_pct}%, đã trừ phí + funding):<br>
 • ${esc((K.giai_doan||{}).trong_mau)}: ${st(v.trong_mau)}<br>• ${esc((K.giai_doan||{}).ngoai_mau)}: ${st(v.ngoai_mau)}<br>
 Vào sau 30 phút: ${st(K.vao_30)}. Vào sau 120 phút: ${st(K.vao_120)}.<br>
 <b>Mẫu nhỏ</b> (24 tin) – lợi thế có thật trong quá khứ nhưng chưa chắc lặp lại; khoảng 1/10 lệnh chạm cắt lỗ. Giữ rủi ro ≤1% vốn.</div>`:''}</div>`;}).join('');}
function lmbBox(L){if(!L)return'';if(L.loi)return `<div class="box note">OI & lực mua bán: ${esc(L.loi)}</div>`;const c=L.chi_so||{},N=L.nhom||{};
 const row=(k,lab,val,cls,help)=>{const g=N[k];return `<tr><td class="mu" title="${esc(help||'')}">${lab}</td><td style="text-align:right" class="${cls||''}">${val}</td></tr>`+
  (g?`<tr><td colspan="2" style="font-size:11px;padding:0 0 5px;text-align:right" class="mu">lịch sử nhóm ${g.nhom}/5: giá thấp hơn sau 72h <b class="dn">${P(g.tat_ca.giam72,0)}</b> · còn tăng ≥20% <b class="up">${P(g.tat_ca.squeeze20,0)}</b></td></tr>`:'');};
 const r2=v=>v==null?'–':(+v).toFixed(2);
 return `<div class="box"><div style="display:flex;justify-content:space-between;margin-bottom:4px"><b>OI & lực mua bán</b><span class="mu">5 phút · Binance</span></div><table class="num" style="width:100%">
 ${row('oi_usdt','OI hiện tại',big(c.oi_usdt)+' USDT','','Tổng giá trị hợp đồng đang mở')}
 ${row('oi4','OI thay đổi 4h',SP(c.oi4),c.oi4>=0?'up':'dn','Tính theo số hợp đồng (không bị ảnh hưởng bởi giá)')}
 ${row('oi24','OI thay đổi 24h',SP(c.oi24),c.oi24>=0?'up':'dn')}
 ${row('oiv_vol','OI / khối lượng 24h',c.oiv_vol==null?'–':(c.oiv_vol*100).toFixed(0)+'%','','Cao = nhiều vị thế đòn bẩy so với lượng giao dịch')}
 ${row('taker1','Mua/bán chủ động 1h',r2(c.taker1),c.taker1>=1.05?'up':c.taker1<=0.95?'dn':'','>1: lệnh market mua nhiều hơn bán')}
 ${row('taker4','Mua/bán chủ động 4h',r2(c.taker4),c.taker4>=1.05?'up':c.taker4<=0.95?'dn':'')}
 ${row('top','Top trader long/short (vị thế)',r2(c.top)+(c.top_d24!=null?` <span class="mu">(${c.top_d24>=0?'+':''}${r2(c.top_d24)}/24h)</span>`:''),'','Tỷ lệ vị thế long/short của 20% tài khoản lớn nhất')}
 ${row('glob','Tài khoản long/short',r2(c.glob)+(c.glob_long_pct!=null?` <span class="mu">(${P(c.glob_long_pct,0)} long)</span>`:''),'','Toàn bộ tài khoản đang có vị thế')}
 ${row('glob_d24','… thay đổi 24h',c.glob_d24==null?'–':(c.glob_d24>=0?'+':'')+r2(c.glob_d24))}
 </table>${(L.nhan_dinh||[]).length?`<ul class="warn" style="margin:6px 0">${L.nhan_dinh.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:''}
 <div class="note">${L.nhom?'Dòng nhỏ dưới mỗi chỉ số: trong 4.321 lần tăng nóng 2024–2026, nhóm có chỉ số tương tự (chia 5 nhóm từ thấp đến cao) sau 72h giá thấp hơn bao nhiêu % số lần, và còn tăng thêm ≥20% bao nhiêu %. ':''}
 <b>Kiểm chứng:</b> OI tăng mạnh và đám đông nghiêng long đi cùng khả năng giá thấp hơn sau 72h cao hơn một chút (≈60–65% → 71–73%), nhưng <b>short theo các chỉ số này vẫn không có lãi ổn định sau phí</b> (−0,25 đến +0,06R/lệnh). Dùng để hiểu lực mua bán, không phải tín hiệu.</div></div>`;}
function plan(side,p,kc){if(!p)return'';const s=side==='SHORT',nong=S.info&&S.info.danh_sach!=='sap_nong';return `<div class="box plan ${s?'s':''}"><div class="hd"><b class="${s?'dn':'up'}">Kịch bản ${side}</b>
 <button class="btn ${SHOW[side]?'on':''}" data-show="${side}">${SHOW[side]?'Ẩn':'Hiện'} trên biểu đồ</button></div><table class="num">
 <tr><td class="mu">Giá vào (hiện tại)</td><td>${fx(p.vao)}</td></tr><tr><td class="mu">Cắt lỗ</td><td class="dn">${fx(p.sl)} (${p.sl_pct.toFixed(1)}%)</td></tr>
 <tr><td class="mu">Chốt lời 1,5R / 2R / 3R</td><td class="up">${fx(p.tp1)} / ${fx(p.tp2)} / ${fx(p.tp3)}</td></tr>
 <tr><td class="mu">Giá trị lệnh (mất ${S.rui_ro_pct}% vốn ${S.von} USDT)</td><td>${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT</td></tr>
 <tr><td class="mu">Đòn bẩy tối đa an toàn</td><td>x${p.don_bay_toi_da}</td></tr></table>
 ${p.qua_xa?'<div class="tag no" style="margin-top:4px">Cắt lỗ xa hơn 25% – không nên vào</div>':''}
 <div class="note" style="margin-top:4px">${s?(nong?'Cắt lỗ trên đỉnh 24h + 2 ATR(1h)':'Cắt lỗ trên giá vào 2 ATR(1h)'):'Cắt lỗ dưới giá vào 2 ATR(1h)'} · Kiểm chứng “${esc(kc.ten)}”: ${esc(kc.trong_mau)} (2024-01..2025-06), ${esc(kc.ngoai_mau)} (2025-07..nay) – <b>chưa có lợi thế</b>.</div></div>`;}
async function loadSide(){if(!SYM)return;const s=SYM;let d;try{d=await(await fetch('/api/san/coin?s='+s)).json();}catch(e){return;}if(s!==SYM)return;S=d;
 const kh=d.ke_hoach||{},kc=d.kiem_chung||{};
 $('#side').innerHTML=`<h4 style="margin-top:0">Nhận định ${esc(s.replace(/USDT$/,''))}</h4>${tinBox(s)}${infoBox(d.info)}${lmbBox(d.luc_mua_ban)}
 <h4>Kịch bản vào lệnh</h4>${plan('LONG',kh.LONG,kc.LONG||{})}${plan('SHORT',kh.SHORT,kc.SHORT||{})}
 <div class="box note"><b>Đọc trước khi vào lệnh.</b> Kiểm chứng trên mọi cặp USDT 2024–2026, kể cả coin đã hủy niêm yết, có phí, trượt giá và funding thật:
 chọn coin “sắp nóng” rồi long, hay short coin đã nóng, đều <b>lỗ trung bình</b> sau phí. Danh sách giúp bạn biết coin nào sắp/đang biến động mạnh và rủi ro của nó, không phải tín hiệu chắc thắng.
 Ngoại lệ duy nhất còn lợi thế sau kiểm chứng: <b>short sau tin hủy niêm yết spot</b> (tab “Tin sàn”, mẫu nhỏ). Không short khi funding ≥ 0,05% hoặc volume 24h &lt; 20 triệu USDT. Phần mềm không đặt lệnh.<br><br>Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</div>
 <div class="note">Biểu đồ: TradingView Lightweight Charts™ (Apache 2.0).</div>`;
 drawLines();}
$('#side').onclick=e=>{const b=e.target.closest('[data-show]');if(!b)return;SHOW[b.dataset.show]=!SHOW[b.dataset.show];b.classList.toggle('on');b.textContent=(SHOW[b.dataset.show]?'Ẩn':'Hiện')+' trên biểu đồ';drawLines();};
loadData();setInterval(loadData,30000);setInterval(()=>loadChart(false),5000);setInterval(loadSide,60000);setInterval(loadOI,60000);
if(SYM)setTimeout(()=>{if(!CT)pick(SYM)},300);
</script></body></html>"""
