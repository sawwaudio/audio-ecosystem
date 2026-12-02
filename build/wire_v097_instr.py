#!/usr/bin/env python3
"""v0.97：生音の楽器の第2弾（10）と低音（トロンボーン）を、楽器の層に登録する（v0.96 の wire_v096.py と同じ形）（idempotent。index.html を書き換える）。
- groups：低音は「持続音・低音」、旋律の楽器は「音程のある楽器」、大太鼓は「打撃・脈動」に足す（既定は 0＝鳴らさない）。
- REAL_DEF：鳴らし方。弓・管の持続音は len（秒）で長さを抑え、旋律は range（midi）とフレーズの音数。低音の持続は event（いまの和音の根音へ）。
- 鳴る間隔（seq）、古いプリセットの互換（無い時は 0 を入れる一覧）、英語の名前（EXACT）。
"""
import re,sys,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
LOW=[('trombone','トロンボーン（実録音）','Trombone (real recording)')]
MUS=[('viola','ヴィオラ（弓・実録音）','Viola (bowed, real recording)'),('trumpet','トランペット（実録音）','Trumpet (real recording)'),('grandPiano','グランドピアノ（実録音）','Grand piano (real recording)'),
 ('harpsichord','チェンバロ（実録音）','Harpsichord (real recording)'),('xylophone','シロフォン（実録音）','Xylophone (real recording)'),('wineGlass','ワイングラス（こすって鳴らす・実録音）','Wine glass (rubbed, real recording)'),
 ('folkHarp','フォークハープ（実録音）','Folk harp (real recording)'),('altoRecorder','アルトリコーダー（実録音）','Alto recorder (real recording)'),('vibesBowed','ヴィブラフォン（弓・実録音）','Vibraphone (bowed, real recording)'),
 ('mbiraLow','低いムビラ（ジンバブエ・実録音）','Low mbira (Zimbabwe, real recording)')]
RHY=[]
ALL=LOW+MUS+RHY;KEYS=[k for k,_,_ in ALL]
def addg(grp,items,after_key):
    global h
    for k,ja,en in items:
        if f'["{k}", ' in h:continue
        a=h.index('const groups=');i=h.index(f'"{grp}": [',a);j=h.index(f'["{after_key}", ',i);e=h.index(']',j)+1
        h=h[:e]+f', ["{k}", "{ja}", 0]'+h[e:];after_key=k
addg('low',LOW,'bassRecorder');addg('music',MUS,'ocarina')
DEF=("// v0.97 生音の楽器の第2弾（build/import_v097.py：VSCO-2-CE・VCSL、CC0）\n"
 " trombone:{mode:'event',base:.22,len:5},viola:{mode:'melody',base:.2,range:[55,79],phrase:2,len:4.5},trumpet:{mode:'melody',base:.15,range:[58,82],phrase:1,len:3.5},\n"
 " grandPiano:{mode:'melody',base:.3,range:[48,88],phrase:3},harpsichord:{mode:'melody',base:.24,range:[53,84],phrase:4},xylophone:{mode:'melody',base:.2,range:[79,100],phrase:3},\n"
 " wineGlass:{mode:'melody',base:.2,range:[62,76],phrase:1,len:6},folkHarp:{mode:'melody',base:.32,range:[48,84],phrase:4},altoRecorder:{mode:'melody',base:.2,range:[65,84],phrase:2,len:3.5},\n"
 " vibesBowed:{mode:'melody',base:.2,range:[57,88],phrase:1,len:6},mbiraLow:{mode:'melody',base:.34,range:[43,72],phrase:3},\n")
if 'trombone:{mode:' not in h:
    a=h.index("var REAL_DEF={");k=h.index(" contrabass:{mode:'event'",a);h=h[:k]+DEF+h[k:]
# 長さの上限（len）
old="const d=REAL_DEF[k],{out,nodes}=realOut(k,pan),src=ctx.createBufferSource(),env=G(0),dur=b.duration/rate,"
if old in h:h=h.replace(old,"const d=REAL_DEF[k],{out,nodes}=realOut(k,pan),src=ctx.createBufferSource(),env=G(0),dur=Math.min(b.duration/rate,d.len?d.len*R(.8,1.2):1e9),")
# 鳴る間隔 [k,最短,最長 秒]
SEQ=",['trombone',16,40],['viola',10,26],['trumpet',12,30],['grandPiano',6,17],['harpsichord',6,16],['xylophone',8,20],['wineGlass',14,34],['folkHarp',6,16],['altoRecorder',9,24],['vibesBowed',12,30],['mbiraLow',6,16]"
if "['trombone'," not in h:
    a=h.index("const seq=[[");e=h.index("]];",a)+1;h=h[:e]+SEQ+h[e:]
# 古いプリセットの互換
for old in ["'bassDrum'].includes(k)","'bassDrum'])if("]:
    new=old.replace("'bassDrum']","'bassDrum',"+",".join("'"+k+"'" for k in KEYS)+"]")
    if old in h:h=h.replace(old,new)
# 英語
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:];add=[]
import re as _re
for k,ja,en in ALL:
    if "'"+ja+"':" not in seg:add.append("'"+ja+"':'"+en+"'")
    # 欄の名前は「（実録音）」「・実録音」を外して出すので、短い形の英語も入れる
    sj=ja.replace('（実録音）','').replace('・実録音','');se=_re.sub(r' \(real recording\)$','',en).replace(', real recording)',')')
    if sj!=ja and "'"+sj+"':" not in seg and "'"+sj+"':'"+se+"'" not in add:add.append("'"+sj+"':'"+se+"'")
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v0.97 生音の楽器の第2弾\n'+','.join(add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('wired',len(KEYS),'i18n',len(add))
