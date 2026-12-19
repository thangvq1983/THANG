# -*- coding: utf-8 -*-
"""Giao diện Coin Nóng (một trang, 4 màn hình): Giao dịch · Scalping · Kiểm chứng · Cài đặt."""

PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Coin Nóng</title>
<link rel="icon" href="/static/icon.png">
<script src="/static/lwc.js"></script>
<style>
:root{--bg:#0b0e11;--p1:#14171b;--p2:#1b1f24;--p3:#252a31;--p4:#2f353d;--tx:#eaecef;--mu:#8b94a3;--up:#0ecb81;--dn:#f6465d;--y:#f0b90b;--ln:#262b33;--ac:#3b82f6;--sh:0 1px 2px rgba(0,0,0,.4)}
:root[data-theme="light"]{--bg:#eef0f3;--p1:#fff;--p2:#f6f7f9;--p3:#eceef1;--p4:#dfe2e7;--tx:#181a20;--mu:#6b7380;--up:#03a66d;--dn:#d9304e;--y:#c99400;--ln:#e3e6ea;--sh:0 1px 3px rgba(20,30,50,.08)}
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{background:var(--bg);color:var(--tx);font:13px/1.45 "Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif;overflow:hidden}
a{color:inherit;text-decoration:none}button,input,select{font:inherit;color:inherit}button{cursor:pointer}
.num{font-variant-numeric:tabular-nums}.up{color:var(--up)}.dn{color:var(--dn)}.mu{color:var(--mu)}.y{color:var(--y)}
::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-thumb{background:var(--p4);border-radius:8px}::-webkit-scrollbar-track{background:transparent}
/* ---------- thanh trên */
.top{height:54px;display:flex;align-items:center;gap:18px;padding:0 16px;background:var(--p1);border-bottom:1px solid var(--ln)}
.brand{display:flex;align-items:center;gap:9px;font-weight:800;font-size:17px;letter-spacing:.2px;white-space:nowrap}
.brand img{width:26px;height:26px;border-radius:7px}.brand span{color:var(--y)}.brand small{color:var(--mu);font-weight:500;font-size:11px;margin-left:2px}
.nav{display:flex;gap:4px;background:var(--p2);padding:4px;border-radius:10px}
.nav button{border:0;background:none;padding:6px 14px;border-radius:7px;color:var(--mu);font-weight:600}
.nav button.on{background:var(--p4);color:var(--tx);box-shadow:var(--sh)}
.pills{display:flex;gap:8px;margin-left:auto;align-items:center}
.pill{display:flex;gap:6px;align-items:center;padding:5px 10px;background:var(--p2);border-radius:999px;font-size:12px;white-space:nowrap}
.pill b{font-weight:700}.dot{width:8px;height:8px;border-radius:50%;background:var(--up);box-shadow:0 0 0 3px color-mix(in srgb,var(--up) 25%,transparent)}
.dot.busy{background:var(--y);box-shadow:0 0 0 3px color-mix(in srgb,var(--y) 25%,transparent);animation:p 1s infinite alternate}.dot.err{background:var(--dn)}
@keyframes p{to{opacity:.35}}#ref.spin{animation:r 1s linear infinite}@keyframes r{to{transform:rotate(360deg)}}
.ib{position:relative;border:0;background:var(--p2);width:34px;height:34px;border-radius:9px;display:grid;place-items:center;font-size:15px}
.ib:hover{background:var(--p3)}.ib .cnt{position:absolute;top:-4px;right:-4px;background:var(--dn);color:#fff;font-size:10px;font-weight:700;border-radius:999px;padding:0 5px;min-width:16px;text-align:center}
.drop{position:absolute;right:12px;top:58px;width:380px;max-height:70vh;overflow:auto;background:var(--p1);border:1px solid var(--ln);border-radius:12px;box-shadow:0 12px 32px rgba(0,0,0,.35);z-index:50;display:none}
.drop.on{display:block}.drop h5{margin:0;padding:12px 14px;border-bottom:1px solid var(--ln);font-size:13px}
.al{padding:10px 14px;border-bottom:1px solid var(--ln);cursor:pointer}.al:hover{background:var(--p2)}.al b{display:block}.al small{color:var(--mu)}
/* ---------- bố cục */
.view{display:none;height:calc(100vh - 54px)}.view.on{display:block}
.trade{display:grid;grid-template-columns:360px minmax(0,1fr) 390px;gap:8px;padding:8px;height:100%}
.card{background:var(--p1);border:1px solid var(--ln);border-radius:12px;min-height:0;display:flex;flex-direction:column;overflow:hidden}
/* danh sách */
.tabs{display:grid;grid-template-columns:repeat(6,1fr);gap:2px;padding:6px;border-bottom:1px solid var(--ln)}
.tabs button{border:0;background:none;padding:7px 0;border-radius:8px;color:var(--mu);font-weight:600;font-size:11px;line-height:1.2;white-space:nowrap}
.tabs button:hover{background:var(--p2)}.tabs button.on{background:var(--p3);color:var(--tx)}
.tabs small{display:block;font-weight:700;font-size:12px;margin-top:2px}.tabs .hot small{color:var(--y)}.tabs .alert small{color:var(--dn)}.tabs .rb small{color:var(--up)}
.srch{margin:8px 10px 6px;position:relative}.srch input{width:100%;padding:8px 10px 8px 32px;border-radius:8px;border:1px solid var(--ln);background:var(--p2);outline:none}
.srch input:focus{border-color:var(--y)}.srch:before{content:"⌕";position:absolute;left:11px;top:5px;color:var(--mu);font-size:17px}
.desc{padding:0 12px 8px;color:var(--mu);font-size:11.5px}
.list{overflow-y:auto;flex:1;padding:0 6px 6px}
.row{display:grid;grid-template-columns:1fr auto auto;gap:4px 8px;padding:8px 8px;border-radius:9px;cursor:pointer;align-items:center}
.row:hover{background:var(--p2)}.row.on{background:var(--p3)}.row .s{font-weight:700}.row .s small{color:var(--mu);font-weight:400}
.row .m{grid-column:1/4;font-size:11.5px;color:var(--mu)}.row .r{text-align:right}
.chg{display:inline-block;min-width:66px;text-align:center;padding:2px 6px;border-radius:6px;font-weight:700;font-size:12px}
.chg.up{background:color-mix(in srgb,var(--up) 15%,transparent)}.chg.dn{background:color-mix(in srgb,var(--dn) 15%,transparent)}
.empty{padding:26px 14px;text-align:center;color:var(--mu)}
/* biểu đồ */
.chd{display:flex;align-items:center;gap:24px;padding:12px 16px;border-bottom:1px solid var(--ln);flex-wrap:wrap}
.chd .sym{font-size:19px;font-weight:800}.chd .sym small{color:var(--mu);font-weight:500;font-size:12px;margin-left:4px}.chd .px{font-size:22px;font-weight:800}
.kv{display:flex;flex-direction:column}.kv span:first-child{color:var(--mu);font-size:11px}.kv span:last-child{font-weight:600}
.btn{border:1px solid var(--ln);background:var(--p2);border-radius:8px;padding:6px 12px;font-weight:600}.btn:hover{background:var(--p3)}
.btn.y{background:var(--y);border-color:var(--y);color:#181a20}.btn.y:hover{filter:brightness(1.07)}.btn.d{color:var(--dn)}.btn.on{border-color:var(--y);color:var(--y)}
.tfs{display:flex;gap:4px;padding:8px 14px;border-bottom:1px solid var(--ln);align-items:center;flex-wrap:wrap}
.tfs button{border:0;background:none;padding:4px 10px;border-radius:6px;color:var(--mu);font-weight:600}.tfs button.on{color:var(--tx);background:var(--p3)}
.lg{margin-left:auto;color:var(--mu);font-size:11.5px;display:flex;gap:12px}
#chart{flex:1;min-height:320px;position:relative}.load{position:absolute;inset:0;display:grid;place-items:center;color:var(--mu)}
/* bên phải */
.side{overflow-y:auto;padding:12px}.side h4{margin:16px 2px 8px;font-size:11.5px;color:var(--mu);font-weight:700;text-transform:uppercase;letter-spacing:.06em}
.side h4:first-child{margin-top:2px}
.box{background:var(--p2);border-radius:10px;padding:12px;margin-bottom:10px}
.bh{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px}
.tag{display:inline-block;padding:3px 9px;border-radius:6px;font-weight:700;font-size:12px}
.tag.no{background:color-mix(in srgb,var(--dn) 16%,transparent);color:var(--dn)}.tag.ok{background:color-mix(in srgb,var(--up) 16%,transparent);color:var(--up)}
.tag.w{background:color-mix(in srgb,var(--y) 16%,transparent);color:var(--y)}.tag.g{background:var(--p3);color:var(--mu)}
.pr{display:grid;grid-template-columns:1fr 58px;gap:4px 8px;align-items:center;margin:7px 0}.pr .t{font-size:12px}.pr .v{text-align:right;font-weight:700}
.track{grid-column:1/3;height:6px;background:var(--p4);border-radius:3px;overflow:hidden}.track i{display:block;height:100%;border-radius:3px}
.kl{border-radius:12px;padding:14px;margin-bottom:10px;border:1px solid var(--ln);background:var(--p2)}
.kl.short{background:linear-gradient(135deg,color-mix(in srgb,var(--dn) 22%,var(--p2)),var(--p2));border-color:color-mix(in srgb,var(--dn) 45%,transparent)}
.kl.long{background:linear-gradient(135deg,color-mix(in srgb,var(--up) 22%,var(--p2)),var(--p2));border-color:color-mix(in srgb,var(--up) 45%,transparent)}.kl.long .k2{color:var(--up)}
.kl.cam{background:linear-gradient(135deg,color-mix(in srgb,var(--dn) 10%,var(--p2)),var(--p2))}
.kl.cho{background:linear-gradient(135deg,color-mix(in srgb,var(--y) 14%,var(--p2)),var(--p2));border-color:color-mix(in srgb,var(--y) 35%,transparent)}
.kl .k1{font-size:11px;font-weight:700;letter-spacing:.08em;color:var(--mu);text-transform:uppercase;display:flex;justify-content:space-between}
.kl .k2{font-size:20px;font-weight:800;margin:6px 0 2px;line-height:1.25}.kl.short .k2{color:var(--dn)}.kl.cho .k2{color:var(--y)}
.kl .k3{font-size:12px;color:var(--mu)}
.votes{display:flex;gap:6px;margin:10px 0 4px;flex-wrap:wrap}.vt{flex:1;min-width:70px;background:var(--p1);border-radius:8px;padding:6px 8px;text-align:center}
.vt b{display:block;font-size:17px}.vt span{font-size:10.5px;color:var(--mu)}
table.sc{width:100%;border-collapse:collapse;margin-top:8px;font-size:12px}table.sc td{padding:6px 4px;border-top:1px solid var(--ln);vertical-align:top}
table.sc td:nth-child(2){text-align:right;white-space:nowrap;font-weight:600}table.sc td:nth-child(3){text-align:center;width:62px}
table.sc .ev{display:block;color:var(--mu);font-size:11px;font-weight:400}
.lean{display:inline-block;padding:2px 6px;border-radius:5px;font-size:10.5px;font-weight:800}.lean.SHORT{background:color-mix(in srgb,var(--dn) 16%,transparent);color:var(--dn)}
.lean.LONG{background:color-mix(in srgb,var(--up) 16%,transparent);color:var(--up)}.lean.CAM{background:var(--dn);color:#fff}.lean.N{background:var(--p3);color:var(--mu)}
.must{margin-top:10px;padding:9px 11px;border-radius:9px;background:var(--p1);font-size:12px;border-left:3px solid var(--y)}
.tqg{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:6px;margin:6px 0}
.tqg>div{background:var(--p3);border-radius:8px;padding:6px 8px;display:flex;flex-direction:column;gap:1px;min-width:0}
.tqg span{font-size:11px;color:var(--mu)}.tqg b{font-size:15px}.tqg small{font-size:10.5px;color:var(--mu);overflow-wrap:anywhere}
.lc{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.lc button{border:1px solid var(--ln);background:none;color:var(--tx);border-radius:14px;padding:3px 9px;font-size:11.5px;cursor:pointer}
.lc button.on{background:var(--y);color:#111;border-color:var(--y)}.lc button small{opacity:.7}
.sx{align-items:center;margin:0 0 6px}.sx>span{font-size:11.5px;margin-right:2px}
.pvl{margin-top:8px;display:flex;flex-direction:column;gap:2px}.pv{padding:6px 0;border-top:1px solid var(--ln)}
.pv>div:first-child{display:flex;justify-content:space-between;gap:8px;align-items:center}.pv .num{font-size:12px;margin-top:2px}.pv small{display:block;color:var(--mu);font-size:11px}
.qd{border-radius:10px;padding:10px 12px;margin-bottom:10px;display:flex;flex-direction:column;gap:3px;border:2px solid var(--ln)}
.qd span{font-size:12px;color:var(--mu)}.qd b{font-size:20px}.qd small{font-size:12px;color:var(--mu)}
.qd.short{border-color:var(--dn)}.qd.short b{color:var(--dn)}.qd.long{border-color:var(--up)}.qd.long b{color:var(--up)}
.qd.cam b{color:var(--dn)}.qd.cho b{color:var(--y)}
.lv{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;margin-top:5px;font-size:12px;color:var(--fg)}.lv>span:nth-child(odd){color:var(--mu)}
.row.lr{border:1px solid var(--p3);margin-bottom:6px}.row.lr.vao{border-color:color-mix(in srgb,var(--y) 55%,transparent)}
.klb{display:inline-block;padding:1px 6px;border-radius:5px;font-size:10.5px;font-weight:800;margin-right:4px}
.klb.short{background:var(--dn);color:#fff}.klb.long{background:var(--up);color:#fff}.klb.cam{background:color-mix(in srgb,var(--dn) 16%,transparent);color:var(--dn)}.klb.cho{background:color-mix(in srgb,var(--y) 18%,transparent);color:var(--y)}.klb.dung{background:var(--p3);color:var(--mu)}
.plan{border-left:3px solid var(--up)}.plan.s{border-left-color:var(--dn)}
table.t{width:100%;border-collapse:collapse}table.t td{padding:4px 0;vertical-align:top}table.t td:last-child{text-align:right}
.sub td{font-size:11px;color:var(--mu);padding:0 0 6px!important}
ul{margin:6px 0;padding-left:18px}li{margin:3px 0}.warn li{color:var(--y)}.flag li{color:var(--dn);font-weight:600}
.note{font-size:11.5px;color:var(--mu)}
.disc{font-size:11.5px;color:var(--mu);padding:10px 12px;border:1px dashed var(--ln);border-radius:10px}
/* trang Kiểm chứng / Cài đặt */
.page{height:100%;overflow-y:auto;padding:22px}.wrap{max-width:1180px;margin:0 auto}
.page h2{margin:0 0 4px;font-size:22px}.lead{color:var(--mu);margin:0 0 18px;max-width:860px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}.kcg{grid-template-columns:repeat(auto-fit,minmax(520px,1fr))}
.pc{background:var(--p1);border:1px solid var(--ln);border-radius:14px;padding:18px}.pc h3{margin:0 0 4px;font-size:15px;display:flex;align-items:center;gap:8px}
.pc .lead{margin-bottom:12px;font-size:12.5px}
.verdict{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border-radius:10px;margin-top:12px;font-size:12.5px}
.verdict.no{background:color-mix(in srgb,var(--dn) 10%,transparent)}.verdict.ok{background:color-mix(in srgb,var(--up) 10%,transparent)}
.verdict.w{background:color-mix(in srgb,var(--y) 10%,transparent)}
table.d{width:100%;border-collapse:collapse;font-size:12.5px}table.d th{color:var(--mu);font-weight:600;text-align:right;padding:6px 6px;border-bottom:1px solid var(--ln);font-size:11.5px}
table.d td{padding:7px 6px;border-bottom:1px solid var(--ln);text-align:right;white-space:nowrap}table.d td:first-child{white-space:normal;min-width:170px}table.d th:first-child,table.d td:first-child{text-align:left}
.big{font-size:26px;font-weight:800}.stat{display:flex;gap:26px;flex-wrap:wrap;margin:6px 0 4px}.stat div span{display:block;color:var(--mu);font-size:11.5px}
.f{display:grid;grid-template-columns:150px 1fr;gap:10px 16px;align-items:center}.f label{color:var(--mu)}
.f input[type=text],.f input[type=number],.f input[type=password]{width:100%;padding:8px 10px;border-radius:8px;border:1px solid var(--ln);background:var(--p2);outline:none}
.f input:focus{border-color:var(--y)}
.sw{display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid var(--ln);gap:14px}.sw:last-child{border-bottom:0}
.sw span small{display:block;color:var(--mu);font-size:11.5px}
.tg{position:relative;width:42px;height:24px;flex:none}.tg input{opacity:0;width:0;height:0}.tg i{position:absolute;inset:0;background:var(--p4);border-radius:999px;transition:.15s}
.tg i:before{content:"";position:absolute;width:18px;height:18px;left:3px;top:3px;background:#fff;border-radius:50%;transition:.15s}
.tg input:checked+i{background:var(--up)}.tg input:checked+i:before{transform:translateX(18px)}
.acts{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}.msg{margin-top:10px;font-size:12.5px}
.toast{position:fixed;right:18px;bottom:18px;max-width:380px;background:var(--p1);border:1px solid var(--ln);border-left:4px solid var(--y);border-radius:10px;padding:12px 14px;box-shadow:0 12px 32px rgba(0,0,0,.35);z-index:60;display:none;cursor:pointer}
.toast.on{display:block}.toast b{display:block;margin-bottom:3px}
@media (max-width:1250px){.trade{grid-template-columns:340px minmax(0,1fr) 340px}.pills .hide2{display:none}}
@media (max-width:1050px){body{overflow:auto}.view{height:auto}.trade{grid-template-columns:290px minmax(0,1fr);height:auto}.trade>.card:nth-child(1),.trade>.card:nth-child(2){height:calc(100vh - 70px)}
 .trade>.side-card{grid-column:1/3}.pills .hide1{display:none}}
@media (max-width:720px){.trade{display:block}.trade>.card{margin-bottom:8px;height:auto!important}.list{max-height:50vh}#chart{height:56vh}.top{gap:8px;padding:0 8px}.brand small,.pills .hide1,.pills .hide2{display:none}.f{grid-template-columns:1fr}
 .top{height:auto;min-height:50px;flex-wrap:wrap;padding:6px 8px;gap:6px}.brand{font-size:15px}.brand img{width:24px;height:24px}
 .nav button{padding:6px 9px;font-size:12.5px}.pills{gap:5px}.pill{padding:4px 8px;max-width:118px}#st{overflow:hidden;text-overflow:ellipsis}.ib{width:30px;height:30px}
 .tabs{display:flex;overflow-x:auto;scrollbar-width:none}.tabs::-webkit-scrollbar{display:none}.tabs button{flex:0 0 auto;padding:7px 11px;font-size:12px}
 .list{max-height:46vh}.chd{gap:12px;padding:10px 12px}#chart{height:52vh}.page{padding:14px 10px}.grid2,.kcg{grid-template-columns:1fr}
 .pc{overflow-x:auto;padding:14px}table.d td:first-child{min-width:120px}
 .toast{left:10px;right:10px;bottom:10px;max-width:none}#totop{display:block}}
/* ---------- Scalping ---------- */
.sch{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;padding:12px 14px;background:var(--p1);border:1px solid var(--ln);border-radius:12px;margin-bottom:12px}
.sch .sy{display:flex;gap:6px;align-items:center}.sch input{width:120px;padding:7px 9px;border-radius:8px;border:1px solid var(--ln);background:var(--p2);text-transform:uppercase}
.chip{padding:5px 9px;border-radius:999px;border:1px solid var(--ln);background:var(--p2);font-size:12px;cursor:pointer}.chip.on{border-color:var(--y);color:var(--y)}
.sch .bp{font-size:24px;font-weight:800}.sch .kv{display:flex;flex-direction:column;font-size:11.5px;color:var(--mu)}.sch .kv b{font-size:13px;color:var(--tx)}
.vd{padding:7px 12px;border-radius:9px;font-weight:800;font-size:13px}.vd.duoc{background:color-mix(in srgb,var(--up) 18%,transparent);color:var(--up)}
.vd.can_than{background:color-mix(in srgb,var(--y) 18%,transparent);color:var(--y)}.vd.khong{background:color-mix(in srgb,var(--dn) 18%,transparent);color:var(--dn)}
.scg{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(300px,1fr);gap:12px;align-items:start}.scg .pc{padding:14px;margin-bottom:12px}
#schart{height:430px;border-radius:10px;overflow:hidden}
.kt{display:grid;grid-template-columns:22px 1fr;gap:3px 6px;font-size:12.5px;margin-top:6px}.kt .i{font-size:14px}.kt small{grid-column:2;color:var(--mu);margin-bottom:5px}
.ob{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums}.ob td{padding:2px 5px;position:relative}.ob td:last-child,.ob td:nth-child(2){text-align:right}
.ob .bar{position:absolute;top:1px;bottom:1px;right:0;opacity:.18;border-radius:3px}.ob .mid td{text-align:center!important;font-weight:700;padding:5px;border-top:1px solid var(--ln);border-bottom:1px solid var(--ln)}
.meter{height:9px;border-radius:9px;background:color-mix(in srgb,var(--dn) 55%,transparent);overflow:hidden;margin:5px 0}.meter>i{display:block;height:100%;background:var(--up)}
.fl{display:grid;grid-template-columns:70px 1fr 1fr;gap:4px 8px;font-size:12px;align-items:center}.fl .u{color:var(--up);text-align:right}.fl .d{color:var(--dn);text-align:right}
.tape{font-size:11.5px;font-variant-numeric:tabular-nums;margin-top:6px}.tape div{display:flex;justify-content:space-between;padding:2px 0;border-bottom:1px dashed var(--ln)}
.cc{display:grid;grid-template-columns:150px 1fr;gap:8px 12px;align-items:center;font-size:12.5px}.cc label{color:var(--mu)}
.cc input,.cc select,.nk input,.nk select{width:100%;padding:7px 9px;border-radius:8px;border:1px solid var(--ln);background:var(--p2);color:var(--tx);outline:none}
.r2{display:flex;gap:6px}.r2>*{flex:1}.r2 .btn{flex:0 0 auto;white-space:nowrap}
.seg{display:flex;gap:6px;margin:8px 0}.seg button{flex:1;padding:8px;border-radius:8px;border:1px solid var(--ln);background:var(--p2);font-weight:700;cursor:pointer}
.seg button.on.L{background:color-mix(in srgb,var(--up) 22%,transparent);border-color:var(--up);color:var(--up)}.seg button.on.S{background:color-mix(in srgb,var(--dn) 22%,transparent);border-color:var(--dn);color:var(--dn)}
.ccout{margin-top:10px;background:var(--p2);border-radius:10px;padding:10px 12px}.ccout table{width:100%;font-size:12.5px;border-collapse:collapse}.ccout td{padding:3px 0}.ccout td:last-child{text-align:right;font-weight:600}
.big{font-size:15px;font-weight:800}.stop{background:color-mix(in srgb,var(--dn) 16%,transparent);color:var(--dn);padding:10px 12px;border-radius:10px;font-weight:800;margin:8px 0}
.nk{display:grid;grid-template-columns:90px 1fr 1.4fr auto;gap:6px;margin:8px 0}.nkl{max-height:220px;overflow:auto;font-size:12px}.nkl div{display:flex;gap:8px;justify-content:space-between;padding:3px 0;border-bottom:1px dashed var(--ln)}
.hb{display:flex;align-items:flex-end;gap:2px;height:70px;margin-top:8px}.hb i{flex:1;background:var(--ac);border-radius:2px 2px 0 0;opacity:.75}.hbl{display:flex;justify-content:space-between;font-size:10px;color:var(--mu)}
@media (max-width:900px){.scg{grid-template-columns:minmax(0,1fr)}.scg .tfs{flex-wrap:wrap}.scg .grid2{grid-template-columns:minmax(0,1fr)}.sch .sy{flex-wrap:wrap}#schart{height:56vh}.cc{grid-template-columns:1fr}.nk{grid-template-columns:1fr 1fr}.sch .bp{font-size:20px}}
#totop{display:none;position:fixed;right:12px;bottom:14px;z-index:55;border:0;border-radius:999px;padding:9px 14px;background:var(--y);color:#111;font-weight:700;box-shadow:0 6px 18px rgba(0,0,0,.3)}
</style></head><body>
<div class="top">
 <div class="brand"><img src="/static/icon.png" alt=""><div>Coin <span>Nóng</span><small id="ver"></small></div></div>
 <div class="nav" id="nav"><button data-v="trade" class="on">Giao dịch</button><button data-v="sc">⚡ Scalping</button><button data-v="kc">Kiểm chứng</button><button data-v="cd">Cài đặt</button></div>
 <div class="pills">
  <div class="pill hide1" title="Bitcoin 24h">BTC <b id="btc" class="num">–</b></div>
  <div class="pill hide2" title="Số coin đang theo dõi"><span class="mu">Theo dõi</span> <b id="nsym">–</b></div>
  <div class="pill" title="Trạng thái cập nhật"><span class="dot" id="dot"></span><span id="st" class="mu">Đang khởi động…</span></div>
  <button class="ib" id="ref" title="Cập nhật dữ liệu ngay">🔄</button>
  <button class="ib" id="bell" title="Thông báo gần đây">🔔<span class="cnt" id="bc" style="display:none">0</span></button>
  <button class="ib" id="theme" title="Sáng / Tối">🌓</button>
 </div>
</div>
<div class="drop" id="drop"><h5>Thông báo gần đây</h5><div id="alist"></div></div>

<!-- ================= GIAO DỊCH ================= -->
<div class="view on" id="v-trade"><div class="trade">
 <section class="card">
  <div class="tabs" id="tabs">
   <button data-t="lenh" class="lenh">🎯 Bảng lệnh<small id="n_lenh">–</small></button>
   <button data-t="sap_nong">Sắp nóng<small id="n_sap_nong">–</small></button>
   <button data-t="dang_nong" class="hot">Đang nóng<small id="n_dang_nong">–</small></button>
   <button data-t="da_nong">Đã nóng<small id="n_da_nong">–</small></button>
   <button data-t="giam_sau" class="rb">Giảm sâu<small id="n_giam_sau">–</small></button>
   <button data-t="tin" class="alert">Tin sàn<small id="n_tin">–</small></button>
   <button data-t="tat_ca">Toàn thị trường<small id="n_tat_ca">–</small></button></div>
  <div class="srch"><input id="q" placeholder="Tìm coin, ví dụ BTC" autocomplete="off"></div>
  <div class="desc" id="desc"></div>
  <div id="tq"></div>
  <div id="sx" class="lc sx"></div>
  <div class="list" id="list"></div>
 </section>
 <section class="card">
  <div class="chd" id="chd"><span class="sym">–</span></div>
  <div class="tfs" id="tfs"><button data-f="5m">5m</button><button data-f="15m">15m</button><button data-f="1h">1h</button><button data-f="4h">4h</button><button data-f="1d">1D</button>
   <span class="lg"><span class="y">━ EMA20</span><span style="color:#7b61ff">━ EMA50</span><span style="color:#00b4d8">━ OI</span><span>┅ cắt lỗ / chốt lời</span></span></div>
  <div id="chart"><div class="load" id="cload">Chọn một coin</div></div>
 </section>
 <section class="card side-card"><div class="side" id="side"><div class="empty">Đang tải dữ liệu…</div></div></section>
</div></div>

<!-- ================= SCALPING ================= -->
<div class="view" id="v-sc"><div class="page"><div class="wrap" style="max-width:1400px">
 <div class="sch" id="sc_head">
  <div class="sy"><input id="sc_in" maxlength="20" placeholder="EVAA" autocomplete="off"><span id="sc_chips"></span></div>
  <div id="sc_top" class="mu">Đang tải… (lần đầu có thể mất 10–40 giây)</div>
 </div>
 <div class="scg">
  <div>
   <div class="pc" style="padding:8px"><div class="tfs" style="padding:4px 6px 8px"><b id="sc_sym">EVAAUSDT</b> <span class="mu">nến 1 phút · cập nhật mỗi 3 giây</span>
    <span class="lg"><span class="y">━ VWAP 1h</span><span style="color:#00b4d8">━ EMA9</span><span style="color:#7b61ff">━ EMA21</span><span>┅ mức giá / tường lệnh</span></span></div>
    <div id="schart"></div></div>
   <div class="grid2" style="gap:12px">
    <div class="pc"><h3>📊 Bối cảnh ngắn hạn</h3><div id="sc_bc" class="note">–</div></div>
    <div class="pc"><h3>🌊 Dòng lệnh chủ động</h3><div id="sc_fl">–</div></div>
   </div>
   <div class="pc"><h3>🧮 Máy tính lệnh scalp</h3><p class="lead" style="margin:2px 0 4px">Tính khối lượng sao cho chạm cắt lỗ thì mất đúng số tiền rủi ro – <b>đã gồm phí và trượt giá</b>. Kèm tỷ lệ thắng tối thiểu để hòa vốn.</p>
    <div class="seg" id="cc_dir"><button data-d="LONG" class="L on">▲ LONG</button><button data-d="SHORT" class="S">▼ SHORT</button></div>
    <div class="cc">
     <label for="cc_type">Vào lệnh bằng</label><select id="cc_type"><option value="limit">Lệnh LIMIT – phí maker (khuyên dùng)</option><option value="market">Lệnh THỊ TRƯỜNG – phí taker</option></select>
     <label for="cc_e">Giá vào</label><div class="r2"><input id="cc_e" type="number" step="any"><button class="btn" id="cc_now">Giá hiện tại</button></div>
     <label for="cc_sl">Cắt lỗ cách giá vào (%)</label><div class="r2"><input id="cc_sl" type="number" step="0.01" min="0.02"><button class="btn" id="cc_atr">= 1,5 × biến động 1 phút</button></div>
     <label for="cc_r">Chốt lời (× khoảng cắt lỗ)</label><input id="cc_r" type="number" step="0.1" min="0.2" value="1">
     <label for="cc_von">Vốn (USDT)</label><input id="cc_von" type="number" min="1">
     <label for="cc_rr">Rủi ro mỗi lệnh (% vốn)</label><input id="cc_rr" type="number" step="0.05" min="0.05" max="3">
     <label for="cc_ft">Phí taker / maker (%)</label><div class="r2"><input id="cc_ft" type="number" step="0.001" title="taker"><input id="cc_fm" type="number" step="0.001" title="maker"></div>
    </div><div class="ccout" id="cc_out">–</div></div>
   <div class="pc"><h3>📓 Nhật ký & kỷ luật trong ngày</h3><p class="lead" style="margin:2px 0">Ghi kết quả từng lệnh (USDT, đã trừ phí). Phần mềm tự báo <b>NGỪNG</b> khi chạm giới hạn lỗ trong ngày. Lưu trên chính máy này.</p>
    <div class="cc" style="grid-template-columns:auto 90px auto 70px"><label for="nk_max">Dừng khi lỗ trong ngày ≥ (% vốn)</label><input id="nk_max" type="number" step="0.5" min="0.5"><label for="nk_thua">hoặc thua liên tiếp (lệnh)</label><input id="nk_thua" type="number" step="1" min="1"></div>
    <div class="nk"><select id="nk_dir"><option>LONG</option><option>SHORT</option></select><input id="nk_pnl" type="number" step="any" placeholder="Lãi/lỗ USDT, vd -2.5"><input id="nk_note" maxlength="120" placeholder="Ghi chú (lý do vào, sai ở đâu…)"><button class="btn" id="nk_add">Ghi lệnh</button></div>
    <div id="nk_out"></div></div>
  </div>
  <div>
   <div class="pc"><h3>✅ Có nên scalp lúc này?</h3><div id="sc_kt">–</div></div>
   <div class="pc"><h3>📚 Sổ lệnh</h3><div id="sc_ob">–</div></div>
   <div class="pc"><h3>⚠️ Lịch sử coin 30 ngày</h3><div id="sc_ls" class="note">–</div></div>
   <div class="pc"><h3>🔬 Kiểm chứng scalping (dữ liệu thật)</h3><div id="sc_kc" class="note">–</div></div>
   <div class="pc"><h3>🛡️ Nguyên tắc sống còn</h3><ol class="note" style="padding-left:18px;margin:4px 0;line-height:1.6">
    <li><b>Đặt cắt lỗ ngay khi vào lệnh</b>, ký quỹ <b>Isolated</b>. Không dời cắt lỗ ra xa.</li>
    <li>Ưu tiên <b>lệnh limit</b>: phí maker 0,02% so với taker 0,05% – với scalp, phí là kẻ thù lớn nhất.</li>
    <li>Rủi ro mỗi lệnh nhỏ (0,25–0,5% vốn). Chạm giới hạn lỗ ngày thì <b>tắt máy</b>.</li>
    <li>Tránh 5 phút quanh giờ funding, lúc có tin, và coin vừa bơm/sập mạnh.</li>
    <li>Không gỡ lỗ bằng cách tăng khối lượng. Không giữ lệnh scalp thua thành lệnh dài hạn.</li>
    <li>Ghi nhật ký mọi lệnh – sau 50 lệnh mới biết bạn có lợi thế thật hay không.</li></ol></div>
  </div>
 </div>
</div></div></div>

<!-- ================= KIỂM CHỨNG ================= -->
<div class="view" id="v-kc"><div class="page"><div class="wrap" id="kc"><div class="empty">Đang tải…</div></div></div></div>

<!-- ================= CÀI ĐẶT ================= -->
<div class="view" id="v-cd"><div class="page"><div class="wrap">
 <h2>Cài đặt</h2><p class="lead">Phần mềm chỉ đọc dữ liệu công khai của Binance – không cần API key, không đặt lệnh. Thông tin Telegram / Google Calendar lưu trong file .env trên máy bạn.</p>
 <div class="grid2">
  <div class="pc"><h3>💰 Vốn & rủi ro</h3><p class="lead">Dùng để tính giá trị lệnh: chạm cắt lỗ thì mất đúng % rủi ro (đã gồm phí).</p>
   <div class="f"><label for="von">Vốn (USDT)</label><input type="number" id="von" min="10" step="10">
   <label for="rr">Rủi ro mỗi lệnh (% vốn)</label><input type="number" id="rr" min="0.1" max="5" step="0.1">
   <label for="cn">Cập nhật mỗi (phút)</label><input type="number" id="cn" min="1" max="30" step="1"></div></div>
  <div class="pc"><h3>🔔 Thông báo</h3><p class="lead">Báo khi có coin vừa tăng nóng và khi có tin hủy niêm yết spot.</p>
   <div id="tbsw"></div></div>
  <div class="pc"><h3>🌐 Dữ liệu toàn thị trường</h3><p class="lead">Chỉ đọc API công khai, không cần tài khoản sàn.</p>
   <div class="sw"><span>Dữ liệu các sàn khác<small>Funding, OI, giá của OKX, Bybit, Bitget, Gate, Hyperliquid + chỉ số Sợ hãi & Tham lam + vốn hóa toàn thị trường. Làm mới tối đa 10 phút/lần, ~3 MB mỗi lần</small></span><label class="tg"><input type="checkbox" id="dsk"><i></i></label></div>
   <div class="sw"><span>OI Binance cho mọi coin<small>Tải dần 40 coin mỗi lượt cập nhật (mỗi coin làm mới sau 30 phút)</small></span><label class="tg"><input type="checkbox" id="doi"><i></i></label></div></div>
  <div class="pc"><h3>✈️ Telegram</h3><p class="lead">Tạo bot với @BotFather để lấy token, nhắn 1 tin cho bot, lấy chat ID bằng @userinfobot. Để trống = giữ nguyên.</p>
   <div class="f"><label for="tgt">Bot token</label><input type="password" id="tgt" autocomplete="off">
   <label for="tgc">Chat ID</label><input type="text" id="tgc" autocomplete="off"></div></div>
  <div class="pc"><h3>📅 Google Calendar</h3><p class="lead">Địa chỉ Web app của Apps Script (https://script.google.com/macros/s/…) và mã bí mật. Để trống = giữ nguyên.</p>
   <div class="f"><label for="gu">Địa chỉ Apps Script</label><input type="password" id="gu" autocomplete="off">
   <label for="gt">Mã bí mật</label><input type="password" id="gt" autocomplete="off"></div></div>
  <div class="pc"><h3 id="oscard">🖥️ Windows</h3>
   <div class="sw"><span id="kdt">Khởi động cùng Windows<small>Chạy nền khi đăng nhập để không bỏ lỡ thông báo</small></span><label class="tg"><input type="checkbox" id="kd"><i></i></label></div>
   <div class="sw andr" style="display:none"><span>Tự cập nhật khi đang mở ứng dụng<small>Tắt (khuyên dùng): chỉ tải dữ liệu khi mở ứng dụng và khi bấm 🔄 – đỡ tốn dữ liệu mạng. Bật: tự tải lại theo ô "Cập nhật mỗi (phút)"</small></span><label class="tg"><input type="checkbox" id="tdc"><i></i></label></div>
   <div class="sw andr" style="display:none"><span>Chạy nền để báo tin<small>Tắt (mặc định): không chạy ẩn, không hao pin – chỉ báo tin khi đang mở ứng dụng. Bật: chạy liên tục kể cả khi tắt màn hình (tốn pin và ~10–15 MB/giờ)</small></span><label class="tg"><input type="checkbox" id="cnen"><i></i></label></div>
   <div class="sw" id="pinrow" style="display:none"><span>Cho phép chạy nền không giới hạn pin<small>Chỉ cần khi bật "Chạy nền để báo tin". Trên Xiaomi/Redmi: Pin → Không hạn chế, và bật Tự khởi chạy</small></span><button class="btn" id="pin">Mở cài đặt</button></div>
   <div class="sw"><span id="quitt">Thoát hẳn phần mềm<small>Đóng cửa sổ thì phần mềm vẫn chạy nền để báo tin</small></span><button class="btn d" id="quit">Thoát</button></div>
   <div class="note" id="info" style="margin-top:8px"></div></div>
 </div>
 <div class="acts"><button class="btn y" id="save">Lưu cài đặt</button><button class="btn" id="test">Gửi thử thông báo</button></div>
 <div class="msg" id="cmsg"></div>
</div></div></div>
<div class="toast" id="toast"></div>
<button id="totop" title="Lên danh sách">▲ Danh sách</button>

<script>
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const P=(v,d=1)=>v==null||isNaN(v)?'–':(v*100).toFixed(d)+'%';
const SP=(v,d=1)=>v==null||isNaN(v)?'–':(v>0?'+':'')+(v*100).toFixed(d)+'%';
const fx=v=>{if(v==null||isNaN(v))return'–';const a=Math.abs(v);return(+v).toLocaleString('en-US',{minimumFractionDigits:a>=1000?1:a>=1?2:a>=0.01?4:6,maximumFractionDigits:a>=1000?1:a>=1?4:a>=0.01?5:8});};
const big=v=>v>=1e9?(v/1e9).toFixed(2)+'B':v>=1e6?(v/1e6).toFixed(1)+'M':v>=1e3?(v/1e3).toFixed(0)+'K':(+v||0).toFixed(0);
const ls={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
const U=new URLSearchParams(location.search);
let D=null,TAB=ls.get('tab')||'dang_nong',SYM=U.get('s')||ls.get('sym')||'',TF=ls.get('tf')||'1h',CT=null,lines=[],SHOW={LONG:false,SHORT:null},S=null,VIEW='trade';
const DESC={lenh:'Mọi coin đang có tín hiệu ĐÃ KIỂM CHỨNG, ghi rõ điểm vào, cắt lỗ, chốt lời và giờ đóng lệnh. “VÀO NGAY” = vào lệnh được bây giờ; “CHỜ” = chưa vào, chờ đúng điều kiện ghi bên dưới. Bấm vào coin để xem cách đặt lệnh từng bước.',
 sap_nong:'Coin chưa tăng nhiều nhưng có dấu hiệu SẮP CHẠY MẠNH. Chỉ biết sắp chạy mạnh, KHÔNG biết lên hay xuống → không dùng để vào lệnh.',
 dang_nong:'Coin đã tăng từ 30% trở lên trong 24 giờ. Chỉ vào lệnh ở dòng có nhãn đỏ “SHORT NGAY · vào trước giờ …”. Dòng “⏳ chờ” là chưa tới lúc.',
 da_nong:'Coin đã tăng mạnh trong 3 ngày qua và giá đã rời đỉnh. Chỉ vào lệnh ở dòng có nhãn đỏ “SHORT NGAY · vào trước giờ …”.',
 tin:'Tin Binance thêm / bỏ coin (3 ngày qua). Tin “hủy niêm yết spot” là lúc có thể SHORT: vào trong khoảng 30–120 phút sau tin, giữ 8 giờ, cắt lỗ +15%.',
 giam_sau:'Coin vừa giảm từ 20% trở lên trong 24 giờ. Chỉ khi CẢ THỊ TRƯỜNG cùng sập và trong 2 giờ đầu mới có thể LONG hồi (thử nghiệm, vốn nhỏ). Không short coin vừa giảm sâu.',
 tat_ca:'Mọi coin hợp đồng USDT trên Binance, xếp theo khối lượng giao dịch. Nút “🚀 Bắt đầu tăng / 🔻 Bắt đầu giảm”: coin vừa chạy ≥10% trong 4 giờ (báo sớm để theo dõi). Nhãn LONG / SHORT chỉ hiện khi có tín hiệu đã kiểm chứng; còn lại là CHỜ (chưa vào lệnh).'};
const TT={'CÓ THỂ SHORT':'dn','CHỜ':'y','HẾT CỬA SỔ':'mu','CHỈ ĐỂ BIẾT':'mu'};
const ago=m=>m<60?m+' phút trước':m<1440?Math.floor(m/60)+' giờ '+(m%60)+' phút trước':Math.floor(m/1440)+' ngày trước';
const VN={timeZone:'Asia/Ho_Chi_Minh'};   // luôn hiện giờ Việt Nam (UTC+7), không theo múi giờ của máy
const hm=ms=>ms?new Date(ms).toLocaleTimeString('vi-VN',{...VN,hour:'2-digit',minute:'2-digit',hour12:false}):'–';
const KHOA=(()=>{const m=location.hash.match(/k=([0-9a-f]+)/);try{if(m)sessionStorage.setItem('khoa',m[1]);return m?m[1]:(sessionStorage.getItem('khoa')||'');}catch(e){return m?m[1]:'';}})();
async function api(u,b){const r=await fetch(u,b?{method:'POST',headers:{'Content-Type':'application/json','X-Khoa':KHOA},body:JSON.stringify(b)}:undefined);const j=await r.json();if(r.status===403&&j&&j.error==='khoa'&&j.thong_bao)alert(j.thong_bao);return j;}

// ---------------------------------------------------------------- điều hướng, giao diện sáng/tối
function th(){const t=ls.get('theme');if(t)document.documentElement.dataset.theme=t;}th();
$('#theme').onclick=()=>{const n=(document.documentElement.dataset.theme||'dark')==='light'?'dark':'light';document.documentElement.dataset.theme=n;ls.set('theme',n);if(CT){CT.remove();CT=null;cs=vs=e20=e50=ois=null;lines=[];window._D=null;loadChart(true);}if(SCC){SCC.remove();SCC=null;scS={};scPL=[];SCFIT=true;if(SCD)scChart(SCD);}};
function go(v){VIEW=v;$$('#nav button').forEach(b=>b.classList.toggle('on',b.dataset.v===v));$$('.view').forEach(x=>x.classList.toggle('on',x.id==='v-'+v));
 if(v==='kc')loadKC();if(v==='cd')loadCD();if(v==='sc'){scInit();loadScalp();if(SCC)setTimeout(()=>SCC.timeScale().scrollToRealTime(),50);}if(v==='trade'&&CT)setTimeout(()=>CT.timeScale().scrollToRealTime(),50);}
$('#nav').onclick=e=>{const b=e.target.closest('button');if(b)go(b.dataset.v);};
$('#bell').onclick=e=>{e.stopPropagation();$('#drop').classList.toggle('on');ls.set('seen',String(Date.now()));$('#bc').style.display='none';};
document.onclick=e=>{if(!e.target.closest('#drop'))$('#drop').classList.remove('on');};

// ---------------------------------------------------------------- danh sách
function tinRows(){return ((D&&D.tin&&D.tin.su_kien)||[]).map(e=>{const r=rowOf(e.sym)||{};return Object.assign({},r,e,{gia:r.gia??e.gia,pct24:r.pct24??0});});}
function oiTxt(o){if(!o)return'';const tk=o.taker1;return `<br>OI 4h <b class="${o.oi4>=0?'up':'dn'}">${SP(o.oi4,0)}</b> · 24h <b class="${o.oi24>=0?'up':'dn'}">${SP(o.oi24,0)}</b>`+
 (tk!=null?` · mua/bán CĐ <b class="${tk>=1.05?'up':tk<=0.95?'dn':''}">${tk.toFixed(2)}</b>`:'')+(o.glob!=null?` · TK long/short ${o.glob.toFixed(2)}`:'');}
const hmd=ms=>ms?new Date(ms).toLocaleString('vi-VN',{...VN,hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit',hour12:false}):'–';
const THS=r=>{const t=r.tin_hieu_short;if(!t)return'';const st=t.manh?'⭐ ':'';if(t.trang_thai==='VAO')return `<span class="dn"><b>${st}🔻 SHORT NGAY · ${t.vao_som?'giá vừa thủng mức gãy':'vào trước '+hm(t.vao_truoc_ms)}</b></span> · `;if(t.trang_thai==='CHO')return `<span class="mu">${st}⏳ đặt lệnh chờ bán tại ${fx(t.muc_gay)}${t.sl_cho?` · cắt lỗ ${fx(t.sl_cho)}`:''}</span> · `;return'';};
const KLB=k=>k?`<span class="klb ${k.muc}">${esc(k.huong==='SHORT'?'SHORT NGAY':k.huong==='LONG'?'LONG HỒI':k.muc==='cam'?'KHÔNG VÀO':k.muc==='cho'?'CHỜ':'ĐỨNG NGOÀI')}</span>`:'';
function metric(t,r){
 if(t==='tin')return `<span class="${TT[r.trang_thai]||'mu'}"><b>${esc(r.trang_thai)}</b></span> · ${esc(r.ten_loai)} · ${ago(r.phut)}`;
 if(t==='sap_nong'){const x=r.xs||{};return `${KLB(r.kl)}khả năng <span class="up">tăng 30%: ${P(x.tang30)}</span> · <span class="dn">giảm 20%: ${P(x.giam20)}</span> · nhóm ${(100-(x.phan_vi||[0])[0]*100).toFixed(1)}%`;}
 if(t==='dang_nong')return `${KLB(r.kl)}${THS(r)}khả năng còn tăng thêm ≥50%: ${P((r.lich_su||{}).tang_them_50,0)}${oiTxt(r.oi)}`;
 if(t==='giam_sau')return `${KLB(r.kl)}${r.gio_tu_su_kien}h trước giảm <b class="dn">${SP(r.giam_luc_phat_hien,0)}</b> · <span class="${r.nhom_giam==='thi_truong_sap'?'up':'mu'}">${esc(r.ten_nhom)}</span> · đã hồi từ đáy ${SP(r.cach_day,0)}`;
 if(t==='da_nong')return `${KLB(r.kl)}${THS(r)}${r.gio_tu_su_kien}h trước tăng ${SP(r.tang_luc_nong,0)} · cách đỉnh ${SP(r.cach_dinh,0)}${r.gay_cau_truc?' · <span class="mu">đã hết đà tăng</span>':''}${oiTxt(r.oi)}`;
 return tcRow(r);}
const QDC={LONG:'long',SHORT:'short','KHÔNG VÀO':'cam','CHỜ':'cho'};
const DHB=x=>!x||x.so<2?'':x.so>=3?'<span class="klb short">⚠️ SẮP GIẢM 3/3</span>':'<span class="klb cam">⚠️ sắp giảm 2/3</span>';
let DHM={},BDM={};
const BDB=x=>!x?'':x.huong==='tang'?`<span class="klb long">🚀 BẮT ĐẦU TĂNG ${SP(x.r4,0)}/4h</span>`:`<span class="klb short">🔻 BẮT ĐẦU GIẢM ${SP(x.r4,0)}/4h</span>`;
const QDB=q=>q?`<span class="klb ${QDC[q.lenh]||'cho'}">${esc(q.lenh)}</span>`:'';
const FU=v=>v==null?'–':(v*100).toFixed(4)+'%';
const PH=p=>p?`<b class="${p.diem>=2?'up':p.diem<=-2?'dn':'mu'}">${p.diem>0?'+':''}${p.diem}</b>`:'–';
function tcRow(r){const o=r.oi,k=r.sk;
 return `${QDB(r.qd)}4h <b class="${r.r4>=0?'up':'dn'}">${SP(r.r4)}</b> · 7 ngày <b class="${r.r7>=0?'up':'dn'}">${SP(r.r7,0)}</b> · ${r.xe20==null?'':r.xe20>0?'<span class="up">trên EMA 20 ngày</span>':'<span class="dn">dưới EMA 20 ngày</span>'} · phiếu ${PH(r.ph)}
 <br>funding ${FU(r.funding)}${k?` · ${k.so_san} sàn khác TB ${FU(k.funding_tb)} <span class="mu">(${k.duong}+/${k.am}−)</span>`:''}${o?` · OI 4h <b class="${o.oi4>=0?'up':'dn'}">${SP(o.oi4,0)}</b> · 24h <b class="${o.oi24>=0?'up':'dn'}">${SP(o.oi24,0)}</b>`:''}${o&&o.glob!=null?` · TK long/short ${o.glob.toFixed(2)}`:''}`;}
let LOC=ls.get('loc')||'all';
function tqBox(T){if(!T)return'';const b=T.btc||{},f=T.fng,c=T.cg,st=T.trang_thai_san||{};
 const xh=T.ty_le_tren_ema20d;const nhan=xh==null?'–':xh>0.6&&b.xe20>0?'<b class="up">thị trường tăng</b>':xh<0.4&&b.xe20<0?'<b class="dn">thị trường giảm</b>':'<b class="y">thị trường lẫn lộn</b>';
 return `<div class="box" style="margin:0 0 8px"><div class="bh"><b>🌐 Toàn thị trường</b><span class="mu">${nhan}</span></div>
 <div class="tqg"><div><span>BTC</span><b class="num">${fx(b.gia)}</b><small class="${b.pct24>=0?'up':'dn'}">24h ${b.pct24>=0?'+':''}${(+b.pct24||0).toFixed(1)}% · 7 ngày ${SP(b.r7,0)}</small></div>
 <div><span>Coin trên EMA 20 ngày</span><b>${P(xh,0)}</b><small>tăng trong 24h: ${P(T.ty_le_tang24,0)}</small></div>
 <div><span>Funding trung vị</span><b>${FU(T.funding_trung_vi)}</b><small>${T.so_coin} coin Binance</small></div>
 ${f?`<div><span>Sợ hãi & Tham lam</span><b class="${f.gia_tri<=25?'dn':f.gia_tri>=75?'up':''}">${f.gia_tri}</b><small>${esc(f.nhan)} · hôm qua ${f.hom_qua??'–'}</small></div>`:''}
 ${c?`<div><span>Vốn hóa toàn thị trường</span><b>${big(c.von_hoa_usd)}</b><small class="${c.von_hoa_pct24>=0?'up':'dn'}">24h ${c.von_hoa_pct24>=0?'+':''}${(+c.von_hoa_pct24).toFixed(1)}% · BTC chiếm ${(+c.btc_ty_trong).toFixed(1)}%</small></div>`:''}
 <div><span>OI các sàn khác</span><b>${big(Object.values(T.oi_san||{}).reduce((a,x)=>a+x,0))}</b><small>${Object.entries(T.oi_san||{}).map(([n,v])=>n+' '+big(v)).join(' · ')||'–'}</small></div></div>
 <div class="note">Nguồn: ${Object.entries(st).map(([n,v])=>`${n} <span class="${/coin/.test(v)?'up':'mu'}">${esc(/coin/.test(v)?'✔':v.startsWith('lỗi')?'✖ không truy cập được':v)}</span>`).join(' · ')} · OI Binance đã có ${T.oi_da_co}/${T.so_coin} coin (tải dần mỗi lượt)</div>
 <div class="lc">${LOCS.map(([k,n])=>`<button data-l="${k}" class="${LOC===k?'on':''}">${n}<small> ${(D.tat_ca||[]).filter(LOCF[k]).length}</small></button>`).join('')}</div></div>`;}
const NONG=30,SAU=-20;
const LOCS=[['all','Tất cả'],['bdt','🚀 Bắt đầu tăng'],['bdg','🔻 Bắt đầu giảm'],['dh','⚠️ Dấu hiệu sắp giảm'],['nong','🔥 Tăng cực nóng ≥+30%'],['sau','📉 Giảm cực sâu ≤−20%'],['lenh','Có lệnh LONG/SHORT'],['pl','Phiếu nghiêng LONG'],['ps','Phiếu nghiêng SHORT'],['moi','🆕 Mới niêm yết (60 ngày)']];
const LOCF={all:()=>true,bdt:r=>r.bd&&r.bd.huong==='tang',bdg:r=>r.bd&&r.bd.huong==='giam',dh:r=>r.dh&&r.dh.so>=2,nong:r=>+r.pct24>=NONG,sau:r=>+r.pct24<=SAU,lenh:r=>r.qd&&(r.qd.lenh==='LONG'||r.qd.lenh==='SHORT'),pl:r=>r.ph&&r.ph.diem>=2,ps:r=>r.ph&&r.ph.diem<=-2,moi:r=>r.ny&&D&&D.time-r.ny<60*864e5};
function nyTxt(t){if(!t)return'';const h=(D.time-t)/36e5;return h<48?Math.max(0,Math.round(h))+' giờ':Math.round(h/24)+' ngày';}
function moiBox(){const sp=D.sap_niem_yet||[];return`<div style="margin:6px 0;padding:0 6px;font-size:12.5px;line-height:1.5">🆕 Danh sách coin tự cập nhật mỗi giờ từ Binance – coin mới niêm yết tự có mặt, không cần cài lại phần mềm.${sp.length?`<br>⏳ <b>Sắp niêm yết:</b> ${sp.map(x=>esc(x.sym.replace(/USDT$/,''))+(x.t?' ('+new Date(x.t).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})+')':'')).join(', ')}`:''}<br><span class="mu">⚠️ Coin mới niêm yết dao động rất mạnh. Tín hiệu Coin nóng chỉ áp dụng cho coin đã niêm yết ≥ 7 ngày (đúng phạm vi đã kiểm chứng).</span></div>`;}
let SX=ls.get('sx')||'mac';
const SXS=[['mac','Mặc định'],['tang','% 24h tăng dần ↑'],['giam','% 24h giảm dần ↓'],['t7','7 ngày giảm dần ↓']];
function sxBar(){return TAB==='tin'?'':`<span class="mu">Sắp xếp:</span>${SXS.filter(([k])=>k!=='t7'||TAB==='tat_ca').map(([k,n])=>`<button data-x="${k}" class="${SX===k?'on':''}">${n}</button>`).join('')}`;}
$('#sx').onclick=e=>{const b=e.target.closest('[data-x]');if(!b)return;SX=b.dataset.x;ls.set('sx',SX);renderList();};
$('#tq').onclick=e=>{const b=e.target.closest('[data-l]');if(!b)return;LOC=b.dataset.l;ls.set('loc',LOC);renderList();};
function lenhRow(r){const v=r.trang_thai==='VAO',S_=r.lenh==='SHORT',p=x=>x==null?'–':fx(x);
 const vao=v?`<b>~${p(r.vao)}</b> (giá hiện tại)${r.vao_truoc_ms?` · <b class="dn">trước ${hm(r.vao_truoc_ms)}</b>`:''}`
  :r.loai==='tin'?`từ <b>${hm(r.vao_tu_ms)}</b> đến <b>${hm(r.vao_truoc_ms)}</b> (30–120 phút sau tin) · <b>vào càng sớm càng tốt</b>: kiểm chứng vào phút 30 lãi TB +6,5%, phút 120 chỉ +3,8%`
  :`đặt <b>lệnh chờ bán (Stop Market) tại ${p(r.vao)}</b> – giá thủng là khớp, không đợi nến đóng${r.vao_truoc_ms?` · hiệu lực tối đa đến ${hmd(r.vao_truoc_ms)}`:''}`;
 const sl=r.sl!=null&&v?`<b class="dn">${p(r.sl)}</b> (${S_?'+':'−'}${(+r.sl_pct).toFixed(1)}%)`:r.loai==='nong'?`trên đỉnh ${p(r.sl)} một chút (phần mềm tính chính xác khi báo VÀO)`:`${S_?'+':'−'}${r.sl_pct}% so với giá vào`;
 const tp=r.tp1!=null?`<b class="up">${p(r.tp1)}</b> <span class="mu">(hoặc ${p(r.tp2)})</span>`:r.loai==='nong'?'1 lần khoảng cắt lỗ (tính khi báo VÀO)':`không đặt – giữ đủ ${r.giu_gio} giờ rồi đóng`;
 const dong=r.dong_luc_ms?`chưa chạm thì đóng lúc <b>${hmd(r.dong_luc_ms)}</b>`:`đóng ${r.giu_gio} giờ sau khi bạn vào`;
 return `<div class="row lr ${v?'vao':''} ${r.sym===SYM?'on':''}" data-s="${r.sym}"><span class="s">${esc(r.sym.replace(/USDT$/,''))}<small>/USDT</small> <span class="klb ${S_?'short':'long'}">${S_?'▼ SHORT':'▲ LONG'}</span><span class="klb ${v?'':'cho'}" style="${v?'background:var(--y);color:#000':''}">${v?'VÀO NGAY':'⏳ CHỜ'}</span></span>
  <span class="r num">${fx(r.gia)}</span><span></span>
  <span class="m">${esc(r.nguon)} · <i>${esc(r.tin_cay)}</i><div class="lv">
  <span>① Điểm vào</span><span>${vao}</span><span>② Cắt lỗ</span><span>${sl}</span><span>③ Chốt lời</span><span>${tp}</span><span>④ Đóng lệnh</span><span>${dong}</span>
  ${v&&r.gia_tri_lenh?`<span>Khối lượng</span><span>~${Math.round(r.gia_tri_lenh).toLocaleString('en-US')} USDT · chạm cắt lỗ mất ${(+r.rui_ro_usdt).toFixed(2)} USDT · đòn bẩy tối đa x${r.don_bay}${r.gia_tri_lenh<5?' · <b class="dn">dưới mức tối thiểu 5 USDT của Binance – tăng vốn trong Cài đặt hoặc bỏ qua</b>':''}</span>`:''}</div></span></div>`;}
function kqBox(T){if(!T)return'';const N=T.nhom||[],G=T.gan_day||[],tat=N[0]||{};
 const KQ={TP:['up','✅ chốt lời'],SL:['dn','❌ cắt lỗ'],HET:['mu','⏱ hết giờ'],LOI:['mu','⚠ không chấm được']};
 const rr=x=>x==null?'–':`<b class="${x>0?'up':'dn'}">${x>0?'+':''}${x.toFixed(2)}R</b>`;
 return `<details class="box" style="margin:0 0 8px" ${tat.n||tat.mo?'open':''}><summary style="cursor:pointer"><b>📒 Kết quả THẬT các tín hiệu đã báo</b> <span class="mu">${tat.n?`${tat.n} lệnh đã đóng · thắng ${tat.thang_pct}% · TB ${tat.tb_R>0?'+':''}${tat.tb_R}R`:'chưa có lệnh đã đóng'}${tat.mo?` · ${tat.mo} đang mở`:''}</span></summary>
 ${N.length&&tat.n?`<table class="sc" style="margin-top:6px"><tr><td></td><td>đã đóng</td><td>thắng</td><td>TB mỗi lệnh</td><td>tổng</td></tr>${N.filter(g=>g.n||g.mo).map(g=>`<tr><td>${esc(g.ten)}</td><td>${g.n}${g.mo?` <span class="mu">(+${g.mo} mở)</span>`:''}</td><td>${g.n?g.thang_pct+'%':'–'}</td><td>${g.n?rr(g.tb_R):'–'}</td><td>${g.n?rr(g.tong_R):'–'}</td></tr>`).join('')}</table>`:''}
 ${G.length?`<table class="sc" style="margin-top:6px">${G.map(x=>{const k=KQ[x.kq]||['y','⏳ đang mở'];return `<tr><td>${hmd(x.t)}<br><b>${esc(x.sym.replace(/USDT$/,''))}</b> ${x.lenh==='SHORT'?'<span class="dn">▼</span>':'<span class="up">▲</span>'}${x.manh?' ⭐':''}</td><td class="num">vào ${fx(x.vao)}<br><small class="mu">SL ${fx(x.sl)}${x.tp?' · TP '+fx(x.tp):''}</small></td><td><span class="${k[0]}">${k[1]}</span>${x.gia_dong?`<br><small class="mu">${fx(x.gia_dong)}</small>`:''}</td><td>${rr(x.R)}</td></tr>`;}).join('')}</table>`:'<div class="note" style="margin-top:6px">Chưa có tín hiệu VÀO NGAY nào từ khi bật tính năng này. Mỗi tín hiệu sẽ được ghi lại và tự chấm thắng/thua theo giá thật.</div>'}
 <div class="note" style="margin-top:6px">Phần mềm tự ghi lại mọi tín hiệu VÀO NGAY (giá lúc báo) và chấm theo nến 15 phút thật sau đó: cùng nến chạm cả cắt lỗ và chốt lời thì tính thua; đã trừ ~${T.phi_pct}% phí + trượt giá, chưa tính funding. Đây là kết quả nếu làm <b>đúng</b> theo tín hiệu – so với kiểm chứng (short ~62%, ⭐ ~68%, long hồi ~67%) để biết lợi thế còn hay không. Ít lệnh thì số liệu còn dao động mạnh.</div></details>`;}
function lenhHead(){const B=D.bang_lenh||[],n=B.filter(r=>r.trang_thai==='VAO').length;
 return `<div class="box" style="margin:0 0 8px"><div class="bh"><b>🎯 Bảng lệnh</b><span class="mu">${n} vào ngay · ${B.length-n} chờ</span></div>${D.du_lieu_cu?'<div class="note dn" style="font-weight:600">⚠ Dữ liệu cũ – bấm 🔄 trước khi vào lệnh</div>':''}
 <div class="note">Chỉ gồm 3 loại tín hiệu đã kiểm chứng có lãi sau phí: <b>SHORT sau tin hủy niêm yết spot</b>, <b>LONG hồi khi cả thị trường sập</b>, <b>SHORT coin nóng gãy đà tăng</b>. Lãi mỏng và có thể thua nhiều lệnh liên tiếp → vốn nhỏ, <b>đặt cắt lỗ ngay khi mở lệnh</b>, quá giờ vào thì bỏ, không đuổi theo. Khối lượng tính theo vốn ${(D.von||0).toLocaleString('en-US')} USDT trong Cài đặt.</div></div>${kqBox(D.theo_doi)}`;}
function renderList(){if(!D)return;const q=$('#q').value.trim().toUpperCase();
 DHM={};BDM={};for(const r of D.tat_ca||[]){if(r.dh)DHM[r.sym]=r.dh;if(r.bd)BDM[r.sym]=r.bd;}
 for(const t of ['sap_nong','dang_nong','da_nong','tat_ca'])$('#n_'+t).textContent=(D[t]||[]).length;
 const GS=D.giam_sau||[],ngs=GS.filter(r=>r.trong_cua_so).length;$('#n_giam_sau').textContent=ngs?ngs+' cơ hội':GS.length;
 const TR=tinRows(),nsh=TR.filter(e=>e.trang_thai==='CÓ THỂ SHORT'||e.trang_thai==='CHỜ').length;$('#n_tin').textContent=nsh?nsh+' cơ hội':TR.length;
 const BL=D.bang_lenh||[],nv=BL.filter(r=>r.trang_thai==='VAO').length;$('#n_lenh').textContent=nv?nv+' vào ngay':BL.length;
 if(TAB==='lenh'){$$('#tabs button').forEach(b=>b.classList.toggle('on',b.dataset.t===TAB));$('#desc').textContent=DESC[TAB];$('#tq').innerHTML=lenhHead();$('#sx').innerHTML='';
  const rl=BL.filter(r=>!q||r.sym.includes(q));
  $('#list').innerHTML=rl.length?rl.map(lenhRow).join(''):`<div class="empty">${D.chua_co?'⏳ Đang tải dữ liệu lần đầu (khoảng 2–3 phút)…':'Hiện chưa có coin nào có tín hiệu đã kiểm chứng.<br><small>Bình thường: tín hiệu tốt hiếm, thường vài lần mỗi tuần. Phần mềm sẽ báo (chuông 🔔, Telegram, điện thoại) khi có – không cần ngồi canh.</small>'}</div>`;return;}
 $$('#tabs button').forEach(b=>b.classList.toggle('on',b.dataset.t===TAB));$('#desc').textContent=DESC[TAB];
 let rs=(TAB==='tin'?TR:(D[TAB]||[])).filter(r=>!q||r.sym.includes(q));let ngoai=false;if(q&&!rs.length&&TAB!=='tat_ca'){rs=(D.tat_ca||[]).filter(r=>r.sym.includes(q));ngoai=true;}
 $('#tq').innerHTML=TAB==='tat_ca'?tqBox(D.tong_quan)+(LOC==='moi'?moiBox():''):'';
 if(TAB==='tat_ca'&&LOC!=='all'&&!ngoai)rs=rs.filter(LOCF[LOC]||LOCF.all);
 $('#sx').innerHTML=sxBar();
 const sx=SX!=='mac'?SX:TAB==='tat_ca'&&LOC==='nong'?'giam':TAB==='tat_ca'&&LOC==='sau'?'tang':'mac';
 if(TAB==='tat_ca'&&(LOC==='bdt'||LOC==='bdg')&&SX==='mac')rs=rs.slice().sort((a,b)=>Math.abs(b.bd.r4)-Math.abs(a.bd.r4));
 if(TAB==='tat_ca'&&LOC==='moi'&&SX==='mac')rs=rs.slice().sort((a,b)=>b.ny-a.ny);
 if(TAB==='tat_ca'&&LOC==='dh'&&SX==='mac')rs=rs.slice().sort((a,b)=>(b.dh.so-a.dh.so)||(b.pct24-a.pct24));
 if(TAB!=='tin'&&sx!=='mac'){const f=sx==='t7'?(r=>r.r7==null?-1e9:r.r7):(r=>+r.pct24||0);rs=rs.slice().sort(sx==='tang'?(a,b)=>f(a)-f(b):(a,b)=>f(b)-f(a));}
 $('#list').innerHTML=rs.length?rs.slice(0,300).map(r=>`<div class="row ${r.sym===SYM?'on':''}" data-s="${r.sym}"><span class="s">${esc(r.sym.replace(/USDT$/,''))}<small>/USDT</small></span>
  <span class="r num">${fx(r.gia)}</span><span class="r"><span class="chg num ${r.pct24>=0?'up':'dn'}">${r.pct24>=0?'+':''}${(+r.pct24).toFixed(2)}%</span></span><span class="m">${TAB==='tin'?'':BDB(BDM[r.sym])+DHB(DHM[r.sym])}${TAB==='tat_ca'&&LOC==='moi'&&r.ny?'<span class="mu">🆕 niêm yết '+nyTxt(r.ny)+' trước · </span>':''}${ngoai?'<span class="mu">(không có trong danh sách này) </span>'+tcRow(r):metric(TAB,r)}</span></div>`).join('')
  :`<div class="empty">${TAB==='tin'?'Chưa có tin niêm yết / hủy niêm yết nào trong 3 ngày qua với coin có hợp đồng vĩnh cửu.<br><small>'+esc((D.tin&&D.tin.msg)||'')+'</small>':D.chua_co?'⏳ Đang tải dữ liệu lần đầu (khoảng 2–3 phút)…':'Hiện không có coin nào trong danh sách này.'}</div>`;}
$('#tabs').onclick=e=>{const b=e.target.closest('button');if(!b)return;TAB=b.dataset.t;ls.set('tab',TAB);renderList();};
$('#q').oninput=renderList;
$('#list').onclick=e=>{const r=e.target.closest('.row');if(r){pick(r.dataset.s);if(innerWidth<=720)$('#chd').scrollIntoView({behavior:'smooth',block:'start'});}};
$('#totop').onclick=()=>{if(VIEW!=='trade')go('trade');scrollTo({top:0,behavior:'smooth'});};
function rowOf(s){if(!D)return null;for(const t of ['giam_sau','dang_nong','da_nong','sap_nong','tat_ca']){const r=(D[t]||[]).find(x=>x.sym===s);if(r)return r;}return null;}

// ---------------------------------------------------------------- dữ liệu chung + thông báo
let lastAlert=+(ls.get('seen')||0),toastT=null;
function alerts(){const A=(D.canh_bao||[]).slice().reverse();const seen=+(ls.get('seen')||0),n=A.filter(a=>a.ts>seen).length;
 $('#bc').textContent=n;$('#bc').style.display=n?'block':'none';
 $('#alist').innerHTML=A.length?A.map(a=>`<div class="al" data-s="${esc(a.sym)}"><b>${esc(a.tieu_de)}</b><small>${new Date(a.ts).toLocaleString('vi-VN',{...VN,hour12:false})} · ${esc((a.dong||[])[0]||'')}</small></div>`).join(''):'<div class="empty">Chưa có thông báo.</div>';
 const nw=A.find(a=>a.ts>lastAlert);if(nw){lastAlert=nw.ts;const t=$('#toast');t.innerHTML=`<b>${esc(nw.tieu_de)}</b><span class="note">${esc((nw.dong||[]).slice(0,2).join(' · '))}</span>`;t.dataset.s=nw.sym;t.classList.add('on');clearTimeout(toastT);toastT=setTimeout(()=>t.classList.remove('on'),12000);}}
$('#alist').onclick=e=>{const a=e.target.closest('.al');if(a&&a.dataset.s){go('trade');pick(a.dataset.s);$('#drop').classList.remove('on');}};
$('#toast').onclick=()=>{const s=$('#toast').dataset.s;$('#toast').classList.remove('on');if(s){go('trade');pick(s);}};
async function loadData(){try{D=await api('/api/san');}catch(e){$('#st').textContent='Mất kết nối phần mềm';$('#dot').className='dot err';return;}
 $('#ver').textContent=' '+(D.phien_ban||'');$('#st').textContent=D.loi?'Lỗi – đang thử lại':(D.message||'');$('#dot').className='dot'+(D.loi?' err':D.busy?' busy':'');
 $('#btc').textContent=D.btc24!=null?SP(D.btc24,2):'–';$('#btc').className='num '+(D.btc24>=0?'up':'dn');$('#nsym').textContent=D.so_coin||'–';
 renderList();alerts();
 if(!SYM){const f=((D.dang_nong||[])[0]||(D.sap_nong||[])[0]||(D.tat_ca||[])[0]||{}).sym;if(f)pick(f);}else if(!CT&&D.tat_ca&&D.tat_ca.length)pick(SYM);
 if(SYM)header();}
function header(){const r=rowOf(SYM)||{};const c=r.pct24>=0?'up':'dn';
 $('#chd').innerHTML=`<span class="sym">${esc(SYM.replace(/USDT$/,''))}<small>/USDT vĩnh cửu</small></span><span class="px num ${c}" id="px">${fx(r.gia)}</span>
 <div class="kv"><span>Thay đổi 24h</span><span class="num ${c}">${r.pct24>=0?'+':''}${(+r.pct24||0).toFixed(2)}%</span></div>
 <div class="kv"><span>KL 24h (USDT)</span><span class="num">${big(r.vol24)}</span></div>
 <div class="kv"><span>Funding</span><span class="num ${r.funding>=0.0005?'dn':''}">${((r.funding||0)*100).toFixed(4)}%</span></div>
 <a class="btn" style="margin-left:auto" target="_blank" rel="noopener" href="https://www.binance.com/vi/futures/${encodeURIComponent(SYM)}">Mở trên Binance ↗</a>`;}
function pick(s){SYM=s;ls.set('sym',s);history.replaceState(null,'','?s='+s);renderList();header();loadChart(true);loadSide();}
$('#tfs').onclick=e=>{const b=e.target.closest('button');if(!b)return;TF=b.dataset.f;ls.set('tf',TF);loadChart(true);};

// ---------------------------------------------------------------- biểu đồ nến
let cs,vs,e20,e50,ois=null;const TZ=7*3600;   // trục thời gian biểu đồ theo giờ Việt Nam
function css(v){return getComputedStyle(document.documentElement).getPropertyValue(v).trim();}
function mk(){const el=$('#chart');CT=LightweightCharts.createChart(el,{autoSize:true,layout:{background:{color:css('--p1')},textColor:css('--mu'),fontSize:11},
 grid:{vertLines:{color:css('--ln')},horzLines:{color:css('--ln')}},rightPriceScale:{borderColor:css('--ln')},timeScale:{borderColor:css('--ln'),timeVisible:true,secondsVisible:false},
 crosshair:{mode:0},localization:{locale:'vi-VN'}});
 cs=CT.addCandlestickSeries({upColor:css('--up'),downColor:css('--dn'),borderUpColor:css('--up'),borderDownColor:css('--dn'),wickUpColor:css('--up'),wickDownColor:css('--dn')});
 vs=CT.addHistogramSeries({priceScaleId:'vol',priceFormat:{type:'volume'}});CT.priceScale('vol').applyOptions({scaleMargins:{top:0.82,bottom:0}});
 e20=CT.addLineSeries({color:css('--y'),lineWidth:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
 e50=CT.addLineSeries({color:'#7b61ff',lineWidth:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
 ois=CT.addLineSeries({color:'#00b4d8',lineWidth:2,priceScaleId:'oi',priceLineVisible:false,lastValueVisible:true,title:'OI',priceFormat:{type:'volume'}});
 CT.priceScale('oi').applyOptions({scaleMargins:{top:0.62,bottom:0.2},visible:false});}
function emaS(d,n){const k=2/(n+1);let e=null;return d.map(x=>{e=e==null?x.close:e+k*(x.close-e);return{time:x.time,value:e};});}
function prec(p){const a=Math.abs(p);const d=a>=1000?1:a>=1?(a>=100?2:4):a>=0.01?5:a>=0.0001?7:8;return{type:'price',precision:d,minMove:Math.pow(10,-d)};}
const volC=x=>({time:x.time,value:x.v,color:x.close>=x.open?'rgba(14,203,129,.35)':'rgba(246,70,93,.35)'});
async function loadOI(){if(!SYM||!ois)return;const s=SYM,tf=TF;let d;try{d=await api(`/api/oi?s=${s}&tf=${tf}&limit=500`);}catch(e){return;}
 if(s!==SYM||tf!==TF)return;ois.setData(Array.isArray(d)?d.filter(x=>x[1]!=null).map(x=>({time:x[0]/1000+TZ,value:x[1]})):[]);}
let CGEN=0;
async function loadChart(full){if(!SYM)return;const s=SYM,tf=TF,gen=full?++CGEN:CGEN;if(full&&$('#cload'))$('#cload').textContent='Đang tải biểu đồ…';
 let k;try{k=await api(`/api/nen?s=${s}&tf=${tf}&limit=${full?600:3}`);}catch(e){return;}
 if(s!==SYM||tf!==TF||gen!==CGEN||(!full&&!window._D))return;          // bỏ kết quả cũ khi đã đổi coin / khung
 $$('#tfs button').forEach(b=>b.classList.toggle('on',b.dataset.f===TF));
 if(!Array.isArray(k)||!k.length){if($('#cload'))$('#cload').textContent=(k&&k.error)||'Không có dữ liệu';return;}
 const d=k.map(x=>({time:x[0]/1000+TZ,open:x[1],high:x[2],low:x[3],close:x[4],v:x[5]}));
 if(full){if(!CT)mk();$('#cload')&&$('#cload').remove();cs.applyOptions({priceFormat:prec(d[d.length-1].close)});
  cs.setData(d);vs.setData(d.map(volC));e20.setData(emaS(d,20));e50.setData(emaS(d,50));ois.setData([]);loadOI();CT.timeScale().scrollToRealTime();window._D=d;}
 else if(window._D){for(const x of d){const L=window._D;if(x.time>=L[L.length-1].time){if(x.time===L[L.length-1].time)L[L.length-1]=x;else L.push(x);cs.update(x);vs.update(volC(x));}}
  e20.setData(emaS(window._D,20));e50.setData(emaS(window._D,50));}
 const last=d[d.length-1].close;const px=$('#px');if(px)px.textContent=fx(last);document.title=fx(last)+' '+SYM.replace(/USDT$/,'')+' – Coin Nóng';drawLines();}
function drawLines(){if(!cs||!S)return;lines.forEach(l=>cs.removePriceLine(l));lines=[];const kh=S.ke_hoach||{};
 const add=(p,c,t,st=2)=>lines.push(cs.createPriceLine({price:p,color:c,lineWidth:1,lineStyle:st,axisLabelVisible:true,title:t}));
 if(S.dinh24)add(S.dinh24,css('--mu'),'Đỉnh 24h',1);
 const gl=S.info&&S.info.danh_sach==='giam_sau'&&S.info.trong_cua_so&&S.info.ke_hoach_long;if(gl){add(gl.sl,css('--dn'),'Long hồi SL −20%',0);if(gl.tp)add(gl.tp,css('--up'),'Long hồi TP +20%',0);return;}
 const tp=tinRows().find(e=>e.sym===SYM&&e.ke_hoach);if(tp)add(tp.ke_hoach.sl,css('--dn'),'Tin: SL short',0);
 const ks=S.ket_luan&&S.ket_luan.ke_hoach_short,th=S.ket_luan&&S.ket_luan.tin_hieu;
 if(ks){if(ks.cho_kich_hoat)add(ks.vao,css('--y'),'Lệnh chờ bán',0);add(ks.sl,css('--dn'),'Tín hiệu SL',0);add(ks.tp1,css('--up'),'TP 1R',0);add(ks.tp2,css('--up'),'TP 1,5R');return;}
 if(th&&th.trang_thai==='CHO')add(th.muc_gay,css('--y'),'Mức gãy',0);
 const auto=!(S.ket_luan&&S.ket_luan.muc==='cam');
 for(const side of ['LONG','SHORT'])if((SHOW[side]??auto)&&kh[side]){const p=kh[side];add(p.sl,css('--dn'),side+' SL');if(p.tp2)add(p.tp2,css('--up'),side+' TP 2R');}}

// ---------------------------------------------------------------- phân tích bên phải
function prob(t,v,base,col){return `<div class="pr"><span class="t">${t}${base!=null?` <span class="mu">(bình thường ${P(base)})</span>`:''}</span><span class="v ${col}">${P(v)}</span>
 <div class="track"><i style="width:${Math.min(100,(v||0)*100)}%;background:var(--${col})"></i></div></div>`;}
function lists(c,w){return (c&&c.length?`<ul class="flag">${c.map(x=>`<li>⛔ ${esc(x)}</li>`).join('')}</ul>`:'')+(w&&w.length?`<ul class="warn">${w.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:'');}
function infoBox(i){if(!i)return `<div class="box"><span class="tag g">KHÔNG TRONG DANH SÁCH NÓNG</span><div class="note" style="margin-top:6px">Coin này hiện không sắp/đang/đã tăng nóng (hoặc chưa đủ 30 ngày dữ liệu để chấm điểm).</div></div>`;
 if(i.danh_sach==='giam_sau'){const l=i.lich_su||{};return `<div class="box"><span class="tag ${i.nhom_giam==='thi_truong_sap'?'ok':'g'}">📉 GIẢM SÂU ${SP(i.giam_luc_phat_hien,0)} · ${i.gio_tu_su_kien}h trước · ${esc(i.ten_nhom)}</span>
  <div class="note" style="margin:8px 0">BTC 24h lúc đó ${SP(i.btc24_luc_do,1)}. Đáy sau khi giảm ${fx(i.day_sau_giam)}, giá hiện tại đã bật ${SP(i.cach_day,1)}; so với lúc phát hiện ${SP(i.so_voi_luc_phat_hien,1)}.</div>
  ${lists([],i.canh_bao)}<div class="note">Trong ${(l.n||0).toLocaleString('en-US')} lần giảm sâu tương tự (${esc(i.ten_nhom.toLowerCase())}), tính từ giá mở nến kế tiếp:</div>
  ${prob('Giá cao hơn sau 72h',l.cao_hon_72h,null,'up')}${prob('Hồi ≥ 20% trong 72h',l.hoi20_72h,null,'up')}${prob('Hồi ≥ 10% trong 24h',l.hoi10_24h,null,'up')}${prob('Giảm thêm ≥ 20% (chạm cắt lỗ −20%)',l.giam_them20_72h,null,'dn')}
  <div class="note">Trung vị 72h: <b class="${l.trungvi_72h>=0?'up':'dn'}">${SP(l.trungvi_72h)}</b>.</div></div>`;}
 if(i.danh_sach==='sap_nong'){const x=i.xs||{},f=i.dac_trung||{};return `<div class="box"><span class="tag w">SẮP BIẾN ĐỘNG MẠNH · top ${(100-x.phan_vi[0]*100).toFixed(1)}%</span>
  <div class="note" style="margin:8px 0 2px">Trong ${x.n?.toLocaleString('en-US')} lần có điểm tương tự, trong 24h sau đó:</div>
  ${prob('Giá tăng thêm ≥ 30%',x.tang30,x.goc_tang30,'up')}${prob('Giá giảm ≥ 20%',x.giam20,x.goc_giam20,'dn')}${prob('Chạm +10%',x.tang10,null,'up')}${prob('Chạm −10%',x.giam10,null,'dn')}
  <div class="note">Trung vị 24h: <b>${SP(x.r24_tv)}</b>. Tăng 4h ${SP(f.tang4h)} · 24h ${SP(f.tang24)} · 7 ngày ${SP(f.tang7d)} · volume 4h gấp ${(+f.vol4x).toFixed(1)}× · mua chủ động 4h ${P(f.mua_chu_dong4h,0)}</div>
  <div class="box" style="background:var(--p3);margin:10px 0 0"><b>Hướng: CHƯA XÁC ĐỊNH ĐƯỢC.</b> <span class="note">28 chỉ báo (giá, khối lượng, OI, long/short, funding) đoán hướng ~50% ngoài mẫu – như tung đồng xu. Long theo danh sách lỗ sau phí.</span></div>
  ${lists([],i.canh_bao)}</div>`;}
 if(i.danh_sach==='dang_nong'){const l=i.lich_su||{},f=i.dac_trung||{};return `<div class="box"><span class="tag w">🔥 ĐANG NÓNG ${SP(f.tang24,0)}/24h</span>
  ${lists(i.co_cam,i.canh_bao)}<div class="note" style="margin:8px 0 2px">Trong ${i.so_mau} lần tăng nóng tương tự:</div>
  ${prob('Giá thấp hơn sau 72h',l.giam_72h,null,'dn')}${prob('Còn tăng thêm ≥ 20% trong 72h',l.tang_them_20,null,'up')}${prob('Còn tăng thêm ≥ 50% trong 72h',l.tang_them_50,null,'up')}
  <div class="note">Trung vị: 24h ${SP(l.trungvi_24h)} · 72h ${SP(l.trungvi_72h)} · 7 ngày ${SP(l.trungvi_7d)}. Nếu short, xác suất chạm cắt lỗ gợi ý trong 72h: <b class="dn">${P((i.neu_short||{}).xac_suat_cham_sl_72h,0)}</b>.</div></div>`;}
 const l=i.lich_su||{};return `<div class="box"><span class="tag ${i.gay_cau_truc?'no':'w'}">ĐÃ NÓNG ${i.gio_tu_su_kien}h trước · cách đỉnh ${SP(i.cach_dinh,0)}</span>
  <div class="note" style="margin:8px 0">Tăng ${SP(i.tang_luc_nong,0)} lúc nóng; so với giá lúc đó: ${SP(i.so_voi_luc_nong)}. ${i.gay_cau_truc?'<b class="dn">Đà tăng đã gãy</b> (nến 1h đóng dưới đáy nến đỉnh).':'Đà tăng chưa gãy.'} Vào lệnh hay không: xem thẻ Kết luận ở trên.</div>
  ${lists([],i.canh_bao)}<div class="note">Trong ${i.so_mau} lần tăng nóng tương tự (tính từ lúc nóng):</div>
  ${prob('Giá thấp hơn sau 72h',l.giam_72h,null,'dn')}${prob('Giá thấp hơn sau 7 ngày',l.giam_7d,null,'dn')}${prob('Còn tăng thêm ≥ 20% trong 72h',l.tang_them_20,null,'up')}</div>`;}
function tinBox(s){const ev=tinRows().filter(e=>e.sym===s);if(!ev.length)return'';const K=(D.tin||{}).kiem_chung||{},Q=K.quy_tac||{};
 const st=x=>x?`TB <b class="${x.tb>0?'up':'dn'}">${x.tb>0?'+':''}${x.tb}%</b>/lệnh, thắng ${x.thang}%, ${x.n} lệnh / ${x.so_tin} tin`:'–';
 return ev.map(e=>{const p=e.ke_hoach,v=K.vao_60||{};return `<div class="box plan s"><div class="bh"><b class="${TT[e.trang_thai]||''}">📰 ${esc(e.ten_loai)} · ${esc(e.trang_thai)}</b><span class="mu">${ago(e.phut)}</span></div>
 <div class="note">${e.link?`<a class="y" target="_blank" rel="noopener" href="${esc(e.link)}">${esc(e.tieu_de)} ↗</a>`:esc(e.tieu_de)}</div>
 <div style="margin:8px 0">${esc(e.huong_dan)}</div>
 ${e.loai==='HUY_SPOT'?`<div class="note">Cửa sổ vào lệnh: <b>${hm(e.vao_tu_ms)} – ${hm(e.vao_den_ms)}</b></div>`:''}
 ${p?`<table class="t num"><tr><td class="mu">Giá vào (hiện tại)</td><td>${fx(p.vao)}</td></tr><tr><td class="mu">Cắt lỗ</td><td class="dn">${fx(p.sl)} (+${p.sl_pct}%)</td></tr>
 <tr><td class="mu">Thoát lệnh</td><td>sau ${p.giu_gio} giờ (~${hm(p.thoat_luc_ms)})</td></tr>
 <tr><td class="mu">Giá trị lệnh</td><td>${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT</td></tr><tr><td class="mu">Đòn bẩy tối đa</td><td>x${p.don_bay_toi_da}</td></tr></table>`:''}
 ${e.loai==='HUY_SPOT'?`<div class="note" style="margin-top:6px">Kiểm chứng (vào sau 60 phút, giữ ${Q.giu_gio} giờ, cắt lỗ +${Q.sl_pct}%, đã trừ phí + funding): ${esc((K.giai_doan||{}).trong_mau)}: ${st(v.trong_mau)}; ${esc((K.giai_doan||{}).ngoai_mau)}: ${st(v.ngoai_mau)}. <b>Mẫu nhỏ</b> (24 tin) – giữ rủi ro ≤1% vốn.</div>`:''}</div>`;}).join('');}
function lmbBox(L){if(!L)return'';if(L.loi)return `<div class="box note">OI & lực mua bán: ${esc(L.loi)}</div>`;const c=L.chi_so||{},N=L.nhom||{};
 const row=(k,lab,val,cls,help)=>{const g=N[k];return `<tr><td class="mu" title="${esc(help||'')}">${lab}</td><td class="${cls||''}">${val}</td></tr>`+
  (g?`<tr class="sub"><td colspan="2">lịch sử nhóm ${g.nhom}/5: thấp hơn sau 72h <b class="dn">${P(g.tat_ca.giam72,0)}</b> · còn tăng ≥20% <b class="up">${P(g.tat_ca.squeeze20,0)}</b></td></tr>`:'');};
 const r2=v=>v==null?'–':(+v).toFixed(2);
 return `<div class="box"><div class="bh"><b>OI & lực mua bán</b><span class="note">5 phút · Binance</span></div><table class="t num">
 ${row('oi_usdt','OI hiện tại',big(c.oi_usdt)+' USDT','','Tổng giá trị hợp đồng đang mở')}
 ${row('oi4','OI thay đổi 4h',SP(c.oi4),c.oi4>=0?'up':'dn')}${row('oi24','OI thay đổi 24h',SP(c.oi24),c.oi24>=0?'up':'dn')}
 ${row('oiv_vol','OI / khối lượng 24h',c.oiv_vol==null?'–':(c.oiv_vol*100).toFixed(0)+'%','','Cao = nhiều vị thế đòn bẩy so với lượng giao dịch')}
 ${row('taker1','Mua/bán chủ động 1h',r2(c.taker1),c.taker1>=1.05?'up':c.taker1<=0.95?'dn':'','>1: lệnh market mua nhiều hơn bán')}
 ${row('taker4','Mua/bán chủ động 4h',r2(c.taker4),c.taker4>=1.05?'up':c.taker4<=0.95?'dn':'')}
 ${row('top','Top trader long/short',r2(c.top)+(c.top_d24!=null?` <span class="mu">(${c.top_d24>=0?'+':''}${r2(c.top_d24)}/24h)</span>`:''),'','Vị thế long/short của 20% tài khoản lớn nhất')}
 ${row('glob','Tài khoản long/short',r2(c.glob)+(c.glob_long_pct!=null?` <span class="mu">(${P(c.glob_long_pct,0)} long)</span>`:''))}
 ${row('glob_d24','… thay đổi 24h',c.glob_d24==null?'–':(c.glob_d24>=0?'+':'')+r2(c.glob_d24))}</table>
 ${(L.nhan_dinh||[]).length?`<ul class="warn">${L.nhan_dinh.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:''}
 <div class="note">Kiểm chứng 4.321 lần tăng nóng: OI tăng mạnh và đám đông nghiêng long thì giá dễ thấp hơn sau 72h hơn một chút, nhưng short theo các chỉ số này <b>vẫn không có lãi ổn định sau phí</b>. Dùng để hiểu lực mua bán.</div></div>`;}
function longHoi(p){if(!p)return'';return `<div class="box plan"><div class="bh"><b class="up">▲ Cách vào lệnh LONG HỒI (thử nghiệm)</b><span class="mu">rủi ro ${(+p.rui_ro_pct).toFixed(2).replace(/\.?0+$/,'')}% vốn</span></div><table class="t num">
 <tr><td class="mu">① Mở lệnh LONG ngay</td><td>giá ~${fx(p.vao)}</td></tr><tr><td class="mu">② Đặt cắt lỗ (Stop Loss)</td><td class="dn">${fx(p.sl)} <small>(−${p.sl_pct}%)</small></td></tr>
 ${p.tp?`<tr><td class="mu">③ Đặt chốt lời (Take Profit)</td><td class="up">${fx(p.tp)} <small>(+${p.tp_pct}%)</small><br><small class="mu">chưa chạm thì đóng lệnh lúc ${hmd(p.thoat_luc_ms)}</small></td></tr>`:`<tr><td class="mu">③ Không đặt chốt lời</td><td>đóng lệnh lúc ${hmd(p.thoat_luc_ms)}</td></tr>`}
 <tr><td class="mu">Khối lượng lệnh</td><td>~${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT<br><small class="mu">mất ${(+p.rui_ro_pct).toFixed(2).replace(/\.?0+$/,'')}% vốn nếu chạm cắt lỗ · đòn bẩy tối đa x${p.don_bay_toi_da}</small></td></tr></table>
 <div class="note" style="margin-top:4px">Đúng như kiểm chứng: vào ngay, cắt lỗ −20%, chốt lời +20% (thắng ~67–70%), tối đa 72 giờ. Rủi ro tối đa 0,5% vốn vì lợi thế yếu${p.so_coin_cung_dot?`; đang có <b>${p.so_coin_cung_dot} coin</b> sập cùng đợt nên tổng rủi ro mọi lệnh long hồi giữ ở 1% vốn (mỗi coin ${(+p.rui_ro_pct).toFixed(2)}%)`:''}.</div></div>`;}
function plan(side,p,kc){if(!p)return'';const s=side==='SHORT',nong=S.info&&S.info.danh_sach!=='sap_nong';return `<div class="box plan ${s?'s':''}"><div class="bh"><b class="${s?'dn':'up'}">${nong&&s?'SHORT tham khảo – không phải điểm vào':'Kịch bản '+side+' tham khảo'}</b>
 <button class="btn ${shown(side)?'on':''}" data-show="${side}">${shown(side)?'Ẩn':'Hiện'} trên biểu đồ</button></div><table class="t num">
 <tr><td class="mu">Giá vào (hiện tại)</td><td>${fx(p.vao)}</td></tr><tr><td class="mu">Cắt lỗ</td><td class="dn">${fx(p.sl)} (${p.sl_pct.toFixed(1)}%)</td></tr>
 <tr><td class="mu">Chốt lời 1,5R / 2R / 3R</td><td class="up">${fx(p.tp1)} / ${fx(p.tp2)} / ${fx(p.tp3)}</td></tr>
 <tr><td class="mu">Giá trị lệnh (mất ${S.rui_ro_pct}% của ${S.von} USDT)</td><td>${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT</td></tr>
 <tr><td class="mu">Đòn bẩy tối đa an toàn</td><td>x${p.don_bay_toi_da}</td></tr></table>
 ${p.qua_xa?'<span class="tag no" style="margin-top:4px">Cắt lỗ xa hơn 25% – không nên vào</span>':''}
 <div class="note" style="margin-top:4px">${s?(nong?'Cắt lỗ trên đỉnh 24h + 2 ATR(1h)':'Cắt lỗ trên giá vào 2 ATR(1h)'):'Cắt lỗ dưới giá vào 2 ATR(1h)'}  · <b>Đây không phải điểm vào</b>: phiếu này chỉ giúp tính khối lượng nếu bạn tự quyết. Cách vào gần giống nhất (“${esc(kc.ten)}”) trong kiểm chứng: ${esc(kc.trong_mau)} (2024-01..2025-06), ${esc(kc.ngoai_mau)} (2025-07..nay) – hòa vốn hoặc lỗ.</div></div>`;}
const shown=side=>SHOW[side]??!(S&&S.ket_luan&&S.ket_luan.muc==='cam');
const LEAN={SHORT:'▼ SHORT',LONG:'▲ LONG',CAM:'⛔ CẤM',N:'–'};
const QDT={LONG:'▲ NÊN LONG',SHORT:'▼ NÊN SHORT','KHÔNG VÀO':'⛔ KHÔNG VÀO LỆNH','CHỜ':'⏸ CHƯA VÀO LỆNH'};
const C95=(tb,ci)=>ci?[tb-(tb-ci[0])*1.96/1.645,tb+(ci[1]-tb)*1.96/1.645].map(x=>(x>0?'+':'')+x.toFixed(2)):['–','–'];   // đổi khoảng tin cậy 90% → 95%
function huongDan(p,side){if(!p)return'';if(p.cho_kich_hoat)return `<details class="must" style="margin-top:10px"><summary style="cursor:pointer"><b>📱 Cách đặt LỆNH CHỜ BÁN trên Binance</b></summary><ol style="margin:6px 0 0;padding-left:18px">
 <li>Mở Binance → <b>Futures (Hợp đồng) USDⓈ-M</b> → chọn đúng coin → <b>Isolated (Ký quỹ riêng)</b>, đòn bẩy <b>không quá x${p.don_bay_toi_da}</b>.</li>
 <li>Chọn loại lệnh <b>Stop Market</b> (lệnh dừng thị trường). <b>Giá kích hoạt (Stop price): ${fx(p.vao)}</b>, chọn theo <b>Giá gần nhất (Last)</b>.</li>
 <li>Nhập khối lượng <b>~${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT</b>, bật <b>TP/SL</b>: Cắt lỗ <b>${fx(p.sl)}</b>, Chốt lời <b>${fx(p.tp1)}</b>, rồi bấm <b class="dn">Bán / Short</b>.</li>
 <li>Lệnh nằm chờ; giá thủng ${fx(p.vao)} là tự khớp. Khi phần mềm báo <b>mức gãy mới</b> (giá lập đỉnh mới): <b>hủy lệnh chờ cũ, đặt lại</b> theo số mới.</li>
 <li>Sau khi khớp: chưa chạm cắt lỗ / chốt lời thì đóng lệnh sau tối đa 72 giờ. Không dời cắt lỗ ra xa.</li></ol></details>`;return `<details class="must" style="margin-top:10px"><summary style="cursor:pointer"><b>📱 Cách đặt lệnh trên Binance (an toàn)</b></summary><ol style="margin:6px 0 0;padding-left:18px">
 <li>Mở Binance → <b>Futures (Hợp đồng) USDⓈ-M</b> → chọn đúng coin.</li>
 <li>Chọn chế độ ký quỹ <b>Isolated (Ký quỹ riêng)</b> – nếu sai chỉ mất tiền của lệnh này.</li>
 <li>Đặt đòn bẩy <b>không quá x${p.don_bay_toi_da}</b> (thấp hơn càng an toàn).</li>
 <li>Nhập khối lượng <b>~${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT</b> rồi bấm <b class="${side==='SHORT'?'dn':'up'}">${side==='SHORT'?'Mở Short / Bán':'Mở Long / Mua'}</b>.</li>
 <li><b>Ngay sau đó</b> đặt <b>Cắt lỗ (Stop Loss) ${fx(p.sl)}</b>${p.tp1?` và <b>Chốt lời (Take Profit) ${fx(p.tp1)}</b>`:''} – dùng mục TP/SL của vị thế.</li>
 <li>Đặt báo thức giờ phải đóng lệnh. Không dời cắt lỗ ra xa, không nhồi thêm lệnh để gỡ.</li></ol></details>`;}
function klBox(K,q){if(!K)return'';const d=K.diem||{},B=K.bang||[],L=(q&&q.lenh)||(K.huong==='LONG'||K.huong==='SHORT'?K.huong:K.muc==='cam'?'KHÔNG VÀO':'CHỜ');
 const info=S&&S.info,gl=K.huong==='LONG'&&info&&info.ke_hoach_long,tp=K.tin&&K.huong==='SHORT'?tinBox(S.sym):'';
 const lam=K.neu_bat_buoc||(L==='CHỜ'?'Không cần làm gì. Khi có điểm vào, phần mềm sẽ báo (chuông 🔔, Telegram, điện thoại).':'');
 return `<div class="kl ${QDC[L]||K.muc}"><div class="k1"><span>🧭 Nên làm gì?</span><span>${esc((S&&S.sym||'').replace(/USDT$/,''))}</span></div>
 <div class="k2">${QDT[L]||esc(L)}</div><div class="k3"><b>${esc(K.nhan)}</b>${K.do_tin_cay?`<br>${esc(K.do_tin_cay)}`:''}</div>
 ${lam?`<div class="must"><b>👉 Làm gì bây giờ:</b> ${esc(lam)}</div>`:''}${sigBox(K)}${gl?longHoi(gl):''}${tp}
 ${huongDan(K.ke_hoach_short||gl||(K.tin&&K.tin.ke_hoach)||null,K.huong)}
 ${(K.ly_do||[]).filter(Boolean).length?`<details style="margin-top:8px"><summary class="note" style="cursor:pointer">Vì sao? (bấm để xem)</summary><ul style="margin:6px 0 0">${K.ly_do.filter(Boolean).map(x=>`<li>${esc(x)}</li>`).join('')}</ul></details>`:''}
 ${B.length?`<details style="margin-top:6px"><summary class="note" style="cursor:pointer">Bảng chấm ${B.length} chỉ số (chỉ để tham khảo, không quyết định lệnh)</summary><div class="votes" style="margin-top:8px"><div class="vt"><b class="dn">${d.SHORT||0}</b><span>chỉ số nghiêng SHORT</span></div><div class="vt"><b class="up">${d.LONG||0}</b><span>chỉ số nghiêng LONG</span></div><div class="vt"><b class="${d.CAM?'dn':'mu'}">${d.CAM||0}</b><span>luật cấm vào lệnh</span></div></div><table class="sc">${B.map(r=>`<tr><td>${esc(r.chi_so)}<span class="ev">${esc(r.bang_chung)}</span></td><td class="num">${esc(r.gia_tri)}</td><td><span class="lean ${r.nghieng||'N'}">${LEAN[r.nghieng||'N']}</span></td></tr>`).join('')}</table>
 <div class="note" style="margin-top:6px">Nhiều chỉ số cùng nghiêng một phía <b>không</b> có nghĩa là nên vào lệnh: gộp các chỉ số lại đã được kiểm chứng là không có lãi trên dữ liệu mới.</div></details>`:''}</div>`;}
function qdBox(d){return'';}
const GLOSS=[['LONG','Mua, kiếm lời khi giá TĂNG.'],['SHORT','Bán trước, kiếm lời khi giá GIẢM.'],['Cắt lỗ (Stop Loss, SL)','Mức giá tự đóng lệnh để chặn lỗ. Luôn đặt ngay khi mở lệnh.'],['Chốt lời (Take Profit, TP)','Mức giá tự đóng lệnh để lấy lãi.'],
 ['R','Số tiền bạn chấp nhận mất nếu chạm cắt lỗ. +0,1R/lệnh: rủi ro 10 USDT thì trung bình lãi ~1 USDT mỗi lệnh.'],['Khối lượng lệnh','Tổng giá trị vị thế (đã gồm đòn bẩy). Phần mềm tính sao cho chạm cắt lỗ chỉ mất đúng % rủi ro bạn cài.'],
 ['Đòn bẩy','Nhân khối lượng lệnh so với tiền ký quỹ. Đòn bẩy cao không làm lãi nhiều hơn nếu khối lượng giữ nguyên, nhưng làm dễ bị thanh lý.'],['Thanh lý (cháy tài khoản lệnh)','Sàn tự đóng lệnh khi lỗ hết tiền ký quỹ. Đòn bẩy “tối đa an toàn” giữ giá thanh lý xa gấp ~2 lần cắt lỗ.'],
 ['Isolated (Ký quỹ riêng)','Mỗi lệnh dùng tiền riêng – lệnh này cháy không kéo theo cả tài khoản. Nên dùng.'],['Funding','Phí trao đổi giữa người long và short (thường 8 giờ/lần). Dương: người long trả cho người short. Âm: ngược lại.'],
 ['OI (hợp đồng mở)','Tổng giá trị các lệnh đang mở. OI tăng = có thêm tiền đặt cược vào coin.'],['Tỷ lệ long/short tài khoản','Số tài khoản đang long chia số đang short. Từ 2 trở lên = đám đông nghiêng hẳn về tăng.'],
 ['Nến 1 giờ đóng cửa','Giá cuối cùng của mỗi khung 1 giờ (biểu đồ chọn 1h). Phần mềm chỉ tính khi nến đã đóng.'],['EMA 20 ngày','Giá trung bình (ưu tiên gần đây) 20 ngày. Giá trên EMA = xu hướng tăng.'],['ATR','Biên độ dao động trung bình của 1 cây nến – dùng để đặt cắt lỗ.'],
 ['Kiểm chứng trong mẫu / ngoài mẫu','Trong mẫu: dữ liệu dùng để tìm ra quy tắc (dễ đẹp hơn thực tế). Ngoài mẫu: dữ liệu mới để thử lại – đáng tin hơn.'],
 ['Khoảng tin cậy 95%','Khoảng mà lãi trung bình thật có khả năng cao nằm trong. Nếu khoảng này có số âm thì chưa chắc cách vào lệnh có lãi.'],['Thử nghiệm','Có lãi trong quá khứ nhưng mỏng, có thể bằng 0 trong tương lai. Chỉ dùng vốn nhỏ.']];
function glossBox(){return `<details class="box"><summary style="cursor:pointer"><b>📖 Giải thích từ ngữ</b> <span class="mu">– LONG, SHORT, cắt lỗ, R, funding, đòn bẩy…</span></summary><table class="sc" style="margin-top:6px">${GLOSS.map(([a,b])=>`<tr><td style="width:38%"><b>${esc(a)}</b></td><td style="text-align:left;white-space:normal;font-weight:400">${esc(b)}</td></tr>`).join('')}</table></details>`;}
function bdBox(sym){const x=BDM[sym];if(!x)return'';const t=x.huong==='tang',K=(KC&&KC.bat_dau&&KC.bat_dau.nhom||{})[x.huong]||{},a=K.truoc,b=K.sau;
 const rg=k=>a&&b?`<b>${P(Math.min(a[k],b[k]),0)}–${P(Math.max(a[k],b[k]),0)}</b>`:'–';
 return `<div class="box" style="border-left:3px solid var(--${t?'up':'dn'})"><div class="bh"><b>⏱️ Báo sớm: coin BẮT ĐẦU ${t?'TĂNG':'GIẢM'}</b><span class="mu">${x.gio==0?'nến vừa đóng':x.gio+' giờ trước'}</span></div>
 <div>${t?'Tăng':'Giảm'} <b class="${t?'up':'dn'}">${SP(x.r4,1)}</b> trong 4 giờ (lúc ${hm(x.t)}, giá ${fx(x.gia_luc_bao)}); 24h ${SP(x.r24,0)} · volume 24h ${big(x.vol24)} USDT. Từ lúc báo đến giờ: <b class="${x.so_voi_luc_bao>=0?'up':'dn'}">${SP(x.so_voi_luc_bao,1)}</b>.</div>
 <div class="note" style="margin-top:6px">Lịch sử các lần tương tự (2024–2026), trong 24 giờ sau: chạy tiếp thêm 10%: ${rg('tiep10')} · quay đầu 10%: ${rg('quay10')} · sau 24h giá vẫn ${t?'cao':'thấp'} hơn: ${rg('cung_huong24')}.</div>
 <div class="must" style="margin-top:8px">👉 <b>Chỉ để theo dõi, không phải lệnh.</b> Vào ${t?'LONG theo':'SHORT theo'} hay ${t?'SHORT':'LONG'} ngược lại lúc này đều chưa có lãi ổn định sau phí. Nếu tự vào: vốn nhỏ, đặt cắt lỗ ngay. Lệnh LONG/SHORT đã kiểm chứng xem ở thẻ “Nên làm gì?”.</div></div>`;}
async function canKC(){if(KC)return;try{KC=await api('/api/kiem_chung');}catch(e){}}
function dhBox(T){if(!T)return'';const x=T.dau_hieu;
 const tang='<div class="note" style="margin-top:6px">📈 <b>Sắp tăng:</b> chưa có chỉ số nào báo trước giá tăng ổn định (đã thử 40 điều kiện trên 761 coin 2024–2026). Phần mềm chỉ báo LONG khi cả thị trường sập (long hồi, tab Giảm sâu).</div>';
 if(!x)return `<div class="box" style="margin-top:10px"><div class="bh"><b>📡 Dấu hiệu sắp tăng / sắp giảm</b></div><div class="note">Coin có volume 24h dưới 20 triệu USDT: không xét dấu hiệu (kiểm chứng chỉ dùng coin đủ thanh khoản).</div>${tang}</div>`;
 const t=x.thong_ke,a=t&&t.truoc,b=t&&t.sau,f=(T.coin||{}).funding;
 const li=x.ds.map(d=>{const h=d.hang==null?'–':d.ma==='fund'?`thấp hơn ${Math.round((1-d.hang)*100)}% coin`:`cao hơn ${Math.round(d.hang*100)}% coin`;
  return `<div class="pv"><div><b>${d.dat?'✔':'✖'} ${esc(d.ten)}</b><span class="${d.dat?'dn':'mu'}">${d.dat?'CÓ':'chưa'}</span></div><div class="num">${esc(d.gia_tri)} · ${h}</div><small>${esc(d.dk)}</small></div>`;}).join('');
 return `<div class="box" style="margin-top:10px"><div class="bh"><b>📡 Dấu hiệu sắp giảm (4 giờ tới)</b>${x.so>=2?DHB(x):`<span class="mu">${x.so}/3 dấu hiệu</span>`}</div>
 <div class="pvl">${li}</div>
 ${t?`<div class="note" style="margin-top:6px">Lịch sử khi <b>${esc(t.ten.toLowerCase())}</b>: <b class="dn">${P(a.giam4,0)}–${P(b.giam4,0)}</b> số lần giá thấp hơn sau 4h (bình thường 53%), trung bình ${a.tb4>0?'+':''}${a.tb4}% đến ${b.tb4>0?'+':''}${b.tb4}%.
  Nếu short thử 4h, sau phí + funding: ${a.short>0?'+':''}${a.short}% [${a.ci_short[0]}, ${a.ci_short[1]}] và ${b.short>0?'+':''}${b.short}% [${b.ci_short[0]}, ${b.ci_short[1]}] – <b>chưa chắc có lãi</b>.</div>
  <div class="note" style="margin-top:4px">👉 Đây là <b>cảnh báo</b>, không phải lệnh short: đừng long đuổi; đang long thì cân nhắc chốt lời.${f<0?` Funding đang âm: người SHORT phải <b>trả</b> ${(Math.abs(f)*100).toFixed(4)}% mỗi kỳ.`:''}</div>`
  :`<div class="note" style="margin-top:6px">Chưa đủ 2/3 dấu hiệu – không cảnh báo. Có từ 2 dấu hiệu thì lịch sử ~58% số lần giá thấp hơn sau 4h (bình thường 53%); đủ 3/3 thì 61–67%.</div>`}
 ${tang}</div>`;}
function thBox(T){if(!T)return'';const S2=T.san||{},Pp=T.phieu||{},c=T.coin||{},o=c.oi||{};
 const rows=Object.entries(S2.san||{}).map(([n,v])=>`<tr><td>${esc(n)}</td><td class="num">${fx(v.gia)}</td><td class="num ${v.pct24>=0?'up':'dn'}">${v.pct24==null?'–':(v.pct24>=0?'+':'')+(+v.pct24).toFixed(1)+'%'}</td><td class="num ${v.funding>=0.0005?'dn':v.funding<0?'up':''}">${FU(v.funding)}</td><td class="num">${v.oi?big(v.oi):'–'}</td><td class="num">${v.vol24?big(v.vol24):'–'}</td></tr>`).join('');
 return `<details class="box" style="margin-top:10px"><summary style="cursor:pointer"><b>📊 Số liệu chi tiết từ 6 sàn</b> <span class="mu">– ${S2.so_san||0} sàn · phiếu ${PH(Pp)}</span></summary>
 <table class="sc" style="margin-top:8px"><tr class="mu"><td>Sàn</td><td>Giá</td><td>24h</td><td>Funding</td><td>OI</td><td>KL 24h</td></tr>${rows}
 <tr><td><b>Tổng</b></td><td></td><td></td><td class="num">${FU(S2.funding_tb)}<br><small class="mu">TB theo OI · ${S2.funding_duong||0}+/${S2.funding_am||0}−</small></td><td class="num">${S2.oi_tong?big(S2.oi_tong):'–'}</td><td class="num">${S2.vol_tong?big(S2.vol_tong):'–'}</td></tr></table>
 <div class="note" style="margin-top:4px">Funding Hyperliquid đã đổi ra kỳ 8 giờ; sàn khác là kỳ gần nhất của sàn đó. OI Binance 4h ${SP(o.oi4,0)} · 24h ${SP(o.oi24,0)}${S2.oi4_san_khac!=null?` · OI các sàn khác 4h ${SP(S2.oi4_san_khac,0)}`:''}${S2.oi24_san_khac!=null?` · 24h ${SP(S2.oi24_san_khac,0)}`:''}${S2.oi4_san_khac==null?' · OI các sàn khác thay đổi: cần phần mềm chạy ≥4 giờ':''}.</div>
 <div class="note" style="margin-top:6px">Chỉ số Binance: 4h ${SP(c.r4)} · 24h ${SP(c.pct24/100)} · 7 ngày ${SP(c.r7)} · so với EMA 20 ngày ${SP(c.xe20)} · vị trí trong biên độ 30 ngày ${P(c.pos30,0)} · KL 24h gấp ${c.vsurge==null?'–':(+c.vsurge).toFixed(1)} lần TB 7 ngày · biên độ 1h TB ${P(c.atrp,2)}</div>
 <div class="pvl">${(Pp.chi_tiet||[]).map(x=>`<div class="pv"><div><b>${esc(x.ten)}</b><span class="lean ${x.huong>0?'LONG':x.huong<0?'SHORT':'N'}">${x.huong>0?'▲ LONG':x.huong<0?'▼ SHORT':'–'}</span></div><div class="num">${esc(x.gia_tri)}</div><small>${esc(x.y)}</small></div>`).join('')}
 <div class="pv"><div><b>Tổng phiếu ${PH(Pp)}</b><span>${esc(Pp.nghieng||'')}</span></div></div></div>
 <div class="note" style="margin-top:6px">⚠️ Phiếu <b>không</b> quyết định lệnh: kiểm chứng 758 coin (2024–2026) cho thấy gộp 6 chỉ số này không có lãi ổn định – lãi ở giai đoạn này thì lỗ ở giai đoạn kia. Xem trang Kiểm chứng.</div></details>`;}
function sigBox(K){const p=K.ke_hoach_short,T=K.thong_ke_short;if(!p&&!T)return'';
 if(p&&p.cho_kich_hoat)return `<div class="box plan s" style="margin-top:10px"><div class="bh"><b class="dn">⏳ Đặt sẵn LỆNH CHỜ BÁN (vào sớm)</b><span class="mu">rủi ro ${p.rui_ro_pct}% vốn</span></div><table class="t num">
 <tr><td class="mu">① Lệnh chờ bán (Stop Market)</td><td>giá kích hoạt <b class="dn">${fx(p.vao)}</b><br><small class="mu">giá hiện tại ${fx(S&&S.gia)} – thủng mức này là khớp, không đợi nến đóng</small></td></tr>
 <tr><td class="mu">② Cắt lỗ (Stop Loss)</td><td class="dn">${fx(p.sl)} <small>(+${p.sl_pct.toFixed(1)}%)</small></td></tr>
 <tr><td class="mu">③ Chốt lời (Take Profit)</td><td class="up">${fx(p.tp1)}<br><small class="mu">hoặc ${fx(p.tp2)} nếu muốn chờ lâu hơn</small></td></tr>
 <tr><td class="mu">④ Sau khi khớp</td><td>giữ tối đa 72 giờ</td></tr>
 <tr><td class="mu">Khối lượng lệnh</td><td>~${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT<br><small class="mu">chạm cắt lỗ mất ${(+p.rui_ro_usdt).toFixed(2)} USDT · đòn bẩy tối đa x${p.don_bay_toi_da}</small></td></tr></table>
 <div class="note" style="margin-top:4px">Giá lập đỉnh mới thì mức gãy dời lên – phần mềm báo, bạn hủy lệnh chờ cũ và đặt lại. Kiểm chứng vào sớm kiểu này: lãi tương đương đợi nến đóng (+0,09R / +0,16R mỗi lệnh ở 2 giai đoạn) nhưng vào gần đỉnh hơn ~3%.</div></div>`;
 const r=(x,k)=>{if(!x)return'<td colspan=3>–</td>';const c=C95(x.tbR,x.ci90);return `<td>${x.tbR>0?'+':''}${x.tbR.toFixed(2)}R <span class="mu">[${c[0]}, ${c[1]}]</span></td><td>${x.thang_pct}%</td><td>${x.n}</td>`;};
 const tk=T?`<table class="sc" style="margin-top:8px"><tr><td></td><td>lãi TB mỗi lệnh [khoảng tin cậy 95%]</td><td>thắng</td><td>số lệnh</td></tr>${Object.entries(T).map(([n,v])=>`<tr><td>${esc(n)} – trước 07/2025</td>${r(v.trong_mau)}</tr><tr><td>${esc(n)} – từ 07/2025</td>${r(v.ngoai_mau)}</tr>`).join('')}</table><div class="note" style="margin-top:4px">1R = số tiền mất khi chạm cắt lỗ. +0,1R nghĩa là rủi ro 10 USDT thì lãi trung bình ~1 USDT mỗi lệnh. Khoảng tin cậy có số âm = <b>chưa chắc có lãi</b>. Quy tắc được chọn sau khi xem cả hai giai đoạn nên kết quả thật có thể kém hơn.</div>`:'';
 return `${p?`<div class="box plan s" style="margin-top:10px"><div class="bh"><b class="dn">🔻 Cách vào lệnh SHORT</b><span class="mu">rủi ro ${p.rui_ro_pct}% vốn</span></div><table class="t num">
 <tr><td class="mu">① Mở lệnh SHORT</td><td>giá ~${fx(p.vao)}<br><b class="dn">trước ${hm(p.vao_truoc_ms)} (giờ VN)</b></td></tr>
 <tr><td class="mu">② Đặt cắt lỗ (Stop Loss)</td><td class="dn">${fx(p.sl)} <small>(+${p.sl_pct.toFixed(1)}%)</small></td></tr>
 <tr><td class="mu">③ Đặt chốt lời (Take Profit)</td><td class="up">${fx(p.tp1)}<br><small class="mu">hoặc ${fx(p.tp2)} nếu muốn chờ lâu hơn</small></td></tr>
 <tr><td class="mu">④ Hết giờ</td><td>chưa chạm thì đóng lệnh lúc ${hmd(p.dong_truoc_ms)}</td></tr>
 <tr><td class="mu">Khối lượng lệnh</td><td>~${Math.round(p.gia_tri_lenh).toLocaleString('en-US')} USDT<br><small class="mu">chạm cắt lỗ mất ${(+p.rui_ro_usdt).toFixed(2)} USDT · đòn bẩy tối đa x${p.don_bay_toi_da}</small></td></tr></table>
 <div class="note" style="margin-top:4px">Quá giờ vào thì <b>bỏ</b>, không đuổi theo. Đặt cắt lỗ ngay khi mở lệnh. Thua 5–8 lệnh liên tiếp là bình thường – giữ nguyên khối lượng.</div></div>`:''}
 ${tk?`<details style="margin-top:8px" ${p?'open':''}><summary class="note" style="cursor:pointer">Tín hiệu này từng lãi bao nhiêu? (sau phí + funding)</summary>${tk}</details>`:''}`;}
async function loadSide(){if(!SYM)return;const s=SYM;let d;try{d=await api('/api/san/coin?s='+s);}catch(e){return;}if(s!==SYM)return;
 if(d.error){$('#side').innerHTML=`<div class="empty">${esc(d.error)}</div>`;return;}S=d;renderSide();}
function renderSide(){const d=S;if(!d)return;const s=d.sym,kh=d.ke_hoach||{},kc=d.kiem_chung||{},nong=!!d.info&&['dang_nong','da_nong'].includes(d.info.danh_sach);
 const K=d.ket_luan||{};if(BDM[s]&&!KC)canKC().then(()=>{if(S===d)renderSide();});$('#side').innerHTML=`${klBox(d.ket_luan,d.quyet_dinh)}${bdBox(s)}${dhBox(d.tong_hop)}${thBox(d.tong_hop)}<h4>Chi tiết ${esc(s.replace(/USDT$/,''))}</h4>${K.tin&&K.huong==='SHORT'?'':tinBox(s)}${infoBox(d.info)}${lmbBox(d.luc_mua_ban)}
 <h4>${d.ket_luan&&d.ket_luan.ke_hoach_short?'Kịch bản khác':'Kịch bản tham khảo'}</h4>${d.info&&d.info.danh_sach==='giam_sau'?'<div class="note" style="margin:0 2px 8px">Coin vừa giảm sâu: không hiện kịch bản SHORT – short tiếp lỗ ở cả hai giai đoạn kiểm chứng.</div>':`${nong?'<div class="note" style="margin:0 2px 8px">Coin nóng: không hiện kịch bản LONG – mọi cách long coin nóng đều lỗ sau phí trong kiểm chứng.</div>':plan('LONG',kh.LONG,kc.LONG||{})}${d.ket_luan&&d.ket_luan.ke_hoach_short?'<div class="note" style="margin:0 2px 8px">Đang có tín hiệu SHORT: làm theo khung “Nên làm gì?” ở trên cùng.</div>':plan('SHORT',kh.SHORT,kc.SHORT||{})}`}
 <div class="disc"><b>Đọc trước khi vào lệnh.</b> Phần mềm chỉ báo điểm vào khi cách vào đó từng có lãi trong kiểm chứng 2024–2026 (mọi cặp USDT, đã trừ phí, trượt giá, funding):
 <b>SHORT NGAY</b> sau tin hủy niêm yết spot, <b>SHORT NGAY</b> khi coin nóng gãy đà tăng (thử nghiệm), <b>LONG HỒI NGAY</b> khi cả thị trường sập (thử nghiệm). Ngoài các trường hợp này: <b>chưa có điểm vào</b> – long hay short đều lỗ trung bình sau phí.
 Luôn đặt cắt lỗ. Phần mềm không đặt lệnh.<br><br>Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</div>
 ${glossBox()}<div class="note" style="margin-top:8px">Mọi giờ hiển thị theo giờ Việt Nam (UTC+7). Biểu đồ: TradingView Lightweight Charts™ (Apache 2.0).</div>`;
 drawLines();}
$('#side').onclick=e=>{const b=e.target.closest('[data-show]');if(!b)return;SHOW[b.dataset.show]=!shown(b.dataset.show);renderSide();drawLines();};

// ---------------------------------------------------------------- KIỂM CHỨNG
let KC=null;
function thsKC(T){if(!T)return'';const K=T.ket_qua||{},r=x=>x?`<td class="${x.tbR>0?'up':'dn'}">${x.tbR>0?'+':''}${x.tbR.toFixed(3)}R</td><td class="mu">[${C95(x.tbR,x.ci90).join(', ')}]</td><td>${x.thang_pct}%</td><td>${x.n} (${x.so_ngay} ngày)</td><td>${x.bo_3_ngay_tot_nhat_tbR>0?'+':''}${x.bo_3_ngay_tot_nhat_tbR}R</td>`:'';
 return `<h3 style="margin-top:16px">🔻 Tín hiệu SHORT coin nóng (thử nghiệm)</h3><p class="lead">${esc(T.dinh_nghia)} ${esc(T.giai_doan)}. Khoảng ${T.so_tin_hieu_moi_thang} tín hiệu/tháng.</p>
 <table class="d"><tr><th>Cách vào</th><th>TB/lệnh</th><th>khoảng tin cậy 95%</th><th>thắng</th><th>số lệnh</th><th>bỏ 3 ngày tốt nhất</th></tr>${Object.entries(K).map(([n,v])=>`<tr><td>${esc(n)} – trong mẫu</td>${r(v.trong_mau)}</tr><tr><td>${esc(n)} – ngoài mẫu</td>${r(v.ngoai_mau)}</tr>`).join('')}</table>
 <div class="note" style="margin-top:6px">Đối chứng ngoài mẫu: cùng cách vào nhưng không lọc đám đông ${T.doi_chung.khong_loc_dam_dong_ngoai_mau_tbR}R/lệnh; đo đám đông lúc gãy thay vì lúc nóng +${T.doi_chung.do_dam_dong_luc_gay_thay_vi_luc_nong_ngoai_mau_tbR}R – lợi thế chỉ nằm ở điều kiện TẠI LÚC NÓNG.</div>
 <div class="verdict w">⚠️ <span>${(T.canh_bao||[]).map(esc).join(' ')}</span></div>`;}
function bdKC(B){if(!B||!B.nhom)return'';const c=x=>x?`<td>${x.n}</td><td class="up">${P(x.tiep10,0)}</td><td class="dn">${P(x.quay10,0)}</td><td>${P(x.cung_huong24,0)}</td><td class="mu">${x.theo.tbR>0?'+':''}${x.theo.tbR}R [${x.theo.ci95.join(', ')}]</td><td class="mu">${x.nguoc.tbR>0?'+':''}${x.nguoc.tbR}R [${x.nguoc.ci95.join(', ')}]</td>`:'';
 const row=(k,n)=>`<tr><td>${n} – trước 07/2025</td>${c(B.nhom[k].truoc)}</tr><tr><td>${n} – từ 07/2025</td>${c(B.nhom[k].sau)}</tr>`;
 return `<div class="box" style="margin-top:12px"><div class="bh"><b>⏱️ Báo sớm: coin bắt đầu tăng / giảm mạnh</b><span class="mu">~${B.so_moi_ngay} lần/ngày</span></div><div class="note">${esc(B.dinh_nghia)} ${esc(B.chi_phi)}</div>
 <div style="overflow-x:auto"><table class="sc" style="margin-top:8px"><tr class="mu"><td></td><td>số lần</td><td>chạy tiếp 10% (24h)</td><td>quay đầu 10% (24h)</td><td>sau 24h vẫn cùng hướng</td><td>vào THEO hướng [95%]</td><td>vào NGƯỢC hướng [95%]</td></tr>${row('tang','🚀 Bắt đầu tăng')}${row('giam','🔻 Bắt đầu giảm')}</table></div>
 <div class="note" style="margin-top:6px"><b>Kết luận:</b> ${esc(B.ket_luan)}</div></div>`;}
function dhKC(K){if(!K||!K.dau_hieu)return'';
 const c=v=>v?`<td>${P(v.giam4,0)}</td><td class="${v.tb4<0?'dn':'up'}">${v.tb4>0?'+':''}${v.tb4}% <span class="mu">[${v.ci4[0]}, ${v.ci4[1]}]</span></td><td class="${v.ci_short[0]>0?'up':'mu'}">${v.short>0?'+':''}${v.short}% <span class="mu">[${v.ci_short[0]}, ${v.ci_short[1]}]</span></td>`:'';
 const row=x=>`<tr><td>${esc(x.ten)}${x.dk?`<br><small class="mu">${esc(x.dk)}</small>`:''}</td><td class="mu">trước</td>${c(x.truoc)}</tr><tr><td></td><td class="mu">sau</td>${c(x.sau)}</tr>`;
 const thu=(K.da_thu||[]).map(x=>`<tr><td>${esc(x.ten)}</td>${['truoc','sau'].map(g=>`<td>${[4,24,72].map(h=>P(x[g]['len'+h],0)).join(' / ')}</td>`).join('')}<td>${x.on_dinh.length?esc(x.on_dinh.join(', ')):'<span class="mu">–</span>'}</td></tr>`).join('');
 return `<div class="box" style="margin-top:12px"><div class="bh"><b>📡 Dấu hiệu sắp tăng / sắp giảm</b><span class="mu">${(K.so_quan_sat||0).toLocaleString('en-US')} lần quan sát · ${K.so_coin} coin</span></div>
 <div class="note">${esc(K.dinh_nghia)} ${esc(K.chi_phi)} Giai đoạn: ${esc(K.giai_doan)}.</div>
 <div style="overflow-x:auto"><table class="sc" style="margin-top:8px"><tr class="mu"><td>Dấu hiệu</td><td></td><td>giá thấp hơn sau 4h</td><td>giá TB sau 4h [KTC 95%]</td><td>short 4h sau phí + funding</td></tr>${row(K.moc)}${K.dau_hieu.map(row).join('')}${K.muc.filter(x=>x.ma!=='≥2').map(row).join('')}</table></div>
 <div class="note" style="margin-top:6px"><b>Kết luận:</b> ${esc(K.ket_luan)}</div>
 <div class="note" style="margin-top:4px">📈 <b>Sắp tăng:</b> ${esc(K.sap_tang)}</div>
 <details style="margin-top:6px"><summary class="note" style="cursor:pointer">Toàn bộ ${K.so_da_thu} điều kiện đã thử (tỷ lệ giá CAO hơn sau 4h / 24h / 72h)</summary>
 <div style="overflow-x:auto"><table class="sc" style="margin-top:6px"><tr class="mu"><td>Điều kiện</td><td>trước 07/2025</td><td>từ 07/2025</td><td>ổn định cả 2 giai đoạn (so với thị trường)</td></tr>${thu}</table></div>
 <div class="note" style="margin-top:4px">Đa số coin giảm dần theo thời gian nên tỷ lệ giá cao hơn thường dưới 50% (mọi coin: khoảng 47% sau 4h). Một điều kiện chỉ đáng chú ý khi khác hẳn mốc này ở CẢ HAI giai đoạn.</div></details></div>`;}
function thKC(T){if(!T||!T.quy_tac)return'';
 const v=x=>x?`<td class="${x.tb_ngay>0?'up':'dn'}">${x.tb_ngay>0?'+':''}${x.tb_ngay.toFixed(2)}%</td><td class="mu">[${x.ci[0]}, ${x.ci[1]}]</td>`:'<td colspan=2>–</td>';
 const row=r=>`<tr><td><span class="lean ${r.huong}">${r.huong}</span> ${esc(r.ten.replace(/ → (LONG|SHORT).*$/,''))}</td>${v(r.IS)}${v(r.OOS)}</tr>`;
 const sk=T.san_khac||{};
 return `<div class="pc" style="margin-bottom:14px"><h3>🌐 Quyết định cho MỌI coin: có quy tắc nào dùng được?</h3>
 <p class="lead">${esc(T.dinh_nghia)} ${(T.so_quan_sat||0).toLocaleString('en-US')} lần quyết định, ${T.so_coin} coin, ${T.so_ngay} ngày. ${esc(T.chi_phi)}</p>
 <table class="d"><tr><th>Quy tắc (giữ 24 giờ)</th><th colspan=2>Trong mẫu: TB mỗi ngày [KTC 95%]</th><th colspan=2>Ngoài mẫu</th></tr>${T.quy_tac.map(row).join('')}</table>
 <table class="d" style="margin-top:10px"><tr><th>Gộp phiếu 6 chỉ số (như trong phần mềm)</th><th colspan=2>Trong mẫu</th><th colspan=2>Ngoài mẫu</th></tr>${((T.phieu||{}).ket_qua||[]).map(row).join('')}</table>
 ${sk.ket_qua?`<table class="d" style="margin-top:10px"><tr><th>Funding Binance so với Hyperliquid (${esc(sk.giai_doan||'')})</th><th colspan=2>Nửa đầu</th><th colspan=2>Nửa sau</th></tr>${sk.ket_qua.map(r=>`<tr><td><span class="lean ${r.huong}">${r.huong}</span> ${esc(r.ten.replace(/ → (LONG|SHORT).*$/,''))}</td>${v(r.A)}${v(r.B)}</tr>`).join('')}</table><div class="note" style="margin-top:4px">${esc(sk.tom_tat||'')}</div>`:''}
 <div class="verdict no">⛔ <span>${esc(T.ket_luan||'')}</span></div></div>`;}
async function loadKC(){if(!KC){try{KC=await api('/api/kiem_chung');}catch(e){return;}}const C=KC.coin_nong||{},T=KC.tin||{},O=KC.oi||{},M=KC.sap_nong||{},L=KC.ket_luan||{},G=KC.giam_sau||{};
 const R=v=>v==null?'–':`<span class="${v>0?'up':'dn'}">${v>0?'+':''}${(+v).toFixed(2)}R</span>`;
 const strat=Object.entries(C.chien_luoc||{}).map(([n,v])=>{const t=v['TP2.0']||Object.values(v)[0]||{},a=t.trong_mau||{},b=t.ngoai_mau||{};
  return `<tr><td>${esc(n)}</td><td>${(a.n||0).toLocaleString('en-US')}</td><td>${R(a.tbR)}</td><td>${a.thang??'–'}%</td><td>${(b.n||0).toLocaleString('en-US')}</td><td>${R(b.tbR)}</td><td>${b.thang??'–'}%</td></tr>`;}).join('');
 const bins=(M.bins||[]).slice(-6).reverse().map(b=>`<tr><td>top ${(100-b.phan_vi[0]*100).toFixed(1)}%</td><td class="up">${P(b.tang30)}</td><td class="dn">${P(b.giam20)}</td><td>${SP(b.r24_tv)}</td><td>${(b.n||0).toLocaleString('en-US')}</td></tr>`).join('');
 const k=(T.ket_qua||{}),tr=x=>x?`<td>${x.n} / ${x.so_tin}</td><td class="${x.tb>0?'up':'dn'}">${x.tb>0?'+':''}${x.tb}%</td><td>${x.thang}%</td><td>[${C95(x.tb,x.ktc90).join('%, ')}%]</td>`:'<td colspan=4>–</td>';
 const tin=[['Vào sau 30 phút','30'],['Vào sau 60 phút','60'],['Vào sau 120 phút','120']].map(([n,d])=>`<tr><td>${n} – trong mẫu</td>${tr(k[d+'_trong_mau'])}</tr><tr><td>${n} – ngoài mẫu</td>${tr(k[d+'_ngoai_mau'])}</tr>`).join('');
 const ci=x=>x&&x.ci90?`<span class="mu">[${C95(x.tbR,x.ci90).join(', ')}]</span>`:'';
 const kl=(L.chien_luoc||[]).map(c=>`<tr><td><span class="lean ${c.huong}">${c.huong}</span> ${esc(c.ten)}</td><td>${R(c.trong_mau.tbR)}</td><td>${ci(c.trong_mau)}</td><td>${R(c.ngoai_mau.tbR)}</td><td>${ci(c.ngoai_mau)}</td></tr>`).join('');
 const cs0=(L.co_so||{}),gp=L.gop_chi_so||{};
 const vv=(x,dv)=>x?`<span class="${x.tb>0?'up':'dn'}">${x.tb>0?'+':''}${dv==='%'?(x.tb*100).toFixed(1)+'%':x.tb.toFixed(2)+'R'}</span>`:'–';
 const gcl=(G.chien_luoc||[]).map(c=>`<tr><td><span class="lean ${c.huong}">${c.huong}</span> ${esc(c.ten)}</td><td>${vv(c.thi_truong_sap_trong_mau,c.don_vi)}</td><td>${vv(c.thi_truong_sap_ngoai_mau,c.don_vi)}</td><td>${vv(c.rieng_coin_trong_mau,c.don_vi)}</td><td>${vv(c.rieng_coin_ngoai_mau,c.don_vi)}</td></tr>`).join('');
 const GN=G.nhom||{},gs=GN.thi_truong_sap||{},gr=GN.rieng_coin||{};
 const gtre=(G.tre||[]).map(x=>`<tr><td>vào trễ ${x.gio} giờ</td><td>${vv(x.trong_mau,'R')}</td><td>${(x.trong_mau.tb_theo_ngay*100).toFixed(1)}%·ngày</td><td>${vv(x.ngoai_mau,'R')}</td><td>${(x.ngoai_mau.tb_theo_ngay*100).toFixed(1)}%·ngày</td></tr>`).join('');
 const gbox=G.so_su_kien?`<div class="pc" style="margin-bottom:14px"><h3>📉 Coin giảm sâu – có hồi mạnh không?</h3><p class="lead">${esc(G.dinh_nghia)} ${G.so_su_kien.toLocaleString('en-US')} lần, ${G.so_coin} coin.</p>
  <div class="stat"><div><span>Cả thị trường sập (BTC 24h &lt; −3%): cao hơn sau 72h</span><b class="big up">${P((gs.tat_ca||{}).cao_hon_72h,0)}</b></div><div><span>hồi ≥20% trong 72h</span><b class="big up">${P((gs.tat_ca||{}).hoi20_72h,0)}</b></div>
  <div><span>Giảm riêng lẻ: cao hơn sau 72h</span><b class="big">${P((gr.tat_ca||{}).cao_hon_72h,0)}</b></div><div><span>giảm thêm ≥20%</span><b class="big dn">${P((gr.tat_ca||{}).giam_them20_72h,0)}</b></div></div>
  <table class="d"><tr><th>Cách vào lệnh</th><th colspan=2 style="text-align:center">Thị trường sập: trong / ngoài mẫu</th><th colspan=2 style="text-align:center">Giảm riêng lẻ: trong / ngoài mẫu</th></tr>${gcl}</table>
  <table class="d" style="margin-top:10px"><tr><th>Long hồi khi thị trường sập (cắt lỗ −20%, giữ 72h)</th><th>trong mẫu</th><th>TB theo ngày</th><th>ngoài mẫu</th><th>TB theo ngày</th></tr>${gtre}</table>
  <div class="verdict w">⚠️ <span><b>Lợi thế YẾU:</b> long hồi khi cả thị trường sập dương ở cả hai giai đoạn, nhưng lãi dồn vào vài cú sập lớn (ví dụ ${(G.ngay_lon||[]).slice(0,3).map(x=>`${x.ngay}: ${x.so_coin} coin, TB ${SP(x.tb_giu72,0)}`).join('; ')}). Tính theo từng ngày sập chỉ khoảng +2%, ~55% số ngày có lãi; vào trễ hơn 2 giờ thì gần như mất lợi thế. Ngưỡng BTC −3% được chọn khi đã nhìn cả hai giai đoạn – độ tin cậy thấp hơn kịch bản tin hủy niêm yết.</span></div>
  <div class="verdict no">⛔ <span><b>Không bắt đáy coin giảm riêng lẻ</b> (chỉ ~42% cao hơn sau 72h) và <b>không short tiếp</b> coin vừa giảm sâu (lỗ hoặc hòa ở cả hai giai đoạn, cả hai nhóm).</span></div></div>`:'';
 const oi=Object.entries(O.chi_so||{}).map(([key,v])=>{const g=v.nhom;return `<tr><td>${esc(v.ten)}</td><td>${P(g[0].tat_ca.giam72,0)}</td><td>${P(g[4].tat_ca.giam72,0)}</td><td>${R(g[0].tat_ca.shortR)}</td><td>${R(g[4].tat_ca.shortR)}</td></tr>`;}).join('');
 $('#kc').innerHTML=`<h2>Kiểm chứng</h2>${glossBox()}<p class="lead"><b>Tóm tắt dễ hiểu:</b> chỉ 3 trường hợp từng có lãi sau phí – (1) SHORT sau tin hủy niêm yết spot, (2) SHORT coin tăng nóng khi đà tăng gãy (thử nghiệm, lãi mỏng), (3) LONG hồi khi cả thị trường sập (thử nghiệm). Mọi trường hợp khác: đứng ngoài.<br>Mọi con số trong phần mềm đều đến từ dữ liệu thật của Binance 2024-01 → 2026-11 (gồm cả coin đã hủy niêm yết), tính phí, trượt giá và funding thật.
 “Trong mẫu” = 2024-01 → 2025-06 (dùng để xây quy tắc), “ngoài mẫu” = 2025-07 → nay (dữ liệu mô hình chưa thấy). Một cách chỉ đáng tin khi dương ở CẢ HAI giai đoạn.</p>
 ${bdKC(KC.bat_dau)}${dhKC(KC.dau_hieu)}${thKC(KC.tong_hop)}
 <div class="pc" style="margin-bottom:14px"><h3>🧭 Kết luận Long hay Short với coin nóng?</h3>
  <p class="lead">${(L.so_su_kien||0).toLocaleString('en-US')} lần tăng nóng. Giá thấp hơn sau 72h: <b>${P((cs0.trong_mau||{}).giam72,0)}</b> (trong mẫu) / <b>${P((cs0.ngoai_mau||{}).giam72,0)}</b> (ngoài mẫu) – thị trường NGHIÊNG GIẢM;
  nhưng còn tăng thêm ≥20% trước đó: <b>${P((cs0.trong_mau||{}).squeeze20,0)}</b> / <b>${P((cs0.ngoai_mau||{}).squeeze20,0)}</b> – short bị quét cắt lỗ. Trung bình mỗi lệnh (R, chốt 2R, sau phí + funding, khoảng tin cậy 90%):</p>
  <table class="d"><tr><th>Cách vào lệnh</th><th>trong mẫu</th><th>tin cậy 95%</th><th>ngoài mẫu</th><th>tin cậy 95%</th></tr>${kl}</table>
  <div class="verdict w" style="margin-top:12px">🧪 <span><b>Gộp mọi chỉ số:</b> ${esc(gp.mo_ta||'')} Trong mẫu +${(gp.trong_mau_tbR||[])[0]}…+${(gp.trong_mau_tbR||[])[1]}R/lệnh → ngoài mẫu ${(gp.ngoai_mau_tbR||[])[0]}…+${(gp.ngoai_mau_tbR||[])[1]}R. Máy học (ridge, gradient boosting, walk-forward theo tháng): ${(gp.may_hoc_ngoai_mau_tbR||[])[0]}…+${(gp.may_hoc_ngoai_mau_tbR||[])[1]}R, không ổn định. ${esc(gp.ket_luan||'')}</span></div>
  <div class="verdict no">🧭 <span><b>Kết luận của phần mềm:</b> coin nóng → <b>không bao giờ LONG</b>; mặc định <b>ĐỨNG NGOÀI</b> (nghiêng SHORT nhưng lãi sau phí ≈ 0);
  <b>KHÔNG SHORT</b> khi funding ≥ 0,05% hoặc KL 24h &lt; 20 triệu; <b>SHORT</b> khi có tin hủy niêm yết spot (cửa sổ 30–120 phút) hoặc khi có <b>tín hiệu short gãy cấu trúc</b> (thử nghiệm, bên dưới).</span></div>${thsKC(L.tin_hieu_short)}</div>
 ${gbox}<div class="grid2 kcg">
 <div class="pc"><h3>🔥 Coin tăng nóng</h3><p class="lead">${esc(C.dinh_nghia||'')}</p>
  <div class="stat"><div><span>Số lần tăng nóng</span><b class="big">${(C.so_su_kien||0).toLocaleString('en-US')}</b></div><div><span>Số coin</span><b class="big">${C.so_coin||'–'}</b></div></div>
  <table class="d"><tr><th>Cách vào lệnh (chốt 2R)</th><th>n</th><th>TB</th><th>thắng</th><th>n</th><th>TB</th><th>thắng</th></tr>
  <tr><th></th><th colspan=3 style="text-align:center">trong mẫu</th><th colspan=3 style="text-align:center">ngoài mẫu</th></tr>${strat}</table>
  <div class="verdict no">⛔ <span>Không cách long hay short coin nóng nào có lãi ổn định ở cả hai giai đoạn. Chỉ có 2 luật <b>KHÔNG SHORT</b> đứng vững: funding ≥ 0,05%/kỳ và KL 24h &lt; 20 triệu USDT.</span></div></div>
 <div class="pc"><h3>📰 Short sau tin hủy niêm yết spot</h3><p class="lead">24 tin, 66 coin; giữ ${(T.quy_tac||{}).giu_gio} giờ, cắt lỗ +${(T.quy_tac||{}).sl_pct}%, nến 1 phút thật, đã trừ phí 0,3% + funding.</p>
  <table class="d"><tr><th>Thời điểm vào</th><th>lệnh / tin</th><th>TB</th><th>thắng</th><th>tin cậy 95%</th></tr>${tin}</table>
  <div class="verdict ok">✅ <span>Kịch bản <b>duy nhất</b> dương ở cả hai giai đoạn. Nhưng mẫu nhỏ (24 tin), khoảng 1/10 lệnh chạm cắt lỗ – chỉ dùng rủi ro nhỏ.</span></div></div>
 <div class="pc"><h3>⚡ Sắp nóng (dự báo biến động)</h3><p class="lead">Mô hình học trên 6 triệu thời điểm; bảng là kết quả ngoài mẫu cho coin đi ngang/tăng nhẹ: xác suất trong 24h tới.</p>
  <table class="d"><tr><th>Nhóm điểm</th><th>tăng ≥30%</th><th>giảm ≥20%</th><th>trung vị 24h</th><th>số lần</th></tr>${bins}</table>
  <div class="verdict w">⚠️ <span>Báo trước <b>biến động</b> tốt (AUC ~0,85) nhưng <b>không báo hướng</b>: 28 chỉ báo kể cả OI, long/short, funding đều đoán hướng ~50%. Long theo danh sách lỗ −0,04 đến −0,13R/lệnh.</span></div></div>
 <div class="pc"><h3>📊 OI & lực mua bán</h3><p class="lead">${esc(O.mo_ta||'')}</p>
  <table class="d"><tr><th>Chỉ số</th><th>giảm 72h<br>nhóm thấp</th><th>giảm 72h<br>nhóm cao</th><th>short<br>nhóm thấp</th><th>short<br>nhóm cao</th></tr>${oi}</table>
  <div class="verdict w">⚠️ <span>Liên hệ yếu nhưng cùng chiều (OI tăng mạnh, đám đông nghiêng long → dễ giảm hơn một chút), nhưng short theo các chỉ số này <b>không có lãi ổn định</b>.</span></div></div>
 </div><p class="note" style="margin-top:16px">Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.</p>`;}

// ---------------------------------------------------------------- CÀI ĐẶT
const TBN=[['bat_dau_chay','⏱️ Báo sớm: coin BẮT ĐẦU tăng / giảm mạnh','Coin vừa tăng/giảm ≥10% trong 4 giờ (nến 1h vừa đóng) – gộp 1 thông báo mỗi lượt, chỉ để theo dõi, không phải lệnh'],['dau_hieu_giam','Dấu hiệu SẮP GIẢM (đủ 3/3)','Cảnh báo coin có đủ 3 dấu hiệu giá dễ giảm trong 4h tới – không phải lệnh short'],['tin_hieu_short','Tín hiệu SHORT coin nóng','Coin nóng gãy cấu trúc và đủ điều kiện (thử nghiệm, lợi thế yếu) – kèm điểm vào, cắt lỗ, chốt lời'],['chi_short_manh','⭐ Chỉ báo tín hiệu SHORT MẠNH','Bật: chỉ báo tín hiệu short có tỷ lệ long/short lúc nóng ≥ 3 (thắng ~68%, +0,31R/lệnh, ít lệnh hơn nhiều). Tắt: báo mọi tín hiệu short (thắng ~62%, +0,1R/lệnh)'],['coin_vua_nong','Coin vừa tăng nóng','Coin vừa vào danh sách Đang nóng (tăng ≥30%/24h)'],['tin_huy_niem_yet','Tin hủy niêm yết spot','Báo khi có tin và khi tới cửa sổ vào lệnh short'],['coin_giam_sau','Coin giảm sâu khi thị trường sập','Gộp thành 1 thông báo: các coin có thể long hồi (thử nghiệm) trong 2 giờ đầu'],
 ['windows','Thông báo Windows','Hiện ở góc phải màn hình'],['am_thanh','Âm thanh',''],['telegram','Telegram','Gửi về điện thoại'],['google_calendar','Google Calendar','Tạo sự kiện nhắc trên lịch']];
let CD=null;
async function loadCD(){try{CD=await api('/api/cai_dat');}catch(e){return;}const c=CD.cau_hinh,b=CD.bi_mat;
 $('#von').value=c.von_usdt;$('#rr').value=c.rui_ro_pct;$('#cn').value=c.cap_nhat_phut;
 const dl=c.du_lieu||{};$('#dsk').checked=dl.san_khac!==false;$('#doi').checked=dl.oi_tat_ca!==false;
 const AND=CD.nen_tang==='android';
 $('#tbsw').innerHTML=TBN.map(([k,n,h])=>AND&&k==='windows'?[k,'Thông báo trên điện thoại','Hiện trên thanh thông báo, có rung']:[k,n,h]).map(([k,n,h])=>`<div class="sw"><span>${n}<small>${h}${k==='telegram'?(b.TELEGRAM_BOT_TOKEN&&b.TELEGRAM_CHAT_ID?' · đã điền':' · chưa điền token/chat ID'):k==='google_calendar'?(b.GCAL_URL&&b.GCAL_TOKEN?' · đã điền':' · chưa điền'):''}</small></span><label class="tg"><input type="checkbox" data-k="${k}" ${c.thong_bao[k]?'checked':''}><i></i></label></div>`).join('');
 $('#tgt').placeholder=b.TELEGRAM_BOT_TOKEN?'đã điền – để trống để giữ nguyên':'chưa điền';$('#tgc').placeholder=b.TELEGRAM_CHAT_ID?'đã điền – để trống để giữ nguyên':'chưa điền';
 $('#gu').placeholder=b.GCAL_URL?'đã điền':'chưa điền';$('#gt').placeholder=b.GCAL_TOKEN?'đã điền':'chưa điền';
 if(AND){$('#oscard').textContent='📱 Điện thoại';$('#kdt').innerHTML='Tự chạy khi bật máy<small>Chỉ có tác dụng khi bật "Chạy nền để báo tin"</small>';
  $('#quitt').innerHTML='Thoát hẳn<small>Dừng chạy nền và đóng ứng dụng – sẽ không nhận được thông báo cho tới khi mở lại</small>';$('#pinrow').style.display='';$$('.andr').forEach(x=>x.style.display='');$('#tdc').checked=!!c.tu_dong_cap_nhat;$('#cnen').checked=!!c.chay_nen;}
 $('#kd').checked=CD.khoi_dong;$('#kd').disabled=!(CD.la_windows||AND);$('#info').textContent=`Phiên bản ${CD.phien_ban} · thư mục: ${CD.thu_muc}`;}
$('#save').onclick=async()=>{const tb={};$$('#tbsw input').forEach(i=>tb[i.dataset.k]=i.checked);const bm={};
 [['tgt','TELEGRAM_BOT_TOKEN'],['tgc','TELEGRAM_CHAT_ID'],['gu','GCAL_URL'],['gt','GCAL_TOKEN']].forEach(([id,k])=>{const v=$('#'+id).value.trim();if(v)bm[k]=v;});
 const r=await api('/api/cai_dat',{cau_hinh:{von_usdt:+$('#von').value,rui_ro_pct:+$('#rr').value,cap_nhat_phut:+$('#cn').value,thong_bao:tb,du_lieu:{san_khac:$('#dsk').checked,oi_tat_ca:$('#doi').checked},...(CD&&CD.nen_tang==='android'?{tu_dong_cap_nhat:$('#tdc').checked,chay_nen:$('#cnen').checked}:{})},bi_mat:bm});
 if(r.ok===false){$('#cmsg').innerHTML=`<span class="dn">✖ ${esc(r.thong_bao)}</span>`;return;}
 ['tgt','tgc','gu','gt'].forEach(id=>$('#'+id).value='');$('#cmsg').innerHTML=`<span class="up">✔ ${esc(r.thong_bao||'Đã lưu')}</span>`;loadCD();};
$('#test').onclick=async()=>{$('#cmsg').textContent='Đang gửi…';const r=await api('/api/thu_thong_bao',{});
 $('#cmsg').innerHTML=(r.ket_qua||[]).map(x=>`<div class="${x.ok?'up':'dn'}">${x.ok?'✔':'✖'} ${esc(x.kenh)} ${esc(x.ghi_chu||'')}</div>`).join('')||'<span class="mu">Chưa bật kênh thông báo nào.</span>';};
$('#kd').onchange=async e=>{const r=await api('/api/khoi_dong',{bat:e.target.checked});$('#cmsg').innerHTML=`<span class="${r.ok?'up':'dn'}">${esc(r.thong_bao)}</span>`;e.target.checked=r.khoi_dong;};
$('#pin').onclick=async()=>{const r=await api('/api/pin',{});$('#cmsg').innerHTML=`<span class="up">${esc(r.thong_bao||'')}</span>`;};
$('#quit').onclick=async()=>{if(!confirm('Thoát hẳn Coin Nóng? Bạn sẽ không nhận được thông báo cho tới khi mở lại.'))return;await api('/api/thoat',{});document.body.innerHTML='<div class="empty" style="padding-top:30vh">Đã thoát Coin Nóng. Bạn có thể đóng cửa sổ này.</div>';};

// Thủ công (mặc định trên điện thoại): không tự gọi Binance – biểu đồ, chi tiết, OI chỉ tải lại khi bấm 🔄 hoặc chọn coin
const AUTO=()=>!(D&&D.thu_cong);let REF=false;
$('#ref').onclick=async()=>{if(REF)return;REF=true;$('#ref').classList.add('spin');$('#st').textContent='Đang cập nhật…';$('#dot').className='dot busy';
 try{await api('/api/lam_moi',{});}catch(e){}
 const t0=Date.now();let seen=false;
 const tick=async()=>{await loadData();if(D&&D.busy)seen=true;
  if((seen&&!(D&&D.busy))||(!seen&&Date.now()-t0>8000)||Date.now()-t0>240000){REF=false;$('#ref').classList.remove('spin');if(VIEW==='trade'&&SYM){loadChart(true);loadSide();loadOI();}return;}
  setTimeout(tick,1500);};
 setTimeout(tick,800);};
// ---------------------------------------------------------------- SCALPING
let SCS=ls.get('sc_sym')||'EVAAUSDT',SCD=null,SCK=null,SCC=null,SCBUSY=false,scS={},scPL=[],SCFIT=true,CCD='LONG',CCE=false;
const SCQ=['EVAA','BTC','ETH','SOL','XRP','DOGE'];
const nf=(v,d=0)=>v==null||isNaN(v)?'–':(+v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const ku=v=>v==null||isNaN(v)?'–':Math.abs(v)>=1e6?(v/1e6).toFixed(2)+'M':Math.abs(v)>=1e3?(v/1e3).toFixed(1)+'k':(+v).toFixed(0);
function scNum(id,k,mac){const el=$(id);const v=ls.get(k);el.value=v!=null&&v!==''?v:mac;el.oninput=()=>{ls.set(k,el.value);calc();if(id==='#nk_max'||id==='#nk_thua')nkRender();};}
function scChips(){$('#sc_chips').innerHTML=SCQ.map(x=>`<button class="chip ${SCS===x+'USDT'?'on':''}" data-c="${x}">${x}</button>`).join(' ');}
function scSet(sym){sym=String(sym||'').toUpperCase().replace(/[^A-Z0-9]/g,'');if(!sym)return;if(!sym.endsWith('USDT'))sym+='USDT';
 if(sym===SCS&&SCD)return;SCS=sym;ls.set('sc_sym',sym);SCD=null;SCFIT=true;CCE=false;$('#cc_e').value='';$('#sc_in').value='';scChips();$('#sc_sym').textContent=sym;
 $('#sc_top').innerHTML='<span class="mu">Đang tải '+esc(sym)+'…</span>';loadScalp();}
async function loadScalp(){if(SCBUSY||VIEW!=='sc'||document.hidden)return;SCBUSY=true;
 const ft=+$('#cc_ft').value||0.05,fm=$('#cc_fm').value===''?0.02:+$('#cc_fm').value;
 try{const d=await api(`/api/scalp?s=${encodeURIComponent(SCS)}&ft=${ft}&fm=${fm}&kc=${SCK?0:1}`);if(d.kiem_chung)SCK=d.kiem_chung;
  if(d.sym!==SCS)return;SCD=d;scRender();}catch(e){$('#sc_top').innerHTML='<span class="dn">Mất kết nối – đang thử lại…</span>';}finally{SCBUSY=false;}}
function scMk(){const el=$('#schart');SCC=LightweightCharts.createChart(el,{autoSize:true,layout:{background:{color:css('--p1')},textColor:css('--mu'),fontSize:11},
 grid:{vertLines:{color:css('--ln')},horzLines:{color:css('--ln')}},rightPriceScale:{borderColor:css('--ln')},timeScale:{borderColor:css('--ln'),timeVisible:true,secondsVisible:false},crosshair:{mode:0},localization:{locale:'vi-VN'}});
 scS.c=SCC.addCandlestickSeries({upColor:css('--up'),downColor:css('--dn'),borderUpColor:css('--up'),borderDownColor:css('--dn'),wickUpColor:css('--up'),wickDownColor:css('--dn')});
 scS.v=SCC.addHistogramSeries({priceScaleId:'vol',priceFormat:{type:'volume'}});SCC.priceScale('vol').applyOptions({scaleMargins:{top:0.82,bottom:0}});
 const ln=(c,w)=>SCC.addLineSeries({color:c,lineWidth:w,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
 scS.w=ln(css('--y'),2);scS.e9=ln('#00b4d8',1);scS.e21=ln('#7b61ff',1);}
function scChart(d){if(!SCC)scMk();const T=x=>x[0]/1000+TZ,N=d.nen,pf=prec(d.gia);
 scS.c.applyOptions({priceFormat:pf});scS.c.setData(N.map(x=>({time:T(x),open:x[1],high:x[2],low:x[3],close:x[4]})));
 scS.v.setData(N.map(x=>({time:T(x),value:x[5],color:x[4]>=x[1]?'rgba(14,203,129,.35)':'rgba(246,70,93,.35)'})));
 for(const k of ['w','e9','e21']){const v=d.duong[k==='w'?'vwap':k==='e9'?'ema9':'ema21'];scS[k].setData(N.map((x,i)=>({time:T(x),value:v[i]})).slice(20));}
 scPL.forEach(l=>scS.c.removePriceLine(l));scPL=(d.muc_gia||[]).map(m=>scS.c.createPriceLine({price:m.gia,color:/Tường mua|Đáy/.test(m.ten)?css('--up'):/Tường bán|Đỉnh/.test(m.ten)?css('--dn'):css('--mu'),lineWidth:1,lineStyle:2,axisLabelVisible:false,title:m.ten}));
 if(SCFIT){SCC.timeScale().fitContent();SCFIT=false;}}
function scRender(){const d=SCD;if(!d)return;
 if(d.loi){$('#sc_top').innerHTML=`<span class="dn">${esc(d.loi)}</span>`;return;}
 const F=d.funding||{},B=d.bien_dong,ph=d.phi;
 $('#sc_top').outerHTML=`<div id="sc_top" style="display:contents"><div><div class="bp num">${fx(d.gia)}</div><div class="mu" style="font-size:11.5px">mua ${fx(d.bid)} · bán ${fx(d.ask)}</div></div>
  <div class="kv">Spread<b class="${d.spread_pct>0.05?'dn':''}">${d.spread_pct.toFixed(3)}%</b></div><div class="kv">Biến động 1 phút<b>${B.atr1m_pct.toFixed(2)}%</b></div>
  <div class="kv">Phí khứ hồi (thị trường)<b>${ph.taker_khu_hoi_pct.toFixed(3)}%</b></div><div class="kv">Funding<b>${F.rate_pct==null?'–':(F.rate_pct>=0?'+':'')+F.rate_pct.toFixed(4)+'%'} · ${F.phut_con==null?'–':Math.max(0,Math.round(F.phut_con))+' phút'}</b></div>
  <span class="vd ${d.muc}">${esc(d.nhan)}</span></div>`;
 $('#sc_sym').textContent=d.sym;scChart(d);
 $('#sc_kt').innerHTML=`<div class="kt">${d.kiem_tra.map(k=>`<span class="i">${k.ok?'✅':k.nang?'⛔':'⚠️'}</span><b>${esc(k.ten)}</b><small>${esc(k.chi_tiet)}</small>`).join('')}</div>
  <div class="note" style="margin-top:6px">Đạt hết các điều kiện chỉ có nghĩa là <b>chi phí và rủi ro hợp lý</b> để scalp – không có nghĩa lệnh sẽ thắng.</div>`;
 const bc=d.boi_canh,C=d.chi_bao;
 $('#sc_bc').innerHTML=`<div class="big ${bc.nghieng==='LONG'?'up':bc.nghieng==='SHORT'?'dn':''}">${bc.nghieng==='LONG'?'▲ Nghiêng LONG':bc.nghieng==='SHORT'?'▼ Nghiêng SHORT':'↔ Lưỡng lự'} <span class="mu" style="font-size:12px">(${bc.diem>0?'+':''}${bc.diem}/4)</span></div>
  <ul style="margin:6px 0;padding-left:18px">${bc.yeu_to.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>
  <table class="t num"><tr><td class="mu">Giá so với VWAP 1h</td><td>${bc.z_vwap>=0?'+':''}${bc.z_vwap.toFixed(2)}σ</td></tr><tr><td class="mu">RSI 7</td><td>${bc.rsi.toFixed(0)}</td></tr>
  <tr><td class="mu">Biến động 5 phút · biên độ 15 phút</td><td>${B.atr5m_pct.toFixed(2)}% · ${B.bien_do15_pct.toFixed(2)}%</td></tr><tr><td class="mu">Volume 5 phút / TB 1h</td><td>${C.tb5>0?(C.vol5/C.tb5*100).toFixed(0):'–'}%</td></tr></table>
  ${bc.keo_cang?`<div class="dn" style="margin-top:4px">⚠ ${esc(bc.keo_cang)}</div>`:''}
  <div style="margin-top:6px">Chỉ mô tả thị trường lúc này. <b>Đã kiểm chứng: vào lệnh theo các chỉ báo này KHÔNG có lãi sau phí</b> – dùng để tránh đi ngược dòng, không phải tín hiệu.</div>`;
 const L=d.dong_lenh,row=(n,m,b)=>{const t=m+b;return `<span class="mu">${n}</span><span class="u">${ku(m)} <small>(${t>0?(m/t*100).toFixed(0):0}%)</small></span><span class="d">${ku(b)}</span>`;};
 $('#sc_fl').innerHTML=`<div class="fl"><span></span><span class="u mu">MUA chủ động</span><span class="d mu">BÁN chủ động</span>${row('60 giây',L.mua60,L.ban60)}${row('5 phút',L.mua5p,L.ban5p)}${row('15 phút',L.mua15p,L.ban15p)}${row('60 phút',L.mua60p,L.ban60p)}</div>
  <div class="note" style="margin-top:4px">~${nf(L.gd_moi_phut)} giao dịch/phút · CVD 60 phút ${C.delta60>=0?'+':''}${ku(C.delta60)} USDT</div>
  <div class="tape"><b style="font-size:12px">Lệnh lớn nhất (${L.so_gd} giao dịch gần nhất)</b>${L.lenh_lon.map(x=>`<div><span class="mu">${new Date(x.t).toLocaleTimeString('vi-VN',{...VN,hour12:false})}</span><span class="${x.ben==='mua'?'up':'dn'}">${x.ben==='mua'?'MUA':'BÁN'} ${fx(x.gia)}</span><b>${ku(x.usdt)}</b></div>`).join('')}</div>`;
 const O=d.so_lenh;if(O){const mx=Math.max(...O.asks.concat(O.bids).map(x=>x[1]),1),r=(x,c)=>`<tr><td class="${c}">${fx(x[0])}</td><td>${ku(x[1])}<span class="bar" style="width:${x[1]/mx*100}%;background:var(--${c})"></span></td><td class="mu">${ku(x[2])}</td></tr>`;
  const m5=O.sau05,m1=O.sau1,pm=m5.mua+m5.ban>0?m5.mua/(m5.mua+m5.ban)*100:50;
  $('#sc_ob').innerHTML=`<table class="ob"><tr class="mu"><td>Giá</td><td>USDT</td><td>Cộng dồn</td></tr>${O.asks.slice(0,10).reverse().map(x=>r(x,'dn')).join('')}
   <tr class="mid"><td colspan="3">${fx(d.mid)} <span class="mu">· spread ${d.spread_pct.toFixed(3)}%</span></td></tr>${O.bids.slice(0,10).map(x=>r(x,'up')).join('')}</table>
   <div class="note" style="margin-top:8px">Trong ±0,5%: mua <b class="up">${ku(m5.mua)}</b> · bán <b class="dn">${ku(m5.ban)}</b> USDT · ±1%: ${ku(m1.mua)} / ${ku(m1.ban)}</div><div class="meter"><i style="width:${pm}%"></i></div>
   ${O.tuong.length?`<div class="note">Tường lệnh gần (≥3× mức thường): ${O.tuong.map(w=>`<b class="${w.ben==='mua'?'up':'dn'}">${fx(w.gia)}</b> ${ku(w.usdt)} (${w.cach_pct>=0?'+':''}${w.cach_pct.toFixed(2)}%)`).join(' · ')}. Tường có thể bị rút bất cứ lúc nào (spoofing).</div>`:''}`;}
 const H=d.lich_su;$('#sc_ls').innerHTML=H?`<table class="t num"><tr><td class="mu">Đỉnh / đáy ${H.so_ngay} ngày</td><td>${fx(H.dinh)} / ${fx(H.day)}</td></tr><tr><td class="mu">Giá so với đỉnh</td><td class="${H.tu_dinh_pct<-50?'dn':''}">${H.tu_dinh_pct.toFixed(1)}%</td></tr>
  <tr><td class="mu">Thay đổi 7 ngày</td><td class="${H.doi7_pct>=0?'up':'dn'}">${H.doi7_pct>=0?'+':''}${H.doi7_pct.toFixed(1)}%</td></tr><tr><td class="mu">Biên độ ngày TB (7 ngày)</td><td>${H.bien_do_ngay_tb==null?'–':H.bien_do_ngay_tb.toFixed(1)+'%'}</td></tr>
  <tr><td class="mu">Volume hôm qua</td><td>${ku(H.kl_hom_qua)} USDT</td></tr></table>${Math.abs(H.doi7_pct)>=50||H.tu_dinh_pct<=-70?`<div class="stop" style="font-size:12.5px">Coin đang trong đợt ${H.doi7_pct<0?'SẬP':'BƠM'} mạnh. Kiểu giá này hay bị thao túng: nến rút sâu, sổ lệnh biến mất, thanh lý dây chuyền – scalp rất dễ cháy.</div>`:''}`:'–';
 if(SCK&&!$('#sc_kc').dataset.ok)scKC();
 if(!CCE)$('#cc_e').value='';calc();}
function scKC(){const K=SCK;if(!K)return;$('#sc_kc').dataset.ok=1;const g=x=>x&&x.n>=20?`<td class="${x.rong_taker>0?'up':'dn'}">${x.rong_taker>0?'+':''}${x.rong_taker.toFixed(2)}%</td><td class="${x.rong_limit>0?'up':'dn'}">${x.rong_limit>0?'+':''}${x.rong_limit.toFixed(2)}%</td><td class="mu">${x.thang_taker}%</td>`:'<td colspan="3" class="mu">ít lệnh</td>';
 const mxh=Math.max(...K.bien_do_theo_gio),hb=K.bien_do_theo_gio.map((v,i)=>`<i title="${i}h: ${v.toFixed(2)}%" style="height:${v/mxh*100}%"></i>`).join('');
 $('#sc_kc').innerHTML=`<p style="margin:0 0 6px">${esc(K.sym)}: ${nf(K.so_nen_1m)} nến 1 phút (${new Date(K.tu).toLocaleDateString('vi-VN')} → ${new Date(K.den).toLocaleDateString('vi-VN')}). 4 kiểu scalping kinh điển × khung 1m/5m/15m, vào ở giá mở nến kế tiếp, đã trừ phí + trượt giá (lệnh thị trường ${K.chi_phi.taker_khu_hoi_pct.toFixed(2)}% · vào limit ${K.chi_phi.limit_khu_hoi_pct.toFixed(2)}% khứ hồi).</p>
  <div style="overflow-x:auto"><table class="d" style="font-size:11.5px"><tr><th>Kiểu (khung)</th><th colspan="3">${esc(K.giai_doan.trong_mau)}<br>ròng TT · ròng limit · thắng</th><th colspan="3">${esc(K.giai_doan.ngoai_mau)}</th></tr>
  ${K.ket_qua.map(r=>`<tr><td>${esc(r.kieu)} (${r.khung})</td>${g(r.trong_mau)}${g(r.ngoai_mau)}</tr>`).join('')}</table></div>
  <div class="verdict no" style="margin-top:8px">⛔ <span><b>${esc(K.ket_luan)}</b> Muốn scalp có lãi phải có lợi thế riêng (đọc sổ lệnh nhanh, phí rất thấp…) – hãy tự chứng minh bằng nhật ký ít nhất 50 lệnh với khối lượng nhỏ.</span></div>
  ${SCS!==K.sym?`<div class="note" style="margin-top:6px">Kết quả trên là của ${esc(K.sym)}; ${esc(SCS)} chưa được kiểm chứng riêng.</div>`:''}
  <div style="margin-top:10px"><b style="font-size:12px">Biên độ nến 1 phút theo giờ Việt Nam (${esc(K.sym)})</b><div class="hb">${hb}</div><div class="hbl"><span>0h</span><span>6h</span><span>12h</span><span>18h</span><span>23h</span></div>
  <div class="note">Giờ biến động mạnh nhất: ${K.bien_do_theo_gio.map((v,i)=>[v,i]).sort((a,b)=>b[0]-a[0]).slice(0,3).map(x=>x[1]+'h').join(', ')} – biến động lớn thì phí chiếm tỷ lệ nhỏ hơn, nhưng giật cũng mạnh hơn.</div></div>`;}
// ---- máy tính lệnh
function dec(st){if(!st)return 8;let d=0;while(d<10&&Math.abs(Math.round(st*Math.pow(10,d))-st*Math.pow(10,d))>1e-9)d++;return d;}
function calc(){const d=SCD,o=$('#cc_out');if(!d||d.loi||!d.loc){o.innerHTML='–';return;}
 const L=d.loc,s=CCD==='LONG'?1:-1,lim=$('#cc_type').value==='limit',ft=(+$('#cc_ft').value||0)/100,fm=(+$('#cc_fm').value||0)/100,slip=d.spread_pct/200;
 const e0=CCD==='LONG'?(lim?d.bid:d.ask):(lim?d.ask:d.bid);if(!CCE)$('#cc_e').placeholder=fx(e0);
 const e=CCE&&+$('#cc_e').value>0?+$('#cc_e').value:e0,slp=(+$('#cc_sl').value||0)/100,R=+$('#cc_r').value||1,von=+$('#cc_von').value||0,rr=+$('#cc_rr').value||0;
 if(!(slp>0)||!(von>0)||!(rr>0)){o.innerHTML='<span class="mu">Nhập cắt lỗ, vốn và rủi ro.</span>';return;}
 const tk=L.tick||0,pd=dec(tk),rt=(x,up)=>tk?(up?Math.ceil(x/tk-1e-9):Math.floor(x/tk+1e-9))*tk:x;
 const sl=rt(e*(1-s*slp),s<0),dist=Math.abs(e-sl),tp=rt(e+s*R*dist,s<0?false:true),fin=lim?fm:ft+slip;
 const perU=dist+e*fin+sl*(ft+slip),risk=von*rr/100,st=L.step||0;let q=risk/perU;q=st?Math.floor(q/st+1e-9)*st:q;
 const nt=q*e,loss=q*perU,win=q*(Math.abs(tp-e)-e*fin-tp*fm),pbe=win>0?loss/(loss+win)*100:null,lev=Math.max(1,Math.min(10,Math.floor(1/(2*(slp+0.003)+0.025))));
 const be=e*(1+s*(fin+ft+slip)),fee=q*(e*fin+tp*fm),atr=d.bien_dong.atr1m_pct;
 const w=[];if(nt<L.min_notional)w.push(`Giá trị lệnh ${nf(nt,2)} USDT dưới mức tối thiểu ${L.min_notional} USDT của Binance – tăng rủi ro hoặc nới cắt lỗ.`);
 if(q<L.min_qty)w.push(`Khối lượng dưới mức tối thiểu ${L.min_qty}.`);if(slp*100<atr)w.push(`Cắt lỗ ${(slp*100).toFixed(2)}% nhỏ hơn biến động 1 phút (${atr.toFixed(2)}%) – rất dễ bị quét do nhiễu.`);
 if(win<=0)w.push('Chốt lời quá gần: sau phí lệnh thắng cũng lỗ.');if(!lim)w.push('Vào bằng lệnh thị trường: phí cao hơn ~2,5 lần lệnh limit.');
 const pq=dec(st);
 o.innerHTML=`<table><tr><td>Khối lượng</td><td class="big">${q.toFixed(pq)} ${esc(d.sym.replace(/USDT$/,''))}</td></tr><tr><td>Giá trị lệnh · ký quỹ (x${lev})</td><td>${nf(nt,2)} USDT · ${nf(nt/lev,2)} USDT</td></tr>
  <tr><td>Giá vào</td><td>${e.toFixed(pd)} <span class="mu">(${lim?'limit':'thị trường'})</span></td></tr><tr><td>Cắt lỗ (stop market)</td><td class="dn">${sl.toFixed(pd)} (${s>0?'−':'+'}${(dist/e*100).toFixed(2)}%)</td></tr>
  <tr><td>Chốt lời (limit)</td><td class="up">${tp.toFixed(pd)} (${s>0?'+':'−'}${(Math.abs(tp-e)/e*100).toFixed(2)}%)</td></tr><tr><td>Giá hòa vốn (đã tính phí)</td><td>${be.toFixed(pd)}</td></tr>
  <tr><td>Chạm cắt lỗ: mất</td><td class="dn">−${nf(loss,2)} USDT</td></tr><tr><td>Chạm chốt lời: lãi</td><td class="${win>0?'up':'dn'}">${win>0?'+':''}${nf(win,2)} USDT</td></tr>
  <tr><td>Phí cả lượt (thắng)</td><td>${nf(fee,3)} USDT = ${loss>0?(fee/loss*100).toFixed(0):'–'}% số tiền rủi ro</td></tr>
  <tr><td><b>Cần thắng tối thiểu để hòa vốn</b></td><td class="big ${pbe!=null&&pbe>60?'dn':''}">${pbe==null?'không thể':pbe.toFixed(1)+'% số lệnh'}</td></tr></table>
  ${w.map(x=>`<div class="dn" style="font-size:12px;margin-top:4px">⚠ ${esc(x)}</div>`).join('')}
  <div class="note" style="margin-top:6px">Đặt trên Binance: Futures USDⓈ-M → ${esc(d.sym)} → Isolated, đòn bẩy ≤ x${lev} → ${lim?'Limit':'Market'} ${CCD==='LONG'?'Mua/Long':'Bán/Short'} ${q.toFixed(pq)} → bật TP/SL: SL ${sl.toFixed(pd)}, TP ${tp.toFixed(pd)}.</div>`;}
// ---- nhật ký
const NK={get(){try{return JSON.parse(ls.get('sc_nk')||'[]')}catch(e){return[]}},set(a){ls.set('sc_nk',JSON.stringify(a.slice(-1000)))}};
const ngayVN=ms=>new Date(ms+7*3600000).toISOString().slice(0,10);
function nkRender(){const a=NK.get(),hn=ngayVN(Date.now()),td=a.filter(x=>ngayVN(x.t)===hn),von=+$('#cc_von').value||0;
 const sum=v=>v.reduce((s,x)=>s+x.pnl,0),wr=v=>v.length?v.filter(x=>x.pnl>0).length/v.length*100:0;
 let lt=0;for(let i=td.length-1;i>=0&&td[i].pnl<0;i--)lt++;
 const lo=sum(td),mx=+$('#nk_max').value||2,mt=+$('#nk_thua').value||3,stop=(von>0&&lo<=-von*mx/100)||lt>=mt;
 const W=a.filter(x=>x.pnl>0),Lo=a.filter(x=>x.pnl<0),aw=W.length?sum(W)/W.length:0,al=Lo.length?sum(Lo)/Lo.length:0;
 $('#nk_out').innerHTML=`${stop?`<div class="stop">⛔ ĐÃ CHẠM GIỚI HẠN HÔM NAY (${lt>=mt?lt+' lệnh thua liên tiếp':'lỗ '+nf(-lo,2)+' USDT'}) – NGỪNG SCALP, quay lại ngày mai.</div>`:''}
  <table class="t num" style="font-size:12.5px"><tr><td class="mu">Hôm nay</td><td>${td.length} lệnh · thắng ${wr(td).toFixed(0)}% · <b class="${lo>=0?'up':'dn'}">${lo>=0?'+':''}${nf(lo,2)} USDT</b>${von>0?` (${(lo/von*100).toFixed(2)}% vốn)`:''}</td></tr>
  <tr><td class="mu">Tất cả (${a.length} lệnh)</td><td>thắng ${wr(a).toFixed(0)}% · tổng <b class="${sum(a)>=0?'up':'dn'}">${sum(a)>=0?'+':''}${nf(sum(a),2)}</b> USDT</td></tr>
  <tr><td class="mu">TB lệnh thắng / thua</td><td>+${nf(aw,2)} / ${nf(al,2)} · kỳ vọng ${a.length?(sum(a)/a.length>=0?'+':'')+nf(sum(a)/a.length,3):'–'} USDT/lệnh</td></tr></table>
  ${a.length&&a.length<50?`<div class="note">Mới ${a.length} lệnh – cần ít nhất 50 lệnh mới đánh giá được bạn có lợi thế hay không.</div>`:''}
  <div class="nkl">${a.slice(-40).reverse().map((x,i)=>`<div><span class="mu">${new Date(x.t).toLocaleString('vi-VN',{...VN,hour12:false,day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})}</span><span>${esc(x.sym.replace(/USDT$/,''))} ${x.dir}</span><b class="${x.pnl>=0?'up':'dn'}">${x.pnl>=0?'+':''}${nf(x.pnl,2)}</b><span class="mu" style="flex:1;text-align:right">${esc(x.note||'')}</span></div>`).join('')}</div>
  ${a.length?'<div style="margin-top:6px;display:flex;gap:6px"><button class="btn" id="nk_csv">Tải CSV</button><button class="btn" id="nk_undo">Xoá lệnh cuối</button></div>':''}`;
 const c=$('#nk_csv');if(c)c.onclick=()=>{const t='thoi_gian,coin,huong,lai_lo_usdt,ghi_chu\n'+a.map(x=>[new Date(x.t).toISOString(),x.sym,x.dir,x.pnl,'"'+String(x.note||'').replace(/"/g,'""')+'"'].join(',')).join('\n');
  const u=URL.createObjectURL(new Blob(['﻿'+t],{type:'text/csv'})),l=document.createElement('a');l.href=u;l.download='nhat_ky_scalp.csv';l.click();setTimeout(()=>URL.revokeObjectURL(u),2000);};
 const u=$('#nk_undo');if(u)u.onclick=()=>{if(confirm('Xoá lệnh ghi gần nhất?')){const b=NK.get();b.pop();NK.set(b);nkRender();}};}
function scInit(){if(scInit.ok)return;scInit.ok=1;scChips();$('#sc_sym').textContent=SCS;
 $('#sc_chips').onclick=e=>{const b=e.target.closest('[data-c]');if(b)scSet(b.dataset.c);};
 $('#sc_in').onkeydown=e=>{if(e.key==='Enter')scSet(e.target.value);};$('#sc_in').onchange=e=>scSet(e.target.value);
 scNum('#cc_sl','cc_sl','0.6');scNum('#cc_r','cc_r','1');scNum('#cc_von','cc_von',String((D&&D.von)||1000));scNum('#cc_rr','cc_rr','0.5');scNum('#cc_ft','sc_ft','0.05');scNum('#cc_fm','sc_fm','0.02');
 scNum('#nk_max','nk_max','2');scNum('#nk_thua','nk_thua','3');
 $('#cc_type').value=ls.get('cc_type')||'limit';$('#cc_type').onchange=e=>{ls.set('cc_type',e.target.value);CCE=false;$('#cc_e').value='';calc();};
 $('#cc_dir').onclick=e=>{const b=e.target.closest('button');if(!b)return;CCD=b.dataset.d;$$('#cc_dir button').forEach(x=>x.classList.toggle('on',x===b));$('#nk_dir').value=CCD;CCE=false;$('#cc_e').value='';calc();};
 $('#cc_e').oninput=()=>{CCE=$('#cc_e').value!=='';calc();};$('#cc_now').onclick=()=>{CCE=false;$('#cc_e').value='';calc();};
 $('#cc_atr').onclick=()=>{if(SCD&&SCD.bien_dong){$('#cc_sl').value=(1.5*SCD.bien_dong.atr1m_pct).toFixed(2);ls.set('cc_sl',$('#cc_sl').value);calc();}};
 $('#nk_add').onclick=()=>{const v=parseFloat($('#nk_pnl').value);if(isNaN(v)){$('#nk_pnl').focus();return;}const a=NK.get();a.push({t:Date.now(),sym:SCS,dir:$('#nk_dir').value,pnl:v,note:$('#nk_note').value.slice(0,120)});NK.set(a);$('#nk_pnl').value='';$('#nk_note').value='';nkRender();};
 nkRender();}
setInterval(loadScalp,3000);document.addEventListener('visibilitychange',()=>{if(!document.hidden&&VIEW==='sc')loadScalp();});

loadData();setInterval(loadData,20000);setInterval(()=>{if(VIEW==='trade'&&AUTO())loadChart(false)},5000);setInterval(()=>{if(VIEW==='trade'&&AUTO())loadSide()},60000);setInterval(()=>{if(VIEW==='trade'&&AUTO())loadOI()},60000);
if(SYM)setTimeout(()=>{if(!CT)pick(SYM)},300);
</script></body></html>"""
