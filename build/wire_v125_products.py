# v1.25（2026-12-12 オーナー「DAWW とアキソンビジョンについて…共通するサイトに飛ばしたり…それぞれのページがあってもいい」）
# ページの下、姉妹アプリの帯の後に、公式サイトの DAWW・AXIOM VISION のページへの短い案内。何度流しても同じ結果になる。
import os,re
ROOT=os.path.join(os.path.dirname(__file__),'..');P=os.path.join(ROOT,'index.html');h=open(P,encoding='utf-8').read()
HUB='https://sawwaudio.github.io/';UTM='utm_source=sae_app&amp;utm_medium=referral&amp;utm_campaign=products'
BOX=(f'<nav class="footProducts" id="footProducts" aria-label="DAWW・AXIOM VISION">'
 f'<a href="{HUB}daww/?{UTM}" target="_blank" rel="noopener"><strong data-i18n-skip>DAWW</strong><span>SAE と SSA で作った音を、並べて曲にする</span></a>'
 f'<a href="{HUB}axiom-vision/?{UTM}" target="_blank" rel="noopener"><strong data-i18n-skip>AXIOM VISION</strong><span>鳴らしている音に反応して動く映像アプリ</span></a></nav>')
h=re.sub(r'<nav class="footProducts".*?</nav>','',h,flags=re.S)
a='<div class="footApp" id="footApp">';assert h.count(a)==1;h=h.replace(a,BOX+a)
CSS='<style id="ae-products-css">.footProducts{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;max-width:100%}.footProducts a{display:flex;flex-direction:column;align-items:center;gap:2px;min-height:44px;padding:10px 16px;border:1px solid var(--edge);border-radius:12px;color:var(--ink);text-decoration:none;box-sizing:border-box;max-width:100%}.footProducts strong{font-size:14px;letter-spacing:.04em;color:#e6c27a}.footProducts span{font-size:11.5px;opacity:.8}</style>'
h=re.sub(r'<style id="ae-products-css">.*?</style>','',h,flags=re.S);h=h.replace('</head>',CSS+'</head>',1)
# 日本語以外の画面では、公式サイトの英語のページ（/en/…）へ
JS=("<script id=\"ae-products-js\">(()=>{const f=()=>{let en=false;try{en=!!(window.__i18n&&__i18n.get()!=='ja')}catch(e){}"
 "for(const a of document.querySelectorAll('#footProducts a')){const u=new URL(a.href);u.pathname=u.pathname.replace(/^\\/(en\\/)?/,en?'/en/':'/');a.href=u.href}};"
 "document.addEventListener('saww:lang',()=>setTimeout(f,0));if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',f);else f()})()</script>")
h=re.sub(r'<script id="ae-products-js">.*?</script>','',h,flags=re.S);h=h.replace('</body>',JS+'</body>',1)
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'SAE と SSA で作った音を、並べて曲にする':'Arrange what you make in SAE and SSA into a track','鳴らしている音に反応して動く映像アプリ':'Visuals that move with the sound you play'}
q=lambda x:x.replace('\\','\\\\').replace("'","\\'")
add=[k for k in E if "'"+q(k)+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v1.25\n'+','.join("'"+q(k)+"':'"+q(E[k])+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('products ok')
