# v1.18（2026-12-12）sound archeology の「すぐ鳴る名曲」にならって、「音を選ぶ」の一番上に「すぐ鳴る組み合わせ」のカードを横に並べる。
# 押すと、その組み合わせ（シーン設定）を適用して、止まっていれば自律演奏を始める。上の「毎日アップデート」の行は小さく。
# wire_v117_nav の後に流す。何度流しても同じ結果になる。
import os,re
ROOT=os.path.join(os.path.dirname(__file__),'..');P=os.path.join(ROOT,'index.html');h=open(P,encoding='utf-8').read()
CARDS=[('japan','日本の生き物','ウグイス・カエル・蝉'),('birds','鳥のいる風景','鳥のさえずりを中心に'),('summer','夏の蝉','蝉の声の午後'),('autumn','秋の虫','夜の虫の声'),('allInsects','虫をたっぷり','虫の声をたくさん重ねる'),('water','岩場・引き潮','水辺の実録音')]
cards=''.join(f'<button type="button" class="qsCard" data-scene="{k}" style="--qa:var(--qa{i%3})"><b>{n}</b><span>{d}</span></button>' for i,(k,n,d) in enumerate(CARDS))
BLK=f'<div class="quickStart" id="quickStart"><div class="qsHead">すぐ鳴る組み合わせ</div><div class="qsRow">{cards}</div></div>'
h=re.sub(r'<div class="quickStart" id="quickStart">.*?</div></div>','',h,flags=re.S)
a='<div class="tileBar">';assert h.count(a)==1;h=h.replace(a,BLK+a)
CSS=('<style id="ae-v118-quick">'
 ':root{--qa0:#e6c27a;--qa1:#9fd3b8;--qa2:#d8a0c0}'
 '.quickStart{margin:4px 0 14px}'
 '.qsHead{font-size:12.5px;font-weight:700;color:var(--ink);margin:0 0 8px}'
 '.qsRow{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x proximity;scrollbar-width:none;margin:0 -14px;padding:0 14px 4px}.qsRow::-webkit-scrollbar{display:none}'
 '.qsCard{flex:0 0 auto;min-width:132px;max-width:170px;min-height:72px;display:flex;flex-direction:column;align-items:flex-start;justify-content:center;gap:4px;padding:12px 14px;border-radius:14px;border:1px solid #2f3c35;background:linear-gradient(160deg,#222d27,#18201c);color:var(--ink);text-align:left;cursor:pointer;scroll-snap-align:start;box-shadow:inset 3px 0 0 var(--qa)}'
 '.qsCard b{font-size:14px;font-weight:700;line-height:1.3}'
 '.qsCard span{font-size:11.5px;color:#a9b3aa;line-height:1.4}'
 '.qsCard:hover{border-color:#4a5c51}'
 '.qsCard[aria-pressed="true"]{border-color:var(--qa);background:linear-gradient(160deg,#2c3a32,#1c251f)}'
 '.dailyUpdateNotice{margin:.2rem 0 .5rem!important;font-size:11.5px!important;color:#8f9a91!important}'
 '</style>')
h=re.sub(r'<style id="ae-v118-quick">.*?</style>','',h,flags=re.S);h=h.replace('</head>',CSS+'</head>',1)
JS='''<script id="ae-v118-js">(()=>{const $=i=>document.getElementById(i);const cards=[...document.querySelectorAll('.qsCard')];
cards.forEach(c=>c.addEventListener('click',async()=>{const sel=$('sceneSelect'),ap=$('applyScene');if(!sel||!ap)return;sel.value=c.dataset.scene;sel.dispatchEvent(new Event('change',{bubbles:true}));ap.click();cards.forEach(x=>x.setAttribute('aria-pressed',x===c?'true':'false'));
 await new Promise(r=>setTimeout(r,450));const p=$('play');if(p&&p.getAttribute('aria-pressed')!=='true')p.click()}));
cards.forEach(x=>x.setAttribute('aria-pressed','false'));})();</script>'''
h=re.sub(r'<script id="ae-v118-js">.*?</script>','',h,flags=re.S);h=h.replace('</body>',JS+'</body>',1)
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'すぐ鳴る組み合わせ':'Play right away','ウグイス・カエル・蝉':'Bush warbler, frogs, cicadas','鳥のさえずりを中心に':'Mostly birdsong','蝉の声の午後':'An afternoon of cicadas','夜の虫の声':'Insects at night','虫の声をたくさん重ねる':'Many insects layered','水辺の実録音':'Real recordings by the water'}
q=lambda x:x.replace('\\\\','\\\\\\\\').replace("'","\\\\'")
add=[k for k in E if "'"+k+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v1.18\n'+','.join("'"+k+"':'"+E[k]+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('quick ok')
