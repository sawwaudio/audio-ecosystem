#!/usr/bin/env python3
"""v0.99（1）：楽器の「頻度・長さ」を、行の中の欄から「i」の詳細シートへ移す（オーナー 2026-12-03「頻度、長さデカすぎる。自然音と同様にインフォメーションのiから詳細に飛ばして頻度、長さ調整できるようにする」）。idempotent。
- 行には小さな i だけ（自然音の i と同じ丸）。押すと「楽器の詳細」シート：試しに鳴らす・音量・鳴る頻度・1音の長さ・標準に戻す・録音の情報（本数・音域・取得元・ライセンス・録音者）。
- 頻度・長さの中身（TUNE・保存・プリセット）は v0.98 のまま。
"""
import os,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
a=h.index('function tuneSync(row){');b=h.index('window.__tune={',a)
NEW=r"""// v0.99：行には i だけ。頻度・長さは「楽器の詳細」シートで（自然音の i と同じ使い方）
function tuneSync(row){const k=row.dataset.layer,i=row.querySelector('.instrInfo');if(i)i.classList.toggle('tuned',tuneRate(k)!==1||tuneLen(k)!==1)}
const fmtX=v=>'×'+(+v.toFixed(2));
let isKey=null;
function instrSheet(){let d=document.getElementById('instrSheet');if(d)return d;d=document.createElement('dialog');d.id='instrSheet';d.setAttribute('aria-labelledby','isName');
 d.innerHTML='<div class="sheetTop"><button type="button" class="sheetClose" id="isClose" aria-label="閉じる">×</button></div><h3 id="isName"></h3><p class="micro" id="isSub"></p>'
  +'<div class="buttons"><button type="button" id="isPlay">▶ 試しに鳴らす</button></div><p class="micro" id="isPlayNote" role="status"></p>'
  +'<div class="control"><div><label for="isVol">音量</label><input id="isVol" type="range" min="0" max="100" step="1"></div><output class="value" id="isVolV"></output></div>'
  +'<div class="control" id="isRateRow"><div><label for="isRate">鳴る頻度</label><input id="isRate" type="range" min="-20" max="20" step="1"></div><output class="value" id="isRateV" data-i18n-skip></output></div>'
  +'<div class="control" id="isLenRow"><div><label for="isLen">1音の長さ</label><input id="isLen" type="range" min="20" max="250" step="5"></div><output class="value" id="isLenV" data-i18n-skip></output></div>'
  +'<p class="micro" id="isLenNote">長さは録音の長さまで（それより長くはならない）。</p><div class="buttons"><button type="button" id="isReset">標準に戻す</button></div><dl class="sheetInfo" id="isInfo" data-i18n-skip></dl>';
 document.body.append(d);const close=()=>{if(d.open&&d.close)d.close();else d.removeAttribute('open');const b=isKey&&document.querySelector('.control[data-layer="'+isKey+'"] .instrInfo');isKey=null;if(b)b.focus()};
 d.querySelector('#isClose').addEventListener('click',close);d.addEventListener('cancel',e=>{e.preventDefault();close()});d.addEventListener('click',e=>{if(e.target===d)close()});
 const set=(f,v)=>{const k=isKey;if(!k)return;TUNE[k]={rate:tuneRate(k),len:tuneLen(k),...(TUNE[k]||{})};TUNE[k][f]=v;tuneSave();renderInstrSheet();const row=document.querySelector('.control[data-layer="'+k+'"]');if(row)tuneSync(row)};
 d.querySelector('#isRate').addEventListener('input',e=>set('rate',Math.pow(2,Number(e.target.value)/10)));
 d.querySelector('#isLen').addEventListener('input',e=>set('len',Number(e.target.value)/100));
 d.querySelector('#isReset').addEventListener('click',()=>{const k=isKey;if(!k)return;delete TUNE[k];tuneSave();renderInstrSheet();const row=document.querySelector('.control[data-layer="'+k+'"]');if(row)tuneSync(row)});
 d.querySelector('#isVol').addEventListener('input',e=>{const el=document.getElementById('param-'+isKey);if(el){el.value=e.target.value;el.dispatchEvent(new Event('input'))}renderInstrSheet()});
 d.querySelector('#isPlay').addEventListener('click',()=>{const k=isKey,n=d.querySelector('#isPlayNote');n.textContent='';if(!ctx||!playing){n.textContent=(typeof L==='function'?L('再生を始めると鳴らせます。','Start playback to try it.'):'再生を始めると鳴らせます。');return}if(!p[k]){n.textContent=(typeof L==='function'?L('音量を上げると鳴ります。','Raise the volume to hear it.'):'音量を上げると鳴ります。');return}if(!realLayerHit(k,ctx.currentTime+.05))n.textContent=(typeof L==='function'?L('いまは鳴らせません（プランや権利の設定をご確認ください）。','It can’t play right now (check your plan or rights settings).'):'いまは鳴らせません。')});
 return d}
function renderInstrSheet(){const d=document.getElementById('instrSheet'),k=isKey;if(!d||!k)return;const lab=document.querySelector('label[for="param-'+k+'"]');const def=REAL_DEF[k],withLen=!!def;
 d.querySelector('#isName').textContent=lab&&lab.firstChild?lab.firstChild.textContent.trim():k;const ss=typeof realSamples==='function'?realSamples(k):[];
 const LL=(j,e)=>typeof L==='function'?L(j,e):j;const mode=def?{event:LL('ときどき1音（いまの和音の根音）','An occasional note (root of the current chord)'),melody:LL('和音の音で短い旋律','Short phrases from the current chord'),hit:LL('ときどき打つ','Occasional hits')}[def.mode]||'':LL('和音の音で旋律','Melody from the current chord');d.querySelector('#isSub').textContent=mode;
 const vol=document.getElementById('param-'+k);d.querySelector('#isVol').value=vol?vol.value:0;d.querySelector('#isVolV').textContent=(vol?vol.value:0);
 d.querySelector('#isRate').value=Math.round(Math.log2(tuneRate(k))*10);d.querySelector('#isRateV').textContent=fmtX(tuneRate(k));
 d.querySelector('#isLenRow').hidden=!withLen;d.querySelector('#isLenNote').hidden=!withLen;d.querySelector('#isLen').value=Math.round(tuneLen(k)*100);d.querySelector('#isLenV').textContent=fmtX(tuneLen(k));
 const dl=d.querySelector('#isInfo');dl.textContent='';const row=(a,v,href)=>{if(v==null||v==='')return;const dt=document.createElement('dt');dt.textContent=a;const dd=document.createElement('dd');if(href){const x=document.createElement('a');x.href=href;x.target='_blank';x.rel='noopener';x.textContent=v;dd.append(x)}else dd.textContent=v;dl.append(dt,dd)};
 if(ss.length){const ms=ss.filter(x=>x.pitched!==false).map(x=>x.midi),nm=m=>['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][Math.round(m)%12]+(Math.floor(Math.round(m)/12)-1);
  row('録音 / Samples',ss.length+' 本');if(ms.length)row('音域 / Range',nm(Math.min(...ms))+' – '+nm(Math.max(...ms)));const s0=ss[0];
  row('取得元 / Source',s0.sourceURL||s0.url||'',s0.sourceURL||s0.url||null);row('ライセンス / License',[...new Set(ss.map(x=>x.license))].join(' · '),s0.licenseURL||null);row('録音者 / Recordist',[...new Set(ss.map(x=>x.recordist).filter(Boolean))].join(' · '));row('加工 / Changes',s0.changes||'')}}
function openInstrSheet(k){const d=instrSheet();isKey=k;d.querySelector('#isPlayNote').textContent='';renderInstrSheet();if(d.showModal&&!d.open)d.showModal();else d.setAttribute('open','');setTimeout(()=>d.querySelector('#isPlay').focus(),30)}
function tuneRow(row,k){if(row.querySelector('.instrInfo'))return;const d=REAL_DEF[k];if(!(d&&d.mode!=='loop')&&k!=='harp'&&k!=='vibes')return;
 const b=document.createElement('button');b.type='button';b.className='instrInfo';b.setAttribute('aria-label','詳細（頻度・長さ）');b.innerHTML='<span aria-hidden="true">i</span>';b.addEventListener('click',()=>openInstrSheet(k));
 const lab=row.querySelector('label');if(lab&&lab.parentElement)lab.parentElement.classList.add('withInstrInfo');(lab&&lab.parentElement||row).append(b);tuneSync(row)}
function tuneApplyUI(){for(const row of document.querySelectorAll('.control[data-layer]'))tuneSync(row);renderInstrSheet()}
"""
h=h[:a]+NEW+h[b:]
h=h.replace("tuneSave();for(const row of document.querySelectorAll('.control[data-layer]'))tuneSync(row)}","tuneSave();tuneApplyUI()}")
h=h.replace("window.__tune={get:tuneGet,apply:tuneApply,row:tuneRow,","window.__tune={open:openInstrSheet,get:tuneGet,apply:tuneApply,row:tuneRow,")
# CSS：v0.98 の欄の CSS を、i の丸とシートに置き換える
h=re.sub(r"\.tuneBox\{.*?\.tuneReset\{min-height:36px;margin-top:4px\}",
 ".instrInfo{width:30px;height:30px;min-height:30px;min-width:30px;border-radius:50%;padding:0;margin-left:8px;font:italic 700 13px Georgia,serif;vertical-align:middle;background:rgba(20,26,22,.6);border:1px solid rgba(255,255,255,.3);color:#fff;flex:0 0 auto}"
 ".instrInfo.tuned{border-color:var(--accent,#e6c27a);color:var(--accent,#e6c27a);box-shadow:0 0 0 2px rgba(230,194,122,.18)}"
 "#instrSheet{max-width:min(520px,calc(100vw - 24px));width:100%;max-height:calc(100vh - 40px);border:1px solid var(--edge);border-radius:16px;background:#18201c;color:var(--ink);padding:12px 14px 18px}#instrSheet::backdrop{background:rgba(0,0,0,.6)}#instrSheet h3{margin:0 0 2px}",h,count=1,flags=re.S)
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'▶ 試しに鳴らす':'▶ Try it','再生を始めると鳴らせます。':'Start playback to try it.','音量を上げると鳴ります。':'Raise the volume to hear it.','いまは鳴らせません（プランや権利の設定をご確認ください）。':'It can’t play right now (check your plan or rights settings).',
 'ときどき1音（いまの和音の根音）':'An occasional note (root of the current chord)','和音の音で短い旋律':'Short phrases from the current chord','ときどき打つ':'Occasional hits','和音の音で旋律':'Melody from the current chord','詳細（頻度・長さ）':'Details (frequency & length)'}
add=[k for k in E if "'"+k+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v0.99 楽器の詳細シート\n'+','.join("'"+k+"':'"+E[k]+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('ok',len(add))
