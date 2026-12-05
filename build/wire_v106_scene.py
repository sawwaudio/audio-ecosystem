#!/usr/bin/env python3
"""v1.06 リールのテンプレート「景色に重ねる」（shape-scene）。何度当てても同じ結果。先に wire_v105_shapes.py を当てる（src_shapes.js を入れる）。
- 「音の形」の組の先頭に「景色」のチップ、#reelStyle の選択肢、TEMPLATES。
- 内蔵の景色（assets/app/scenes/scenes.json：[{src, credit}]）を SHP_SCENES に入れる。
- 英語（EXACT）。"""
import os,json
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
CHIP='<button type="button" class="tplChip" data-tpl="shape-scene" aria-pressed="false"><span class="tplThumb t-shape-scene" aria-hidden="true"></span><span class="tplName">景色</span></button><button type="button" class="tplChip" data-tpl="shape-fractal" aria-pressed="false"><span class="tplThumb t-shape-fractal" aria-hidden="true"></span><span class="tplName">フラクタル</span></button>'
if CHIP not in h:
    k='<div class="tplGroup" id="tplShapes"><div class="tplGroupName micro">音の形</div><div class="tplRow">';assert h.count(k)==1;h=h.replace(k,k+CHIP,1)
OPT='<option value="shape-scene">音の形・景色</option><option value="shape-fractal">音の形・フラクタル</option>'
if OPT not in h:
    k='<option value="shape-phase">';assert h.count(k)==1;h=h.replace(k,OPT+k,1)
T="'shape-scene':['shape-scene',null],'shape-fractal':['shape-fractal',null],"
if T not in h:
    k='const TEMPLATES={';assert h.count(k)==1;h=h.replace(k,k+T,1)
CSS='.t-shape-scene{background:#2a2418 url(assets/app/shape-scene.webp) center/cover}.t-shape-fractal{background:#101820 url(assets/app/shape-fractal.webp) center/cover}'
if CSS not in h:
    k='<style id="ae-shape-css">';assert h.count(k)==1;h=h.replace(k,k+CSS,1)
EXP='window.__reelImg={bg:()=>bgImage(),subj:id=>subjectPhoto(id),canvasImage:u=>canvasImage(u),cover:(c,i,x,y,w,h,z)=>cover(c,i,x,y,w,h,z)};'
if EXP not in h:
    k='function subjectPhoto(id){';i=h.index(k);assert h.count(k)==1;h=h[:i]+EXP+h[i:]
sj=os.path.join(ROOT,'assets/app/scenes/scenes.json')
sc=json.load(open(sj,encoding='utf-8')) if os.path.exists(sj) else []
import re
h=re.sub(r'const SHP_SCENES=\[[^\n]*?\];//',lambda m:'const SHP_SCENES='+json.dumps([{'src':x['src'],'credit':x['credit']} for x in sc],ensure_ascii=False)+';//',h,count=1)
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'景色':'Scene','音の形・景色':'Shape of sound · scene','フラクタル':'Fractal','音の形・フラクタル':'Shape of sound · fractal'}
q=lambda x:x.replace('\\','\\\\').replace("'","\\'")
add=[k for k in E if "'"+q(k)+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v1.06\n'+','.join("'"+q(k)+"':'"+q(E[k])+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('scene ok',len(sc))
