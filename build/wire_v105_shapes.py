#!/usr/bin/env python3
"""v1.05 リールのテンプレート「音の形」（オーナー 2026-12-05）。idempotent。
- build/src_shapes.js を index.html の /*<ae-shapes>*/ に入れる（function reelDraw の直前。REEL_STYLES・VX_STYLES の定義より後）。
- reelDrawVisual の先頭で shpDraw に渡す。
- テンプレートの欄の先頭に「音の形」の組（線・塩の模様・水面の模様）を足す。#reelStyle の選択肢にも足す。
- 英語（ae-i18n の EXACT）。リール動画の書き出しは全プランなので、音の形も無料。
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read();js=open(os.path.join(ROOT,'build/src_shapes.js'),encoding='utf-8').read().strip()
if '/*<ae-shapes>*/' in h:
    a=h.index('/*<ae-shapes>*/');b=h.index('/*</ae-shapes>*/')+len('/*</ae-shapes>*/');h=h[:a]+js+h[b:]
else:
    k='function reelDraw(){';assert h.count(k)==1;h=h.replace(k,js+'\n'+k,1)
o='function reelDrawVisual(c,style){const v=vxState(performance.now()),E=v.sm,t=v.t;'
if o+'if(shpDraw(c,style,v))return;' not in h:
    assert h.count(o)==1;h=h.replace(o,o+'if(shpDraw(c,style,v))return;',1)
CH='<div class="tplGroup" id="tplShapes"><div class="tplGroupName micro">音の形</div><div class="tplRow"><button type="button" class="tplChip" data-tpl="shape-phase" aria-pressed="false"><span class="tplThumb t-shape-phase" aria-hidden="true"></span><span class="tplName">線</span></button><button type="button" class="tplChip" data-tpl="shape-salt" aria-pressed="false"><span class="tplThumb t-shape-salt" aria-hidden="true"></span><span class="tplName">塩の模様</span></button><button type="button" class="tplChip" data-tpl="shape-water" aria-pressed="false"><span class="tplThumb t-shape-water" aria-hidden="true"></span><span class="tplName">水面の模様</span></button></div></div>'
if 'id="tplShapes"' in h:
    a=h.index('<div class="tplGroup" id="tplShapes">');b=h.index('</div></div>',h.index('tplRow',a))+12;h=h[:a]+CH+h[b:]
else:
    k='<div class="tplGroups" role="group" aria-label="リールのテンプレート">';assert h.count(k)==1;h=h.replace(k,k+CH,1)
OPT='<option value="shape-phase">音の形・線</option><option value="shape-salt">音の形・塩の模様</option><option value="shape-water">音の形・水面の模様</option>'
h=h.replace(OPT,'')
a=h.index('<select id="reelStyle"');b=h.index('</select>',a);h=h[:b]+OPT+h[b:]
T="'shape-phase':['shape-phase',null],'shape-salt':['shape-salt',null],'shape-water':['shape-water',null],"
if "'shape-phase':['shape-phase'" not in h:
    k='const TEMPLATES={';assert h.count(k)==1;h=h.replace(k,k+T,1)
CSS='<style id="ae-shape-css">.t-shape-phase{background:#000 url(assets/app/shape-phase.webp) center/cover}.t-shape-salt{background:#1a1c20 url(assets/app/shape-salt.webp) center/cover}.t-shape-water{background:#020814 url(assets/app/shape-water.webp) center/cover}</style>'
if '<style id="ae-shape-css">' in h:
    a=h.index('<style id="ae-shape-css">');b=h.index('</style>',a)+8;h=h[:a]+CSS+h[b:]
else:h=h.replace('</head>',CSS+'\n</head>',1)
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'音の形':'Shape of sound','線':'Line','塩の模様':'Salt pattern','水面の模様':'Water pattern','音の形・線':'Shape of sound · line','音の形・塩の模様':'Shape of sound · salt','音の形・水面の模様':'Shape of sound · water'}
q=lambda x:x.replace('\\','\\\\').replace("'","\\'")
add=[k for k in E if "'"+q(k)+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v1.05\n'+','.join("'"+q(k)+"':'"+q(E[k])+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('shapes ok')
