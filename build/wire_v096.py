#!/usr/bin/env python3
"""v0.96：生音の楽器（9）と低音（8）を、楽器の層に登録する（idempotent。index.html を書き換える）。
- groups：低音は「持続音・低音」、旋律の楽器は「音程のある楽器」、大太鼓は「打撃・脈動」に足す（既定は 0＝鳴らさない）。
- REAL_DEF：鳴らし方。弓・管の持続音は len（秒）で長さを抑え、旋律は range（midi）とフレーズの音数。低音の持続は event（いまの和音の根音へ）。
- 鳴る間隔（seq）、古いプリセットの互換（無い時は 0 を入れる一覧）、英語の名前（EXACT）。
"""
import re,sys,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
LOW=[('contrabass','コントラバス（弓・実録音）','Double bass (bowed, real recording)'),('contrabassPizz','コントラバスのピチカート（実録音）','Double bass pizzicato (real recording)'),
 ('cello','チェロ（弓・実録音）','Cello (bowed, real recording)'),('celloPizz','チェロのピチカート（実録音）','Cello pizzicato (real recording)'),('tuba','チューバ（実録音）','Tuba (real recording)'),
 ('bassoon','ファゴット（実録音）','Bassoon (real recording)'),('bassRecorder','バスリコーダー（実録音）','Bass recorder (real recording)')]
MUS=[('violin','ヴァイオリン（弓・実録音）','Violin (bowed, real recording)'),('violinPizz','ヴァイオリンのピチカート（実録音）','Violin pizzicato (real recording)'),('flute','フルート（実録音）','Flute (real recording)'),
 ('clarinet','クラリネット（実録音）','Clarinet (real recording)'),('oboe','オーボエ（実録音）','Oboe (real recording)'),('horn','ホルン（実録音）','French horn (real recording)'),
 ('uprightPiano','アップライトピアノ（実録音）','Upright piano (real recording)'),('handChimes','ハンドチャイム（実録音）','Hand chimes (real recording)'),('ocarina','オカリナ（実録音）','Ocarina (real recording)')]
RHY=[('bassDrum','大太鼓（実録音）','Bass drum (real recording)')]
ALL=LOW+MUS+RHY;KEYS=[k for k,_,_ in ALL]
def addg(grp,items,after_key):
    global h
    for k,ja,en in items:
        if f'["{k}", ' in h:continue
        a=h.index('const groups=');i=h.index(f'"{grp}": [',a);j=h.index(f'["{after_key}", ',i);e=h.index(']',j)+1
        h=h[:e]+f', ["{k}", "{ja}", 0]'+h[e:];after_key=k
addg('low',LOW,'didgePhrase');addg('music',MUS,'bowedPsaltery');addg('rhythm',RHY,'handBells')
DEF=("// v0.96 生音の楽器と低音（build/import_v096.py：VSCO-2-CE・VCSL、CC0）。len は1音の長さの上限（秒。弓・管の長い持続音を短く切ってフェードする）\n"
 " contrabass:{mode:'event',base:.3,len:7},cello:{mode:'event',base:.26,len:6},tuba:{mode:'event',base:.26,len:6},bassoon:{mode:'event',base:.26,len:5},bassRecorder:{mode:'event',base:.24,len:5},\n"
 " contrabassPizz:{mode:'melody',base:.42,range:[28,45],phrase:3},celloPizz:{mode:'melody',base:.38,range:[36,55],phrase:3},bassDrum:{mode:'hit',base:.3},\n"
 " violin:{mode:'melody',base:.2,range:[55,86],phrase:2,len:4.5},violinPizz:{mode:'melody',base:.34,range:[57,88],phrase:4},flute:{mode:'melody',base:.2,range:[72,93],phrase:2,len:4},\n"
 " clarinet:{mode:'melody',base:.2,range:[60,86],phrase:2,len:4},oboe:{mode:'melody',base:.18,range:[70,89],phrase:2,len:3.5},horn:{mode:'melody',base:.2,range:[43,62],phrase:1,len:5},\n"
 " uprightPiano:{mode:'melody',base:.3,range:[55,86],phrase:3},handChimes:{mode:'melody',base:.22,range:[72,92],phrase:2},ocarina:{mode:'melody',base:.2,range:[67,84],phrase:2,len:3.5},\n")
if 'contrabass:{mode:' not in h:
    a=h.index("var REAL_DEF={");k=h.index(" bowedPsaltery:{mode:'melody'",a);h=h[:k]+DEF+h[k:]
# 長さの上限（len）
old="const d=REAL_DEF[k],{out,nodes}=realOut(k,pan),src=ctx.createBufferSource(),env=G(0),dur=b.duration/rate,"
if old in h:h=h.replace(old,"const d=REAL_DEF[k],{out,nodes}=realOut(k,pan),src=ctx.createBufferSource(),env=G(0),dur=Math.min(b.duration/rate,d.len?d.len*R(.8,1.2):1e9),")
# 鳴る間隔 [k,最短,最長 秒]
SEQ=",['contrabass',16,40],['cello',14,36],['tuba',16,42],['bassoon',14,36],['bassRecorder',14,36],['contrabassPizz',6,16],['celloPizz',6,16],['bassDrum',9,26],['violin',10,26],['violinPizz',6,16],['flute',9,24],['clarinet',9,24],['oboe',10,26],['horn',12,30],['uprightPiano',6,17],['handChimes',9,24],['ocarina',9,24]"
if "['contrabass'," not in h:
    a=h.index("const seq=[[");e=h.index("]];",a)+1;h=h[:e]+SEQ+h[e:]
# 古いプリセットの互換
for old in ["'bowedPsaltery','handBells'].includes(k)","'bowedPsaltery','handBells'])if("]:
    new=old.replace("'handBells']","'handBells',"+",".join("'"+k+"'" for k in KEYS)+"]")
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
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v0.96 生音の楽器と低音\n'+','.join(add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('wired',len(KEYS),'i18n',len(add))
