# v1.10（2026-12-06 オーナー）「リールの景色と、枝分かれ、有機、粒子、動き、分析要らない。理由は動きがダサいから」
# 「テンプレートの一番左から始まるようにして、一番左から線、塩の模様、水面の模様にする」
# wire_v105_shapes.py → wire_v106_scene.py の後に流す。何度流しても同じ結果になる。
import re,os
P=os.path.join(os.path.dirname(__file__),'..','index.html');h=open(P,encoding='utf-8').read()
DROP=['shape-scene','life-organic','organic','particles','abstract','spectrum']
# チップと隠しの選択欄の項目を消す（描き方の中身は残す：保存済みのプリセットのため）
for t in DROP:
    h=re.sub(r'<option value="'+re.escape(t)+r'"[^>]*>[^<]*</option>','',h)
    h=re.sub(r'<button type="button" class="tplChip"[^>]*data-tpl="'+re.escape(t)+r'"[^>]*>.*?</button>','',h,flags=re.S)
# wire_v106 を v1.10 以降の index.html に流すと、景色とフラクタルの項目がもう一度入るので、同じ値の項目は最初の1つだけ残す
_seen=set()
def _dedup(m):
    v=m.group(1)
    if v in _seen: return ''
    _seen.add(v); return m.group(0)
a=h.index('<select id="reelStyle"');b=h.index('</select>',a)
h=h[:a]+re.sub(r'<option value="([^"]+)"[^>]*>[^<]*</option>',_dedup,h[a:b])+h[b:]
for t in DROP:
    h=re.sub(r'<option value="'+re.escape(t)+r'"[^>]*>[^<]*</option>','',h)
# 音の形の並び：線・塩の模様・水面の模様・フラクタル
m=re.search(r'(<div class="tplGroup" id="tplShapes"><div class="tplGroupName micro">[^<]*</div><div class="tplRow">)(.*?)(</div></div>)',h,flags=re.S)
chips=dict(re.findall(r'(?s)(?=(<button type="button" class="tplChip"[^>]*data-tpl="(shape-[a-z]+)".*?</button>))',m.group(2))[i][::-1] for i in range(len(re.findall(r'data-tpl="shape-',m.group(2)))))
order=[k for k in ['shape-phase','shape-salt','shape-water','shape-fractal'] if k in chips]
h=h[:m.start(2)]+''.join(chips[k] for k in order)+h[m.end(2):]
# 最初に選ばれているのは一番左の「線」
h=h.replace('<option value="nature" selected>','<option value="nature">')
h=h.replace('<option value="shape-phase">','<option value="shape-phase" selected>')
# 起動時の既定テンプレートも「線」に（2026-12-06 オーナー「リールを作るのプリセットの画面が線になるようにして」）
h=h.replace(" setTemplate('nature');natFonts();"," setTemplate('shape-phase');natFonts();// v1.11 既定は「線」")
MARK='/*<ae-v110-start>*/'
if MARK not in h:
    h=h.replace('</body>','<script>'+MARK+"addEventListener('load',()=>{try{if(typeof setTemplate==='function')setTemplate('shape-phase');const r=document.querySelector('#tplShapes .tplRow');if(r)r.scrollLeft=0;const g=document.querySelector('.tplGroups');if(g)g.scrollLeft=0}catch(e){}});</script></body>",1)
open(P,'w',encoding='utf-8').write(h)
print('trim ok',order,[t for t in DROP if ('data-tpl="'+t+'"') in h])
