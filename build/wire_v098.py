#!/usr/bin/env python3
"""v0.98：実録音の楽器ごとに「鳴る頻度」と「1音の長さ」を変えられる（オーナー 2026-12-03「それぞれの実録音楽器がどれだけの頻度で鳴るのか、持続時間はどれほどか調整できると良い」）。idempotent。
- 頻度：×0.25〜×4（つまみは 2 の累乗で等間隔）。自律演奏の次の音までの間隔を 1/頻度 にする（鳴らす確率は従来どおり音量のつまみ）。
- 長さ：×0.2〜×2.5。1音の長さ（len のある楽器は len、無い楽器は録音の長さ）に掛ける。録音より長くはならない（フェードで終わる）。
- 持続して鳴り続ける層（loop：低音ドローンなど）には出さない。ハープ・ヴィブラフォンは頻度だけ。
- 保存：この端末（localStorage 'saww.instrTune'）と、プリセット・アカウントのライブラリ（tune）。既定（×1）の楽器は書かない。
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
JS=r"""// v0.98 楽器ごとの頻度と長さ（build/wire_v098.py）
var TUNE=(()=>{try{const o=JSON.parse(localStorage.getItem('saww.instrTune')||'{}');return o&&typeof o==='object'?o:{}}catch(e){return {}}})();
const TUNE_R=[.25,4],TUNE_L=[.2,2.5];
function tuneRate(k){const v=TUNE[k]&&TUNE[k].rate;return Number.isFinite(v)?Math.min(TUNE_R[1],Math.max(TUNE_R[0],v)):1}
function tuneLen(k){const v=TUNE[k]&&TUNE[k].len;return Number.isFinite(v)?Math.min(TUNE_L[1],Math.max(TUNE_L[0],v)):1}
function tuneDur(k,d,full){const base=d&&d.len?d.len*R(.8,1.2):full;return Math.max(.08,Math.min(full,base*tuneLen(k)))}
function tuneSave(){for(const k of Object.keys(TUNE)){const o=TUNE[k];if(!o||(tuneRate(k)===1&&tuneLen(k)===1))delete TUNE[k]}try{localStorage.setItem('saww.instrTune',JSON.stringify(TUNE))}catch(e){}}
function tuneGet(){const o={};for(const k of Object.keys(TUNE)){const r=tuneRate(k),l=tuneLen(k);if(r!==1||l!==1)o[k]={rate:+r.toFixed(3),len:+l.toFixed(3)}}return o}
function tuneApply(t){TUNE={};if(t&&typeof t==='object'&&!Array.isArray(t))for(const [k,v] of Object.entries(t)){if(!v||typeof v!=='object'||!(k in REAL_DEF||k==='harp'||k==='vibes'))continue;const r=Number(v.rate),l=Number(v.len);TUNE[k]={rate:Number.isFinite(r)?r:1,len:Number.isFinite(l)?l:1}}tuneSave();for(const row of document.querySelectorAll('.control[data-layer]'))tuneSync(row)}
function tuneSync(row){const k=row.dataset.layer,b=row.querySelector('.tuneBox');if(!b)return;const r=b.querySelector('.tuneRate'),l=b.querySelector('.tuneLen');if(r){r.value=Math.round(Math.log2(tuneRate(k))*10);b.querySelector('.tuneRateV').textContent='×'+(+tuneRate(k).toFixed(2))}if(l){l.value=Math.round(tuneLen(k)*100);b.querySelector('.tuneLenV').textContent='×'+(+tuneLen(k).toFixed(2))}
 const sum=b.querySelector('summary .tuneState');if(sum)sum.textContent=(tuneRate(k)!==1||tuneLen(k)!==1)?' ●':''}
