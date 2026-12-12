"""The web page the phone loads when it scans the QR code (one self-contained HTML file).

It is drawn to look like the desktop app: the same mono type, glass panels with a glowing rim, the
segmented seek / volume bars, icon buttons and pop-up lists. Placeholders filled in by the server:
__TOKEN__ (secret) and __ICONS__ (the app's own glyph paths as JSON).
"""

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no">
<meta name="theme-color" content="#07060b">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>Flow~ remote</title>
<link rel="icon" href="/logo.png?t=__TOKEN__">
<link rel="apple-touch-icon" href="/logo.png?t=__TOKEN__">
<style>
@font-face{font-family:JB;font-weight:500;src:url("/font.ttf?w=500&t=__TOKEN__")}
@font-face{font-family:JB;font-weight:600;src:url("/font.ttf?w=600&t=__TOKEN__")}
@property --a{syntax:"<angle>";inherits:false;initial-value:0deg}
:root{--bg:#07060b;--ink:#f4f1f6;--dim:#a0a0a0;--faint:#6e6e6e;--line:rgba(255,255,255,.12);--panel:rgba(14,13,19,.9);
--c0:#ff2fa3;--c1:#ff8a1f;--c2:#2f6bff;--c3:#8a2cff;--c4:#ff4d2e;--rgb:255,47,163;
--mono:JB,ui-monospace,"SF Mono",Menlo,Consolas,monospace}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent;user-select:none;-webkit-user-select:none}
html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);font:500 13px/1.35 var(--mono);overflow:hidden}
body{display:flex;justify-content:center}
.app{width:100%;max-width:560px;height:100%;display:flex;flex-direction:column;padding:max(14px,env(safe-area-inset-top)) 14px max(16px,env(safe-area-inset-bottom));gap:12px;position:relative}

/* ---- backdrop: soft diffuse colour + grain, kept dark so text stays readable ---- */
.bg{position:fixed;inset:0;z-index:-1;overflow:hidden;background:var(--bg)}
.bg i{position:absolute;width:80vmax;height:80vmax;border-radius:50%;filter:blur(110px);opacity:.34;animation:drift 42s ease-in-out infinite alternate;will-change:transform}
.bg i:nth-child(1){background:var(--c0);left:-38vmax;top:-34vmax}
.bg i:nth-child(2){background:var(--c2);right:-46vmax;top:14vh;animation-duration:54s;animation-delay:-11s}
.bg i:nth-child(3){background:var(--c1);left:-16vmax;bottom:-52vmax;animation-duration:61s;animation-delay:-23s}
.bg i:nth-child(4){background:var(--c3);right:-30vmax;bottom:-30vmax;opacity:.2;animation-duration:70s;animation-delay:-5s}
.bg b{position:absolute;inset:0;background:radial-gradient(120% 90% at 50% 45%,rgba(7,6,11,.55),rgba(7,6,11,.8));}
.bg u{position:absolute;inset:0;opacity:.2;mix-blend-mode:overlay;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .9 0'/></filter><rect width='160' height='160' filter='url(%23n)'/></svg>")}
@keyframes drift{to{transform:translate3d(16vmax,11vmax,0) scale(1.14)}}
@media (prefers-reduced-motion:reduce){.bg i,.panel::before,.panel::after,.ib::after{animation:none!important}}

/* ---- glass panels with a glowing rim; they come alive on hover / touch ---- */
.panel{position:relative;background:var(--panel);border-radius:14px;isolation:isolate;transition:transform .35s cubic-bezier(.2,.8,.2,1)}
.panel::before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;z-index:-1;pointer-events:none;
  background:conic-gradient(from var(--a),var(--c0),var(--c1),var(--c2),var(--c3),var(--c0));
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0);
  opacity:.42;animation:spin 14s linear infinite;transition:opacity .35s}
.panel::after{content:"";position:absolute;inset:-1px;border-radius:inherit;z-index:-2;pointer-events:none;
  background:conic-gradient(from var(--a),var(--c0),var(--c1),var(--c2),var(--c3),var(--c0));filter:blur(14px);opacity:.14;animation:spin 14s linear infinite;transition:opacity .35s}
@keyframes spin{to{--a:360deg}}
@keyframes breathe{0%,100%{opacity:.18}50%{opacity:.34}}
@media (hover:hover){.panel:hover{transform:translateY(-1px)}.panel:hover::before{opacity:.9}.panel:hover::after{animation:spin 14s linear infinite,breathe 1.9s ease-in-out infinite}}
.panel.live{transform:translateY(-1px)}.panel.live::before{opacity:.9}.panel.live::after{animation:spin 14s linear infinite,breathe 1.9s ease-in-out infinite}

