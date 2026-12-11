# v1.17（2026-12-11 オーナー「sound archeology の UI のいい部分を SAE にも反映」）
# sound archeology から取り入れたもの：
#  1. スマホは画面の下にアイコン付きのタブ（聴く・つくる…のように）。番号（01〜06）はやめる。パソコンは上にアイコン付きの丸いタブ
#  2. 止まっている時も下にミニプレーヤー（大きな丸い再生ボタン＋いまの状態）。鳴っている時は今までの下のバー（#dock）
#  3. いま見ている場所のタブを光らせる
# 何度流しても同じ結果になる。wire_v112 の後に流す。
import os,re
ROOT=os.path.join(os.path.dirname(__file__),'..');P=os.path.join(ROOT,'index.html');h=open(P,encoding='utf-8').read()
svg=lambda d:"url(\"data:image/svg+xml,"+("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"+d+"</svg>").replace('<','%3C').replace('>','%3E').replace('#','%23')+"\")"
IC={'tileSection':svg("<path d='M9 18V5l12-2v13'/><circle cx='6' cy='18' r='3'/><circle cx='18' cy='16' r='3'/>"),
 'playGroup':svg("<path d='M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6'/>"),
 'studioGroup':svg("<rect x='3' y='4' width='18' height='16' rx='2'/><path d='M7 8v8M11 6v12M15 9v6M19 8v8'/>"),
 'reelSection':svg("<rect x='6' y='2' width='12' height='20' rx='2'/><path d='M10 9l5 3-5 3z'/>"),
 'settingsGroup':svg("<circle cx='12' cy='12' r='3'/><path d='M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z'/>"),
 'siteSection':svg("<circle cx='12' cy='12' r='9'/><path d='M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18'/>")}
css=['<style id="ae-v117-nav">',
 '.jump a b{display:none}',
 '.jump a::before{content:"";flex:none;width:16px;height:16px;background:currentColor;-webkit-mask:var(--ic) center/contain no-repeat;mask:var(--ic) center/contain no-repeat}',
 '.jump a#adminEntry::before{display:none}',
 '.jump a[aria-current="true"]{background:#2a3a31;border-color:rgba(230,194,122,.55);color:var(--sun)}']
for k,v in IC.items(): css.append(f'.jump a[href="#{k}"]{{--ic:{v}}}')
css+=['@media (min-width:761px){.jump{justify-content:center}}',
 # ミニプレーヤー（止まっている時）
 '.miniPlay{position:fixed;left:8px;right:8px;bottom:12px;z-index:30;max-width:520px;margin:0 auto;display:flex;align-items:center;gap:12px;padding:8px 14px 8px 8px;border-radius:999px;background:rgba(20,26,22,.95);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border:1px solid #33433a;box-shadow:0 12px 40px rgba(0,0,0,.45)}',
 '.miniPlay[hidden]{display:none}','body{padding-bottom:96px}','html{scroll-padding-bottom:110px}',
 '.miniPlay button{flex:none;width:48px;height:48px;border-radius:50%;border:0;background:var(--sun);color:#1a1a12;display:grid;place-items:center;cursor:pointer;padding:0}',
 '.miniPlay button svg{width:20px;height:20px;margin-left:3px}',
 '.mpInfo{min-width:0;display:flex;flex-direction:column;gap:2px}',
 '.mpInfo b{font-size:14px;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
 '.mpInfo span{font-size:12px;color:#a9b3aa;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
 # スマホ：下のタブ
 '@media (max-width:760px){.jump{position:fixed;left:0;right:0;bottom:0;top:auto;z-index:31;margin:0;padding:6px 6px calc(6px + env(safe-area-inset-bottom));display:grid;grid-template-columns:repeat(5,1fr);gap:0;background:rgba(16,21,18,.97);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border-top:1px solid #2f3c35;overflow:visible}',
 '.jump a{flex-direction:column;justify-content:center;gap:4px;min-height:52px;padding:0 2px;border:0;border-radius:12px;background:transparent;font-size:10.5px;font-weight:600;color:#a9b3aa;text-align:center;line-height:1.15}',
 '.jump a::before{width:22px;height:22px}',
 '.jump a[aria-current="true"]{background:transparent;color:var(--sun)}',
 '.jump a[href="#siteSection"],.jump a#adminEntry{display:none}',
 '.dock{bottom:calc(64px + env(safe-area-inset-bottom));border-radius:18px;left:8px;right:8px;padding:8px 10px;border:1px solid rgba(230,194,122,.35)}',
 '.miniPlay{bottom:calc(64px + env(safe-area-inset-bottom))}',
 'body{padding-bottom:calc(150px + env(safe-area-inset-bottom))}html{scroll-padding-bottom:calc(160px + env(safe-area-inset-bottom))}}',
 '</style>']
CSS=''.join(css)
h=re.sub(r'<style id="ae-v117-nav">.*?</style>','',h,flags=re.S)
h=h.replace('</head>',CSS+'</head>',1)
MP='<div id="miniPlay" class="miniPlay" role="region" aria-label="プレーヤー"><button id="miniPlayBtn" type="button" aria-label="自律演奏をはじめる"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15l13-7.5z"/></svg></button><div class="mpInfo"><b data-i18n-skip>saww audio ecosystem</b><span id="miniPlayText">待機中 · 押すと自律演奏がはじまります</span></div></div>'
h=re.sub(r'<div id="miniPlay" class="miniPlay".*?</div></div>','',h,flags=re.S)
a='<div id="dock" class="dock"';assert h.count(a)==1;h=h.replace(a,MP+a)
JS='''<script id="ae-v117-js">(()=>{const $=i=>document.getElementById(i);const dock=$('dock'),mp=$('miniPlay'),btn=$('miniPlayBtn');if(!dock||!mp)return;
// 鳴っている時は今までの下のバー、止まっている時はミニプレーヤー
const sync=()=>{mp.hidden=!dock.hidden};new MutationObserver(sync).observe(dock,{attributes:true,attributeFilter:['hidden']});sync();
btn.addEventListener('click',()=>{const p=$('play');if(p)p.click()});
// いま見ている場所のタブを光らせる
const links=[...document.querySelectorAll('.jump a[href^="#"]')];const secs=links.map(a=>document.querySelector(a.getAttribute('href'))).filter(Boolean);
if('IntersectionObserver' in window&&secs.length){const vis=new Map();const io=new IntersectionObserver(es=>{es.forEach(e=>vis.set(e.target,e.isIntersecting?e.intersectionRatio:0));let best=null,bv=0;secs.forEach(s=>{const v=vis.get(s)||0;if(v>bv){bv=v;best=s}});links.forEach(a=>{const on=best&&a.getAttribute('href')==='#'+best.id;if(on)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')})},{threshold:[0,.15,.4,.7],rootMargin:'-20% 0px -40% 0px'});secs.forEach(s=>io.observe(s))}
})();</script>'''
h=re.sub(r'<script id="ae-v117-js">.*?</script>','',h,flags=re.S)
h=h.replace('</body>',JS+'</body>',1)
# 英語の文言
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'待機中 · 押すと自律演奏がはじまります':'Standby · tap to start autonomous play','プレーヤー':'Player','自律演奏をはじめる':'Start autonomous play'}
q=lambda x:x.replace('\\','\\\\').replace("'","\\'")
add=[k for k in E if "'"+q(k)+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v1.17\n'+','.join("'"+q(k)+"':'"+q(E[k])+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('nav ok')