function tuneRow(row,k){if(row.querySelector('.tuneBox'))return;const d=REAL_DEF[k];if(!(d&&d.mode!=='loop')&&k!=='harp'&&k!=='vibes')return;const withLen=!!d;
 const box=document.createElement('details');box.className='tuneBox';
 box.innerHTML='<summary><span>頻度・長さ</span><span class="tuneState" aria-hidden="true"></span></summary>'
  +'<label class="tuneLine"><span>鳴る頻度</span><input class="tuneRate" type="range" min="-20" max="20" step="1" aria-label="鳴る頻度"><output class="tuneRateV" data-i18n-skip></output></label>'
  +(withLen?'<label class="tuneLine"><span>1音の長さ</span><input class="tuneLen" type="range" min="20" max="250" step="5" aria-label="1音の長さ"><output class="tuneLenV" data-i18n-skip></output></label><p class="micro">長さは録音の長さまで（それより長くはならない）。</p>':'')
  +'<button type="button" class="tuneReset">標準に戻す</button>';
 const set=(f,v)=>{TUNE[k]={rate:tuneRate(k),len:tuneLen(k),...(TUNE[k]||{})};TUNE[k][f]=v;tuneSave();tuneSync(row)};
 box.querySelector('.tuneRate').addEventListener('input',e=>set('rate',Math.pow(2,Number(e.target.value)/10)));
 if(withLen)box.querySelector('.tuneLen').addEventListener('input',e=>set('len',Number(e.target.value)/100));
 box.querySelector('.tuneReset').addEventListener('click',()=>{delete TUNE[k];tuneSave();tuneSync(row)});
 row.append(box);tuneSync(row)}
window.__tune={get:tuneGet,apply:tuneApply,row:tuneRow,rate:tuneRate,len:tuneLen,dur:(k,full)=>tuneDur(k,REAL_DEF[k],full)};
"""
if 'function tuneRate(k)' not in h:
    i=h.index('var REAL_DEF={');h=h[:i]+JS+h[i:]
o="scheduled[key]=at+R(a,b)*Math.max(.22,1.55-bd*.45)"
if o in h and o+"/(window.__tune" not in h:h=h.replace(o,"scheduled[key]=at+R(a,b)*Math.max(.22,1.55-bd*.45)/(window.__tune?__tune.rate(key):1)",1)
# 頻度を上げた時は、すでに先に決まっている次の音を、新しい間隔の中へ引き寄せる（変えてすぐ効く）
o="of seq){let guard=0;"
if o in h and '__tune.rate(key):1;if(scheduled[key]' not in h:h=h.replace(o,"of seq){let guard=0;{const rr=window.__tune?__tune.rate(key):1;if(scheduled[key]-t>b*1.6/rr)scheduled[key]=t+R(.15,1)*b/rr}",1)
o="dur=Math.min(b.duration/rate,d.len?d.len*R(.8,1.2):1e9),"
if o in h:h=h.replace(o,"dur=tuneDur(k,d,b.duration/rate),",1)
o="...(window.__pedals?{pedals:__pedals.preset()}:{})}}"
if o in h and 'tune:__tune.get()' not in h:h=h.replace(o,"...(window.__pedals?{pedals:__pedals.preset()}:{}),...(window.__tune&&Object.keys(__tune.get()).length?{tune:__tune.get()}:{})}}",1)
o="if(window.__layerPreset)notes.push(...__layerPreset.apply(layersNext));"
if o in h and '__tune.apply(data.tune)' not in h:h=h.replace(o,o+"if(window.__tune)__tune.apply(data.tune);",1)
o="row.dataset.layer=k;\n  box.append(row)}return box}"
if o in h:h=h.replace(o,"row.dataset.layer=k;if(window.__tune)__tune.row(row,k);\n  box.append(row)}return box}",1)
CSS=('.tuneBox{margin:4px 0 2px;font-size:12px}.tuneBox summary{cursor:pointer;opacity:.75;min-height:44px;display:inline-flex;align-items:center}.tuneBox .tuneState{color:var(--accent,#e6c27a)}'
 '.tuneLine{display:grid;grid-template-columns:5.5em 1fr 3.2em;align-items:center;gap:8px;margin:4px 0}.tuneLine input{width:100%}.tuneLine output{text-align:right;font-variant-numeric:tabular-nums}.tuneReset{min-height:36px;margin-top:4px}')
if '.tuneBox{' not in h:h=h.replace('.pdTop{',CSS+'.pdTop{',1)
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'頻度・長さ':'Frequency & length','鳴る頻度':'How often','1音の長さ':'Note length','長さは録音の長さまで（それより長くはならない）。':'Length is limited to the recording itself (it can’t get longer than that).','標準に戻す':'Reset'}
add=[k for k in E if "'"+k+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v0.98 楽器ごとの頻度と長さ\n'+','.join("'"+k+"':'"+E[k]+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('ok',add)