/* ---- top row ---- */
.top{display:flex;align-items:center;justify-content:space-between;gap:10px}
.brand{white-space:nowrap;display:flex;align-items:center;gap:8px;height:36px;padding:0 12px 0 8px;font-weight:600;font-size:13px}
.brand img{width:22px;height:22px;border-radius:6px}
.dot{width:7px;height:7px;border-radius:50%;background:#4ade80;margin-left:4px;transition:.3s;box-shadow:0 0 0 3px rgba(74,222,128,.15)}
.dot.off{background:#f87171;box-shadow:0 0 0 3px rgba(248,113,113,.18)}
.acts{display:flex;gap:2px;padding:3px}

/* ---- icon buttons: always visible, quiet; hover = a little living glow ---- */
.ib{position:relative;width:38px;height:38px;border-radius:8px;display:inline-flex;align-items:center;justify-content:center;border:1px solid rgba(var(--rgb),.22);background:rgba(var(--rgb),.07);color:var(--ink);
  padding:0;font:inherit;transition:background .18s,border-color .18s,transform .25s cubic-bezier(.3,1.6,.5,1);touch-action:manipulation}
.ib svg{width:18px;height:18px;display:block}
.ib::after{content:"";position:absolute;inset:-4px;border-radius:12px;z-index:-1;background:rgba(var(--rgb),.12);opacity:0;transition:opacity .25s;pointer-events:none}
@media (hover:hover){.ib:hover{background:rgba(var(--rgb),.18);border-color:rgba(var(--rgb),.65);transform:translateY(-1.5px) scale(1.06)}.ib:hover::after{opacity:1;animation:halo 1.7s ease-in-out infinite}}
.ib:active,.ib.live{background:rgba(var(--rgb),.22);border-color:rgba(var(--rgb),.7);transform:translateY(-1.5px) scale(1.06)}
.ib:active::after,.ib.live::after{opacity:1;animation:halo 1.7s ease-in-out infinite}
.ib.on{background:rgba(var(--rgb),.22);border-color:rgba(var(--rgb),.7)}.ib.on svg{color:var(--acc,#ffd2a8)}
.ib.txt{width:auto;padding:0 11px;font-weight:600;font-size:12px;height:34px}
.ib.lg{width:52px;height:46px;border-radius:10px}.ib.lg svg{width:22px;height:22px}
.ib.pp{width:60px;height:46px;border-radius:10px;background:rgba(var(--rgb),.16);border-color:rgba(var(--rgb),.5)}.ib.pp svg{width:24px;height:24px}
@keyframes halo{0%,100%{transform:scale(1);opacity:.7}50%{transform:scale(1.12);opacity:1}}
.grp{display:flex;gap:2px;padding:3px;border-radius:12px;background:rgba(255,255,255,.07)}
.grp .ib{border-color:transparent;background:transparent}
.grp .ib:active,.grp .ib.live{background:rgba(var(--rgb),.22);border-color:rgba(var(--rgb),.7)}

/* ---- stage ---- */
.stage{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 8px;min-height:0;gap:10px}
.stage h1{margin:0;font-size:22px;font-weight:600;line-height:1.3;word-break:break-word;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden;text-shadow:0 1px 10px rgba(0,0,0,.7),0 0 2px rgba(0,0,0,.9)}
.stage p{margin:0;color:var(--dim);font-size:13px;min-height:1.3em;text-shadow:0 1px 8px rgba(0,0,0,.8)}
.badge{display:inline-flex;gap:6px;align-items:center;height:24px;padding:0 10px;border-radius:7px;background:rgba(var(--rgb),.14);border:1px solid rgba(var(--rgb),.35);font-size:11px;font-weight:600;color:var(--ink)}

/* ---- bottom bar (like the desktop control bar) ---- */
.bar{padding:14px 14px 12px;display:flex;flex-direction:column;gap:12px}
.seekrow{display:flex;align-items:center;gap:10px;color:var(--faint);font-size:12px}
.seekrow span{min-width:42px;white-space:nowrap}.seekrow span:last-child{text-align:right}
.row{display:flex;align-items:center;gap:8px;justify-content:space-between}
.row .sp{flex:1;min-width:0}

/* segmented bars, like the desktop seek bar */
.seg{position:relative;flex:1;height:26px;touch-action:none;cursor:pointer}
.seg i{position:absolute;top:0;bottom:0;border-radius:1.5px;background:rgba(255,255,255,.14);transition:transform .2s cubic-bezier(.3,1.6,.5,1),background .12s}
.seg i.on{background:var(--c1)}
.seg.vol{height:20px}
.seg .head{position:absolute;top:-3px;bottom:-3px;width:6px;margin-left:-3px;border-radius:3px;background:#fff;box-shadow:0 0 14px 3px rgba(var(--rgb),.55);pointer-events:none}
.seg .tip{position:absolute;bottom:34px;transform:translateX(-50%);background:rgba(0,0,0,.92);border:1px solid var(--line);border-radius:7px;padding:3px 8px;font-size:12px;opacity:0;transition:opacity .15s;pointer-events:none;white-space:nowrap}
.seg.drag .tip{opacity:1}

/* ---- pop-up sheets: same look as the desktop pop-ups ---- */
.veil{position:fixed;inset:0;background:rgba(0,0,0,.55);opacity:0;pointer-events:none;transition:opacity .2s;z-index:4}
.veil.on{opacity:1;pointer-events:auto}
.sheet{position:fixed;left:50%;bottom:0;width:100%;max-width:560px;max-height:74vh;transform:translate(-50%,105%);transition:transform .28s cubic-bezier(.2,.8,.2,1);z-index:5;display:flex;flex-direction:column;border-radius:16px 16px 0 0;padding-bottom:env(safe-area-inset-bottom)}
.sheet{background:rgba(12,11,17,.98)}
.sheet.open{transform:translate(-50%,0)}
.sheet h2{margin:0;padding:16px 18px 8px;font-size:11px;letter-spacing:.14em;color:var(--dim);font-weight:600}
.sheet ul{list-style:none;margin:0;padding:2px 8px 12px;overflow:auto}
.sheet li{height:40px;padding:0 10px;border-radius:7px;display:flex;gap:10px;align-items:center;border:1px solid transparent;transition:background .15s,border-color .15s,transform .2s}
.sheet li svg{width:14px;height:14px;flex:none}
.sheet li span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sheet li em{margin-left:auto;font-style:normal;color:var(--dim);font-size:12px;white-space:nowrap}
@media (hover:hover){.sheet li:hover{background:rgba(var(--rgb),.16);border-color:rgba(var(--rgb),.4);transform:translateX(3px)}}
.sheet li:active{background:rgba(var(--rgb),.22);border-color:rgba(var(--rgb),.55);transform:translateX(3px)}
.sheet li.cur{background:rgba(255,255,255,.08)}.sheet li.dis{opacity:.4}
.send{padding:4px 16px 18px;overflow:auto;display:flex;flex-direction:column;gap:12px}
.send .note{color:var(--dim);font-size:12px;line-height:1.5}
.send .pick{height:46px;border-radius:10px;border:1px solid rgba(var(--rgb),.5);background:rgba(var(--rgb),.16);color:var(--ink);font:600 13px var(--mono);display:flex;align-items:center;justify-content:center;gap:8px;transition:background .18s,border-color .18s,transform .25s cubic-bezier(.3,1.6,.5,1)}
.send .pick:active{background:rgba(var(--rgb),.3);border-color:rgba(var(--rgb),.85);transform:translateY(-1.5px) scale(1.02)}
.job{display:flex;flex-direction:column;gap:6px;padding:10px 12px;border-radius:9px;background:rgba(255,255,255,.05);border:1px solid var(--line);font-size:12px}
.job div{display:flex;gap:8px;align-items:center}.job span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1}.job em{font-style:normal;color:var(--dim)}
.job .bar2{height:5px;border-radius:3px;background:#333;overflow:hidden}.job .bar2 i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--c1),var(--c0));transition:width .15s}
.job.err{border-color:#6b2630}.job.err em{color:#ffb4bd}
.empty{color:var(--dim);text-align:center;padding:28px 20px;font-size:12px}
.fx{padding:4px 16px 18px;overflow:auto;display:flex;flex-direction:column;gap:12px}
.chips{display:flex;gap:8px;flex-wrap:wrap}
.chip{position:relative;height:30px;padding:0 12px;border-radius:8px;border:1px solid rgba(var(--rgb),.16);background:rgba(var(--rgb),.06);color:var(--ink);font:600 12px var(--mono);transition:background .15s,border-color .15s,transform .25s cubic-bezier(.3,1.6,.5,1)}
.chip.sel{background:rgba(var(--rgb),.3);border-color:rgba(var(--rgb),.75)}
.chip:active{transform:scale(1.05);border-color:rgba(var(--rgb),.6)}
.fx label{display:flex;align-items:center;gap:10px;font-size:12px;color:var(--dim)}
.fx label span{width:80px}.fx label b{width:40px;text-align:right;color:var(--ink);font-weight:500}
input[type=range]{-webkit-appearance:none;appearance:none;flex:1;height:30px;background:transparent;margin:0;touch-action:none}
input[type=range]::-webkit-slider-runnable-track{height:6px;border-radius:3px;background:linear-gradient(90deg,rgba(var(--rgb),.9) var(--p,0%),#333 var(--p,0%))}
input[type=range]::-moz-range-track{height:6px;border-radius:3px;background:#333}
input[type=range]::-moz-range-progress{height:6px;border-radius:3px;background:rgba(var(--rgb),.9)}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;border-radius:50%;background:#fff;margin-top:-6px;box-shadow:0 0 0 0 rgba(var(--rgb),.25);transition:box-shadow .2s}
input[type=range]::-moz-range-thumb{width:18px;height:18px;border:0;border-radius:50%;background:#fff}
input[type=range]:active::-webkit-slider-thumb{box-shadow:0 0 0 9px rgba(var(--rgb),.25)}
.banner{position:fixed;left:14px;right:14px;top:max(12px,env(safe-area-inset-top));background:#2a1216;border:1px solid #6b2630;color:#ffb4bd;padding:10px 14px;border-radius:10px;font-size:12px;text-align:center;transform:translateY(-150%);transition:transform .25s;z-index:9}
.banner.on{transform:none}

/* ===== Minimal mood: plain black, hairline borders, white accents (no colour glow) ===== */
:root{--bg:#0a0a0a;--panel:#111;--rgb:255,255,255;--line:rgba(255,255,255,.12);--acc:#fff}
.bg i,.bg u,.bg b{display:none}
.bg{background:#0a0a0a}
.panel{border:1px solid rgba(255,255,255,.1)}
.panel::before,.panel::after,.ib::after{content:none!important;display:none!important}
@media (hover:hover){.panel:hover{border-color:rgba(255,255,255,.22)}}
.panel.live{border-color:rgba(255,255,255,.22)}
.ib{border-color:rgba(255,255,255,.12);background:rgba(255,255,255,.04)}
@media (hover:hover){.ib:hover{background:rgba(255,255,255,.1);border-color:rgba(255,255,255,.3)}}
.ib:active,.ib.live{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.4)}
.ib.on{background:#fff;border-color:#fff;color:#000}.ib.on svg{color:#000}
.ib.pp{background:#fff;border-color:#fff;color:#000}.ib.pp:active{background:#d9d9d9}
.grp{background:rgba(255,255,255,.05)}.grp .ib{border-color:transparent;background:transparent}
.grp .ib:active,.grp .ib.live{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.3)}
.seg i.on{background:#fff}
.seg .head{box-shadow:none;background:#fff}
.sheet{background:#101010}
@media (hover:hover){.sheet li:hover{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.18)}}
.sheet li:active{background:rgba(255,255,255,.12);border-color:rgba(255,255,255,.25)}
.chip{border-color:rgba(255,255,255,.14);background:rgba(255,255,255,.05)}
.chip.sel{background:#fff;color:#000;border-color:#fff}
.chip:active{border-color:rgba(255,255,255,.5)}
.send .pick{border-color:rgba(255,255,255,.22);background:rgba(255,255,255,.07)}
.send .pick:active{background:rgba(255,255,255,.16);border-color:rgba(255,255,255,.5)}
.job .bar2 i{background:#fff}
input[type=range]::-webkit-slider-runnable-track{background:linear-gradient(90deg,#fff var(--p,0%),#333 var(--p,0%))}
input[type=range]::-moz-range-progress{background:#fff}
input[type=range]:active::-webkit-slider-thumb{box-shadow:0 0 0 9px rgba(255,255,255,.18)}
.stage h1,.stage p{text-shadow:none}
/* balanced two-column choice rows */
.cap{font-size:10px;letter-spacing:.16em;color:var(--faint);font-weight:600;margin:2px 2px -4px}
.chips.two{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.chips.two .chip{height:40px;width:100%;padding:0 8px;font-size:13px;display:flex;align-items:center;justify-content:center}
/* connection status, top right */
.net{display:flex;align-items:center;gap:8px;height:36px;padding:0 12px;white-space:nowrap;font-size:12px}
.net b{font-weight:600}.net #nets{color:var(--dim)}
.net .nd{width:8px;height:8px;border-radius:50%;background:#6e6e6e}
.net.max .nd{background:#4ade80;box-shadow:0 0 0 3px rgba(74,222,128,.18)}
.net.good .nd{background:#a3e635;box-shadow:0 0 0 3px rgba(163,230,53,.16)}
.net.poor .nd{background:#fbbf24;box-shadow:0 0 0 3px rgba(251,191,36,.16)}
.net.bad .nd{background:#f87171;box-shadow:0 0 0 3px rgba(248,113,113,.18)}
.grp .ib.pp{background:#fff;border-color:#fff;color:#000}.grp .ib.pp:active,.grp .ib.pp.live{background:#d6d6d6;border-color:#d6d6d6}
.dock{align-self:center}
/* ---- search ---- */
.sbar{display:flex;align-items:center;gap:10px;width:100%;height:46px;padding:0 14px;font:inherit;font-size:14px;color:var(--faint);text-align:left;cursor:text;-webkit-tap-highlight-color:transparent}
.sbar svg{width:18px;height:18px;flex:none;color:var(--dim)}
.sbar span{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sbar kbd{font:600 11px var(--mono);color:var(--faint);border:1px solid rgba(255,255,255,.14);border-radius:6px;padding:2px 6px}
.sp{position:fixed;inset:0;z-index:8;background:#0a0a0a;display:flex;flex-direction:column;height:100vh;height:100dvh;transform:translateY(100%);visibility:hidden;transition:transform .26s cubic-bezier(.2,.8,.2,1),visibility 0s .26s}
.sp.open{transform:none;visibility:visible;transition:transform .26s cubic-bezier(.2,.8,.2,1)}
.sph{display:flex;align-items:center;gap:10px;padding:calc(env(safe-area-inset-top) + 10px) 12px 8px}
.sbox{flex:1;min-width:0;display:flex;align-items:center;gap:10px;height:48px;padding:0 6px 0 14px;border-radius:12px;background:#111;border:1px solid rgba(255,255,255,.18)}
.sbox:focus-within{border-color:rgba(255,255,255,.5)}
.sbox svg{width:18px;height:18px;flex:none;color:var(--dim)}
.sbox input{-webkit-user-select:text;user-select:text;-webkit-touch-callout:default;flex:1;min-width:0;background:none;border:0;outline:0;color:#fff;font:16px var(--mono);padding:0}
.sbox input::placeholder{color:var(--faint)}
.sbox input{-webkit-appearance:none;appearance:none}
.sbox input::-webkit-search-cancel-button,.sbox input::-webkit-search-decoration{-webkit-appearance:none;display:none}
.sbox button{width:36px;height:36px;border:0;background:none;color:var(--dim);display:none;align-items:center;justify-content:center;padding:0}
.sbox.has button{display:flex}
.sph .cancel{border:0;background:none;color:var(--ink);font:600 13px var(--mono);padding:8px 4px}
.shints{display:flex;gap:8px;overflow-x:auto;padding:4px 12px 10px;scrollbar-width:none}
.shints::-webkit-scrollbar{display:none}
.shints .chip{flex:none;height:30px}
.sres{flex:1;overflow:auto;-webkit-overflow-scrolling:touch;padding-bottom:calc(env(safe-area-inset-bottom) + 8px)}
.shead{padding:14px 16px 6px;font-size:10px;letter-spacing:.16em;color:var(--faint);font-weight:600}
.sr{display:flex;align-items:center;gap:12px;padding:6px 8px 6px 14px;min-height:58px;border-bottom:1px solid rgba(255,255,255,.05);position:relative;-webkit-tap-highlight-color:transparent}
.sr:active{background:rgba(255,255,255,.08)}
.sr>svg{width:20px;height:20px;flex:none;color:var(--dim)}
.sr .m{flex:1;min-width:0}
.sr .t{font-size:14px;line-height:1.3;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--ink)}
.typed .sr .t{color:#b4b4b4}
.sr mark{background:none;color:#fff;font-weight:700}
.sr .s{font-size:11px;color:var(--faint);margin-top:2px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sr .q{width:44px;height:44px;border-radius:10px;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.05);color:var(--ink);display:flex;align-items:center;justify-content:center;flex:none;padding:0}
.sr .q:active{background:rgba(255,255,255,.2)}
.sr .q svg{width:18px;height:18px}
.sr .pg{position:absolute;left:46px;right:68px;bottom:4px;height:2px;border-radius:1px;background:rgba(255,255,255,.1)}
.sr .pg i{display:block;height:100%;background:#fff;border-radius:1px}
.sfoot{padding:8px 16px calc(env(safe-area-inset-bottom) + 10px);font-size:11px;color:var(--faint);border-top:1px solid rgba(255,255,255,.08);display:flex;justify-content:space-between;gap:10px}
.stoast{position:fixed;left:50%;bottom:calc(env(safe-area-inset-bottom) + 64px);transform:translate(-50%,20px);background:#fff;color:#000;font:600 12px var(--mono);padding:9px 14px;border-radius:10px;opacity:0;pointer-events:none;transition:.2s;z-index:9;white-space:nowrap}
.stoast.on{opacity:1;transform:translate(-50%,0)}
</style>
</head>
<body data-token="__TOKEN__">
<div class="bg"><i></i><i></i><i></i><i></i><b></b><u></u></div>
<div class="banner" id="ban">Lost the connection to Flow~ &mdash; reconnecting&hellip;</div>
<div class="app">
  <div class="top">
    <div class="panel brand"><img src="/logo.png?t=__TOKEN__" alt="">Flow~ <span style="color:var(--dim);font-weight:500">remote</span></div>
    <div class="panel net" id="net" title="Connection to the computer"><span class="nd"></span><b id="netq">&hellip;</b><span id="nets"></span></div>
  </div>

  <button class="panel sbar" id="sbar" aria-label="Search the computer"><span id="sbtxt">Search your computer</span></button>

  <div class="stage">
    <h1 id="title">Nothing playing</h1>
    <p id="sub"></p>
    <span class="badge" id="resumed" style="display:none"></span>
  </div>

  <div class="panel bar" id="bar">
    <div class="seekrow"><span id="pos">0:00</span><div class="seg" id="seek"></div><span id="dur">0:00</span></div>
    <div class="row">
      <div class="grp">
        <button class="ib lg" id="prev" data-i="prev" aria-label="Previous"></button>
        <button class="ib pp" id="play" data-i="play" aria-label="Play or pause"></button>
        <button class="ib lg" id="next" data-i="next" aria-label="Next"></button>
      </div>
      <div class="grp">
        <button class="ib lg" id="back" data-i="back" aria-label="Back 10 seconds"></button>
        <button class="ib lg" id="fwd" data-i="fwd" aria-label="Forward 10 seconds"></button>
      </div>
    </div>
    <div class="row">
      <button class="ib" id="mute" data-i="vol2" aria-label="Mute"></button>
      <div class="seg vol" id="vol"></div>
    </div>
  </div>

  <div class="panel acts dock">
    <button class="ib" id="snd" data-i="upload" aria-label="Send a file from this phone"></button>
    <button class="ib" id="pic" data-i="sliders" aria-label="Picture"></button>
    <button class="ib" id="subs" data-i="subtitle" aria-label="Subtitles"></button>
    <button class="ib" id="aud" data-i="audio" aria-label="Audio track"></button>
    <button class="ib" id="que" data-i="list" aria-label="Queue"></button>
    <button class="ib" id="rec" data-i="open" aria-label="Recent"></button>
  </div>
</div>
<div class="sp" id="sp" role="dialog" aria-label="Search">
  <div class="sph">
    <div class="sbox" id="sbox"><span id="sico"></span><input id="sinput" type="text" inputmode="search" enterkeyhint="search" placeholder="Search the computer" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false"><button id="sclr" aria-label="Clear"></button></div>
    <button class="cancel" id="scancel">Cancel</button>
  </div>
  <div class="shints" id="shints"></div>
  <div class="sres" id="sres"></div>
  <div class="sfoot"><span id="sstat"></span><span>tap = play &middot; + = queue</span></div>
</div>
<div class="stoast" id="stoast"></div>
<input type="file" id="file" multiple accept="video/*,audio/*,.mkv,.mka,.flac,.opus,.ogg,.m2ts,.ts,.avi,.wmv,.srt,.ass,.ssa,.vtt" style="display:none">
<div class="veil" id="veil"></div>
<div class="panel sheet" id="sheet"><h2 id="sheetTitle"></h2><ul id="list"></ul><div class="fx" id="fx" style="display:none"></div><div class="send" id="sendbox" style="display:none"></div></div>
<script>
(function(){
var TOKEN=document.body.dataset.token, ICONS=__ICONS__, S=null, sheet="", lastOk=0, local=0, localAt=0, drag=false, volDrag=false;
var $=function(i){return document.getElementById(i)};
function icon(n,sz){var d=ICONS[n]||{};return '<svg viewBox="0 0 24 24" width="'+(sz||18)+'" height="'+(sz||18)+'">'+
  (d.fill?'<path d="'+d.fill+'" fill="currentColor"/>':'')+(d.stroke?'<path d="'+d.stroke+'" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>':'')+'</svg>'}
function setIcon(el,n){el.dataset.i=n;el.innerHTML=icon(n)}
document.querySelectorAll("[data-i]").forEach(function(b){b.innerHTML=icon(b.dataset.i)});
function fmt(ms){ms=Math.max(0,Math.floor(ms/1000));var h=Math.floor(ms/3600),m=Math.floor(ms%3600/60),s=ms%60;
  return (h?h+":"+(m<10?"0":"")+m:m)+":"+(s<10?"0":"")+s}
function esc(t){var d=document.createElement("div");d.textContent=t==null?"":t;return d.innerHTML}
function api(path,body){
  var o={method:body?"POST":"GET",headers:{"X-Flow-Token":TOKEN}};
  if(body){o.headers["Content-Type"]="application/json";o.body=JSON.stringify(body)}
  return fetch(path,o).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()});
}
function cmd(c,v){api("/api/cmd",{cmd:c,value:v}).then(function(s){if(s&&s.state)apply(s.state)}).catch(function(){})}

/* tapping any control makes it "come alive" for a moment, like hovering with a mouse */
document.addEventListener("pointerdown",function(e){var t=e.target.closest(".ib,.panel");if(!t)return;
  document.querySelectorAll(".panel").forEach(function(p){if(p.contains(e.target))p.classList.add("live")});
  if(t.classList.contains("ib"))t.classList.add("live");
  setTimeout(function(){document.querySelectorAll(".live").forEach(function(x){x.classList.remove("live")})},900)},true);

/* ---- segmented bar (same idea as the desktop SegBar) ---- */
function SegBar(el,opt){
  var segs=[],count=0,val=0,hov=-1,head=null,tip=null,down=false;
  head=document.createElement("div");head.className="head";tip=document.createElement("div");tip.className="tip";
  function colour(m){return "#fff"}                       // Minimal mood: plain white segments
  function build(){
    var w=el.clientWidth,sw=4,gap=2;count=Math.max(1,Math.floor((w+gap)/(sw+gap)));var pitch=(w+gap)/count;
    el.innerHTML="";segs=[];
    for(var i=0;i<count;i++){var s=document.createElement("i");s.style.left=Math.round(i*pitch)+"px";s.style.width=(Math.round(i*pitch+pitch-gap)-Math.round(i*pitch))+"px";el.appendChild(s);segs.push(s)}
    if(opt.head)el.appendChild(head);el.appendChild(tip);paint()}
  function paint(){
    for(var i=0;i<count;i++){var m=(i+.5)/count,on=m<=val,s=segs[i];
      s.classList.toggle("on",on);s.style.background=on?colour(m):"";
      var near=hov>=0?Math.max(0,1-Math.abs(m-hov)*count/7):0;s.style.transform="scaleY("+(1+.6*near)+")"}
    if(opt.head){head.style.display=(val>.002&&val<.998)?"":"none";head.style.left=(val*100)+"%"}}
  function frac(e){var r=el.getBoundingClientRect();return Math.max(0,Math.min(1,(e.clientX-r.left)/r.width))}
  el.addEventListener("pointerdown",function(e){down=true;el.setPointerCapture(e.pointerId);el.classList.add("drag");hov=frac(e);val=hov;paint();opt.drag&&opt.drag(true);opt.move&&opt.move(val)});
  el.addEventListener("pointermove",function(e){if(!down)return;hov=frac(e);val=hov;paint();opt.move&&opt.move(val);
    tip.style.left=(hov*100)+"%";if(opt.tip)tip.textContent=opt.tip(hov)});
  function up(e){if(!down)return;down=false;el.classList.remove("drag");var v=frac(e);hov=-1;val=v;paint();opt.drag&&opt.drag(false);opt.done&&opt.done(v)}
  el.addEventListener("pointerup",up);el.addEventListener("pointercancel",up);
  window.addEventListener("resize",build);
  return {set:function(v){if(down)return;val=Math.max(0,Math.min(1,v));paint()},rebuild:build,recolour:paint};
}
var seek=SegBar($("seek"),{head:true,tip:function(f){return fmt(f*(S?S.dur:0))},
  drag:function(d){drag=d},move:function(f){$("pos").textContent=fmt(f*(S?S.dur:0))},
  done:function(f){cmd("seek",Math.round(f*(S?S.dur:0)))}});
var vt=0,vol=SegBar($("vol"),{drag:function(d){volDrag=d;if(!d)setTimeout(function(){volDrag=false},400)},
  move:function(f){var n=Date.now();if(n-vt>90){vt=n;cmd("volume",f)}},done:function(f){cmd("volume",f)}});
requestAnimationFrame(function(){seek.rebuild();vol.rebuild()});

function apply(s){
  var first=!S;S=s;lastOk=Date.now();$("ban").classList.remove("on");offline=false;
  $("title").textContent=s.hasMedia?s.title:"Nothing playing";
  $("sub").textContent=s.hasMedia?(s.subtitle||(s.isAudio?"Audio":"Video")):"Pick something from Recent, or open a file on the computer";
  setIcon($("play"),s.playing?"pause":"play");
  local=s.pos;localAt=Date.now();
  if(!drag)drawPos(s.pos);
  $("dur").textContent="-"+fmt(Math.max(0,s.dur-s.pos));
  if(!volDrag)vol.set(s.muted?0:s.volume);
  setIcon($("mute"),(s.muted||s.volume===0)?"vol0":(s.volume<.34?"vol1":(s.volume<.67?"vol2":"vol3")));
  $("subs").classList.toggle("on",s.activeSub>=0);
  $("subs").style.display=s.subs&&s.subs.length?"":"none";
  $("aud").style.display=s.audio&&s.audio.length>1?"":"none";
  $("pic").style.display=s.hasVideo?"":"none";
  if(first){seek.recolour();vol.recolour()}
  if(sheet)fill();
}
function drawPos(ms){var d=S?S.dur:0;$("pos").textContent=fmt(ms);seek.set(d>0?Math.min(1,ms/d):0)}
setInterval(function(){if(S&&S.playing&&!drag){var ms=local+(Date.now()-localAt)*S.speed;if(S.dur)ms=Math.min(ms,S.dur);drawPos(ms);$("dur").textContent="-"+fmt(Math.max(0,S.dur-ms))}},250);
/* ---- connection quality: round-trip time of the state poll + a small download probe ---- */
var net={rtt:0,mbps:0},offline=false;
function showNet(){
  var q,c;
  if(offline){q="Offline";c="bad"}
  else if(!net.mbps){q="\u2026";c=""}
  else if(net.rtt<=50&&net.mbps>=40){q="Max";c="max"}
  else if(net.rtt<=120&&net.mbps>=12){q="Good";c="good"}
  else if(net.rtt<=300&&net.mbps>=3){q="Poor";c="poor"}
  else{q="Bad";c="bad"}
  $("net").className="panel net "+c;$("netq").textContent=q;
  $("nets").textContent=(!offline&&net.mbps)?(net.mbps>=100?Math.round(net.mbps):net.mbps.toFixed(net.mbps>=10?0:1))+" Mbps":"";
  $("net").title=offline?"No connection to the computer":"Round trip "+Math.round(net.rtt)+" ms"}
function poll(){var t0=performance.now();api("/api/state").then(function(s){var r=performance.now()-t0;net.rtt=net.rtt?net.rtt*.7+r*.3:r;apply(s);showNet()})
  .catch(function(){if(Date.now()-lastOk>3500){offline=true;$("ban").classList.add("on");showNet()}})}
function probe(){var t0=performance.now();fetch("/api/probe",{headers:{"X-Flow-Token":TOKEN},cache:"no-store"}).then(function(r){return r.arrayBuffer()}).then(function(b){
  var dt=Math.max(.001,(performance.now()-t0)/1000),m=b.byteLength*8/1e6/dt;net.mbps=net.mbps?net.mbps*.55+m*.45:m;showNet()}).catch(function(){})}
setInterval(poll,900);poll();setInterval(probe,6000);setTimeout(probe,500);

$("play").onclick=function(){cmd("toggle")};
$("prev").onclick=function(){cmd("prev")};$("next").onclick=function(){cmd("next")};
$("back").onclick=function(){cmd("seekBy",-10000)};$("fwd").onclick=function(){cmd("seekBy",10000)};
$("mute").onclick=function(){cmd("mute")};

function open(name){sheet=name;fill();$("sheet").classList.add("open");$("veil").classList.add("on")}
function close(){sheet="";$("sheet").classList.remove("open");$("veil").classList.remove("on")}
$("veil").onclick=close;
$("snd").onclick=function(){open("send")};$("subs").onclick=function(){open("subs")};$("aud").onclick=function(){open("audio")};
$("que").onclick=function(){open("queue")};$("rec").onclick=function(){open("recent")};$("pic").onclick=function(){open("picture")};
function row(c,v,cur,txt,extra,dis){return '<li data-c="'+c+'" data-v="'+v+'" class="'+(cur?"cur ":"")+(dis?"dis":"")+'">'+(cur?icon("check",14):'<svg width="14" height="14"></svg>')+'<span>'+esc(txt)+'</span>'+(extra?'<em>'+extra+'</em>':'')+'</li>'}
function fill(){
  var h="",t="",L=$("list");if(!S)return;
  if(sheet==="subs"){t="SUBTITLES";h=row("subtitle",-1,S.activeSub<0,"Off");S.subs.forEach(function(x,i){h+=row("subtitle",i,i===S.activeSub,x.label,"",!x.usable)})}
  if(sheet==="audio"){t="AUDIO TRACK";S.audio.forEach(function(x,i){h+=row("audio",i,i===S.activeAudio,x.label)})}
  if(sheet==="queue"){t="QUEUE";S.queue.forEach(function(x,i){h+=row("playIndex",i,i===S.index,x.title)});if(!h)h='<div class="empty">The queue is empty</div>'}
  if(sheet==="recent"){t="RECENT";S.recent.forEach(function(x,i){h+=row(x.resume>0?"continueRecent":"openRecent",i,false,x.title,x.resume>0?fmt(x.resume):"")});if(!h)h='<div class="empty">Nothing played yet</div>'}
  if(sheet==="picture")t="PICTURE";
  if(sheet==="send")t="SEND TO PLAYER";
  $("sheetTitle").textContent=t;
  var big=sheet==="picture"||sheet==="send";
  $("list").style.display=big?"none":"";$("fx").style.display=sheet==="picture"?"":"none";$("sendbox").style.display=sheet==="send"?"":"none";
  if(sheet==="picture"){fillFx();return}
  if(sheet==="send"){paintSend();return}
  if(L.dataset.h!==h){L.dataset.h=h;L.innerHTML=h}
}
var FXM=[["off","Original"],["hdr","HDR boost"],["cinematic","Cinematic"],["vibrant","Vibrant"]];
var FXS=[["fxBrightness","Brightness",-0.3,0.3,0.01],["fxContrast","Contrast",-0.3,0.5,0.01],["fxSaturation","Colour",-0.6,0.8,0.01],["fxWarmth","Warmth",-1,1,0.05],["fxVignette","Vignette",0,1,0.05]];
var fxBuilt=false,fxDrag="";
function fillFx(){
  var F=$("fx"),f=S.fx||{};
  if(!fxBuilt){
    var h='<div class="chips two">';FXM.forEach(function(m){h+='<button class="chip" data-p="'+m[0]+'">'+m[1]+'</button>'});h+='</div>';
    FXS.forEach(function(x){h+='<label><span>'+x[1]+'</span><input type="range" data-k="'+x[0]+'" min="'+x[2]+'" max="'+x[3]+'" step="'+x[4]+'"><b></b></label>'});
    F.innerHTML=h;fxBuilt=true;
    F.addEventListener("click",function(e){var b=e.target.closest("button");if(b)cmd("fxPreset",b.dataset.p)});
    F.addEventListener("input",function(e){var r=e.target;if(!r.dataset.k)return;fxDrag=r.dataset.k;
      r.nextElementSibling.textContent=(+r.value).toFixed(2);r.style.setProperty("--p",((r.value-r.min)/(r.max-r.min)*100)+"%");
      var n=Date.now();if(n-(fillFx.t||0)>90){fillFx.t=n;cmd(r.dataset.k,+r.value)}});
    F.addEventListener("change",function(e){var r=e.target;if(r.dataset.k){cmd(r.dataset.k,+r.value);setTimeout(function(){fxDrag=""},400)}});
  }
  F.querySelectorAll(".chip").forEach(function(b){b.classList.toggle("sel",b.dataset.p===f.preset)});
  F.querySelectorAll("input").forEach(function(r){if(fxDrag===r.dataset.k)return;r.value=f[r.dataset.k]||0;r.nextElementSibling.textContent=(+r.value).toFixed(2);r.style.setProperty("--p",((r.value-r.min)/(r.max-r.min)*100)+"%")});
}
/* ---- send files from this phone to the computer: stream them live, or upload and save ---- */
var how="stream",when="play",jobs=[],uploading=false,sendBuilt=false,lastPaint=0,streams={},polling=0,openChain=Promise.resolve(),lock=null;
var SUB=/\.(srt|ass|ssa|vtt|sub)$/i;
function mb(n){return n>=1073741824?(n/1073741824).toFixed(2)+" GB":(n/1048576).toFixed(n>=104857600?0:1)+" MB"}
function folderName(){var p=(S&&S.saveDir||"").replace(/\\/g,"/").split("/").filter(Boolean);return p.slice(-2).join("/")||"Videos"}
function paintSend(force){
  var B=$("sendbox");
  if(!sendBuilt){sendBuilt=true;
    B.innerHTML='<div class="cap">HOW</div><div class="chips two" id="howchips"><button class="chip sel" data-how="stream">Stream now</button><button class="chip" data-how="upload">Upload &amp; save</button></div>'+
      '<div class="cap">THEN</div><div class="chips two" id="whenchips"><button class="chip sel" data-when="play">Play now</button><button class="chip" data-when="queue">Add to queue</button></div>'+
      '<button class="pick" id="pick">'+icon("upload",18)+'Choose files…</button><div class="note" id="sendnote"></div><div id="jobs"></div>';
    B.addEventListener("click",function(e){
      var c=e.target.closest(".chip");
      if(c&&c.dataset.how){how=c.dataset.how;paintSend(true);return}
      if(c&&c.dataset.when){when=c.dataset.when;paintSend(true);return}
      var st=e.target.closest("[data-stop]");if(st){stopStream(st.dataset.stop);return}
      if(e.target.closest("#pick"))$("file").click()});
  }
  var now=Date.now();if(!force&&now-lastPaint<120)return;lastPaint=now;
  document.querySelectorAll("#howchips .chip").forEach(function(x){x.classList.toggle("sel",x.dataset.how===how)});
  document.querySelectorAll("#whenchips .chip").forEach(function(x){x.classList.toggle("sel",x.dataset.when===when)});
  $("sendnote").textContent=how==="stream"?"Plays straight from this phone: nothing is copied and it starts right away. Keep this page open and the screen on while it plays.":
    "Sent to the computer and saved in its "+folderName()+" folder, then played. The phone page only has to stay open while it sends.";
  var h="";jobs.slice(-6).forEach(function(j){
    var st=j.state==="done"?"saved":j.state==="err"?esc(j.err):j.state==="up"?Math.round(j.pct*100)+"%":j.state==="stream"?"streaming · "+mb(j.sent||0):j.state==="stopped"?"stopped":"waiting";
    h+='<div class="job '+(j.state==="err"?"err":"")+'"><div><span>'+esc(j.name)+'</span><em>'+st+'</em>'+(j.state==="stream"?'<button class="chip" data-stop="'+j.sid+'" style="height:24px;padding:0 9px">Stop</button>':'')+'</div>'+
       (j.state==="up"||j.state==="done"?'<div class="bar2"><i style="width:'+Math.round(j.pct*100)+'%"></i></div>':'')+'</div>'});
  $("jobs").innerHTML=h;
  $("snd").classList.toggle("on",jobs.some(function(j){return j.state==="up"||j.state==="wait"||j.state==="stream"}));
}
$("file").addEventListener("change",function(){
  var arr=Array.prototype.slice.call(this.files);this.value="";
  arr.forEach(function(f,i){jobs.push({f:f,name:f.name,pct:0,state:"wait",mode:(when==="play"&&i===0)?"play":"queue",
    how:(how==="stream"&&!SUB.test(f.name))?"stream":"upload"})});
  paintSend(true);runJobs()});
function hdr(){return {"X-Flow-Token":TOKEN}}
function runJobs(){
  jobs.filter(function(j){return j.state==="wait"&&j.how==="stream"}).forEach(function(j){
    j.state="opening";openChain=openChain.then(function(){return openStream(j)})});
  if(uploading)return;var j=jobs.filter(function(x){return x.state==="wait"&&x.how==="upload"})[0];if(!j)return;
  uploading=true;j.state="up";paintSend(true);
  var x=new XMLHttpRequest();x.open("POST","/api/upload?name="+encodeURIComponent(j.name)+"&mode="+j.mode);
  x.setRequestHeader("X-Flow-Token",TOKEN);
  x.upload.onprogress=function(e){if(e.lengthComputable){j.pct=e.loaded/e.total;paintSend()}};
  function end(ok,msg){uploading=false;j.state=ok?"done":"err";if(ok)j.pct=1;else j.err=msg;paintSend(true);runJobs()}
  x.onload=function(){if(x.status===200)end(true);else{var m="failed";try{m=JSON.parse(x.responseText).error||m}catch(e){}end(false,m)}};
  x.onerror=function(){end(false,"connection lost")};x.ontimeout=x.onerror;
  x.send(j.f);
}
function openStream(j){
  return fetch("/api/stream/open?name="+encodeURIComponent(j.name)+"&size="+j.f.size+"&mode="+j.mode,{method:"POST",headers:hdr()})
    .then(function(r){return r.json().then(function(b){return [r.status,b]})})
    .then(function(a){if(a[0]===200&&a[1].ok){j.sid=a[1].sid;j.state="stream";j.sent=0;streams[j.sid]=j;startPollers();keepAwake()}
      else{j.state="err";j.err=(a[1]&&a[1].error)||"failed"}paintSend(true)})
    .catch(function(){j.state="err";j.err="connection lost";paintSend(true)});
}
/* the computer asks for pieces of the file; the phone reads them from storage and sends them back */
function startPollers(){while(polling<2){polling++;pollLoop()}}
function pollLoop(){
  if(!Object.keys(streams).length){polling--;if(!polling)letSleep();return}
  fetch("/api/stream/poll",{headers:hdr()}).then(function(r){return r.json()}).then(function(job){
    if(!job||job.idle)return;var j=streams[job.sid];
    var q="sid="+encodeURIComponent(job.sid)+"&rid="+job.rid;
    if(!j)return fetch("/api/stream/data?"+q,{method:"POST",headers:{"X-Flow-Token":TOKEN,"X-Error":"1"},body:""});
    return j.f.slice(job.start,job.end+1).arrayBuffer().then(function(buf){
      return fetch("/api/stream/data?"+q,{method:"POST",headers:hdr(),body:buf}).then(function(){j.sent=(j.sent||0)+buf.byteLength;paintSend()})
    },function(){return fetch("/api/stream/data?"+q,{method:"POST",headers:{"X-Flow-Token":TOKEN,"X-Error":"1"},body:""})});
  }).catch(function(){return new Promise(function(r){setTimeout(r,800)})}).then(pollLoop);
}
function stopStream(sid){var j=streams[sid];delete streams[sid];if(j)j.state="stopped";
  fetch("/api/stream/close?sid="+encodeURIComponent(sid),{method:"POST",headers:hdr()}).catch(function(){});paintSend(true)}
window.addEventListener("pagehide",function(){Object.keys(streams).forEach(function(sid){
  try{navigator.sendBeacon("/api/stream/close?sid="+encodeURIComponent(sid)+"&t="+encodeURIComponent(TOKEN))}catch(e){}})});
function keepAwake(){try{if(navigator.wakeLock&&!lock)navigator.wakeLock.request("screen").then(function(l){lock=l;l.addEventListener("release",function(){lock=null})}).catch(function(){})}catch(e){}}
function letSleep(){try{if(lock){lock.release();lock=null}}catch(e){}}
document.addEventListener("visibilitychange",function(){if(document.visibilityState==="visible"&&Object.keys(streams).length)keepAwake()});
/* ---- search: the same engine as the desktop box, asked over Wi-Fi ---- */
var sp=$("sp"),si=$("sinput"),sres=$("sres"),sseq=0,stimer=0,sabort=null,sRows=[],stt=0;
var SOPS=["type:video","type:audio","type:series","type:folder","ext:mkv","size:>1gb","in:","-trailer"];
var SSRC={"continue":"CONTINUE WATCHING","recent":"RECENTLY PLAYED","queue":"IN QUEUE","folder":"FOLDERS"};
$("sbar").insertAdjacentHTML("afterbegin",icon("search",18));$("sico").innerHTML=icon("search",18);$("sclr").innerHTML=icon("close",16);
function hl(title,spans){var cp=Array.from(title),o="",p=0;(spans||[]).forEach(function(s){var a=Math.max(s[0],p),b=Math.min(s[1],cp.length);if(a>=b)return;
  o+=esc(cp.slice(p,a).join(""))+"<mark>"+esc(cp.slice(a,b).join(""))+"</mark>";p=b});return o+esc(cp.slice(p).join(""))}
function toast(t){var e=$("stoast");e.textContent=t;e.classList.add("on");clearTimeout(stt);stt=setTimeout(function(){e.classList.remove("on")},1500)}
function openSearch(){sp.classList.add("open");try{history.pushState({s:1},"")}catch(e){}setTimeout(function(){si.focus()},80);doSearch()}
function closeSearch(fromPop){sp.classList.remove("open");si.blur();if(!fromPop){try{if(history.state&&history.state.s)history.back()}catch(e){}}}
window.addEventListener("popstate",function(){if(sp.classList.contains("open"))closeSearch(true)});
$("sbar").onclick=openSearch;$("scancel").onclick=function(){closeSearch()};
$("sclr").onclick=function(){si.value="";si.focus();onType()};
function onType(){$("sbox").classList.toggle("has",!!si.value);clearTimeout(stimer);stimer=setTimeout(doSearch,si.value?80:0)}
si.addEventListener("input",onType);
si.addEventListener("keydown",function(e){if(e.key==="Enter"){e.preventDefault();var r=sRows[0];if(r){hitRow(r,false)}else si.blur()}});
function doSearch(){
  var q=si.value,my=++sseq;if(sabort){try{sabort.abort()}catch(e){}}
  sabort=window.AbortController?new AbortController():null;
  fetch("/api/search?q="+encodeURIComponent(q),{headers:{"X-Flow-Token":TOKEN},cache:"no-store",signal:sabort?sabort.signal:undefined})
    .then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).then(function(d){if(my===sseq)paintSearch(d,q)})
    .catch(function(e){if(e&&e.name==="AbortError")return;if(my===sseq)sres.innerHTML='<div class="empty">Can&rsquo;t reach the computer</div>'});
}
function paintSearch(d,q){
  var typed=!!q.trim(),rows=d.results||[],h="",last="";sRows=rows;
  sres.classList.toggle("typed",typed);
  rows.forEach(function(r,i){
    if(!typed&&r.src!==last&&SSRC[r.src]){h+='<div class="shead">'+SSRC[r.src]+'</div>'}last=r.src;
    var ic=r.kind==="audio"?"music":r.kind==="folder"?"open":"film";
    var sub=r.kind==="folder"?(r.count+" files"):[r.folder,r.size?mb(r.size):"",r.kind==="audio"?"audio":(r.cat==="series"?"series":r.cat==="extras"?"extra":"video")].filter(Boolean).join(" \u00b7 ");
    h+='<div class="sr" data-i="'+i+'">'+icon(ic,20)+'<div class="m"><div class="t">'+hl(r.title,r.spans)+'</div><div class="s">'+esc(sub)+'</div></div>'+
       (r.progress!==undefined?'<div class="pg"><i style="width:'+Math.round(r.progress*100)+'%"></i></div>':'')+
       '<button class="q" data-q="'+i+'" aria-label="Add to queue">'+icon("plus",18)+'</button></div>'});
  if(!rows.length)h='<div class="empty">'+(typed?"No match for &ldquo;"+esc(q.trim())+"&rdquo;<br>try fewer words, or check the spelling":"Nothing played yet &mdash; start typing")+'</div>';
  sres.innerHTML=h;
  var hs=typed?(d.hints||[]):SOPS;
  $("shints").innerHTML=hs.map(function(x){return '<button class="chip" data-h="'+esc(x)+'">'+esc(x)+'</button>'}).join("");
  $("shints").style.display=hs.length?"":"none";
  $("sstat").textContent=d.status||"";
}
function hitRow(r,queue){
  if(!r||!r.key)return;
  if(queue){cmd("queueKey",r.key);toast("Added to queue");return}
  cmd("playKey",r.key);closeSearch();
}
sres.addEventListener("click",function(e){
  var qb=e.target.closest("[data-q]");if(qb){hitRow(sRows[+qb.dataset.q],true);return}
  var row=e.target.closest(".sr");if(row)hitRow(sRows[+row.dataset.i],false)});
$("shints").addEventListener("click",function(e){var c=e.target.closest("[data-h]");if(!c)return;
  var h=c.dataset.h;si.value=si.value.trim()?si.value.replace(/\S*$/,h+(h.slice(-1)===":"?"":" ")):h;si.focus();onType()});
$("list").addEventListener("click",function(e){var li=e.target.closest("li");if(!li||!li.dataset.c||li.classList.contains("dis"))return;
  cmd(li.dataset.c,parseInt(li.dataset.v,10));close()});
})();
</script>
</body>
</html>
"""
