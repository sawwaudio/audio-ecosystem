#!/usr/bin/env python3
"""v1.04 プランの線引き（オーナー 2026-12-04）とロゴの直し。idempotent。
- ペダル：無料＝マルチリバーブ・マルチコーラス、SEMI-PRO＝＋デジタルディレイ・フェイザー・トレモロ、PRO＝すべて（src_pedals.js）。
- DAW：PRO（src_daw.js）。書き出し：音声ファイル・プリセット・DAW は PRO、リール動画は全プラン（11/20 の決定のまま）。
- 年末の全機能無料開放（〜2026-12-31）は、音声ファイルの書き出しを除いて、そのまま（オーナーの答え「音声書き出しは課金しないと出来ないようにする」）。
- プランの説明（ae-tiers）と SEMI-PRO の規約の文面（SEMI_INCLUDES）を合わせる。
- ロック画面・再生中の表示：Media Session に角まで背景のある正方形の画像（assets/app/artwork-*.png）を渡す。OS が角を丸めるので、角が白く欠けない。
"""
import os,json
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
# プランが変わったらペダルを鳴らし直す
o="function setPlan(plan,d){ENTITLEMENT.plan=plan;ENTITLEMENT.exp=d?d.exp:0;ENTITLEMENT.pe=d?d.pe:0;applyInstrTier();applyProLocks();renderAccount()}"
n="function setPlan(plan,d){ENTITLEMENT.plan=plan;ENTITLEMENT.exp=d?d.exp:0;ENTITLEMENT.pe=d?d.pe:0;applyInstrTier();applyProLocks();renderAccount();try{window.__pedals&&__pedals.tierRefresh&&__pedals.tierRefresh()}catch(e){}}"
if o in h:h=h.replace(o,n,1)
assert n in h
# プランの説明
a=h.index('id="ae-tiers"');a=h.index('>',a)+1;b=h.index('</script>',a);t=json.loads(h[a:b])
for p in t['plans']:
    if p['id']=='free':
        p['note_ja']=p['live_ja']='アカウントなしで使えます。ペダルはマルチリバーブとマルチコーラス。リール動画の書き出しもできます（DAW と音声ファイルの書き出しは PRO）。'
        p['note_en']=p['live_en']='No account needed. Pedals: Multi reverb and Multi chorus. Includes reel video export (the DAW and audio file export need PRO).'
    if p['id']=='semi':
        p['note_ja']='すべての音源とミキサー・FX・トラック、ペダル5種（マルチリバーブ・マルチコーラス・デジタルディレイ・フェイザー・トレモロ）、リール動画の書き出し。サンプラー・DAW・ほかのペダル・音声ファイルの書き出し（WAV・AIFF）は含みません。'
        p['note_en']='Every recording, the mixer, FX and tracks, five pedals (Multi reverb, Multi chorus, Digital delay, Phaser, Tremolo) and reel video export. No sampler, DAW, other pedals or audio file export (WAV, AIFF).'
h=h[:a]+json.dumps(t,ensure_ascii=False)+h[b:]
o="const SEMI_INCLUDES='すべての生き物の声・環境音・すべての楽器・ミキサー・FX・トラック。サンプラーと、音声ファイルの書き出し（WAV・AIFF）とプリセットの書き出しは含みません。リール動画の書き出しはできます';"
n="const SEMI_INCLUDES='すべての生き物の声・環境音・すべての楽器・ミキサー・FX・トラック・ペダル5種（マルチリバーブ・マルチコーラス・デジタルディレイ・フェイザー・トレモロ）。サンプラー・DAW・ほかのペダルと、音声ファイルの書き出し（WAV・AIFF）とプリセットの書き出しは含みません。リール動画の書き出しはできます';"
if o in h:h=h.replace(o,n,1)
assert n in h
# ロック画面の画像（Media Session）
J='''/*<ae-media>*/
(()=>{if(!('mediaSession' in navigator)||typeof MediaMetadata!=='function')return;
const art=[96,192,256,512].map(s=>({src:new URL('assets/app/artwork-'+s+'.png',location.href).href,sizes:s+'x'+s,type:'image/png'}));
const meta=()=>{try{navigator.mediaSession.metadata=new MediaMetadata({title:'saww audio ecosystem',artist:'nature as an instrument.',album:'saww audio ecosystem',artwork:art})}catch(e){}};
const pb=()=>document.getElementById('play'),isOn=()=>{const b=pb();return !!b&&b.getAttribute('aria-pressed')==='true'};
meta();document.addEventListener('click',e=>{if(e.target.closest&&e.target.closest('#play'))setTimeout(()=>{meta();try{navigator.mediaSession.playbackState=isOn()?'playing':'paused'}catch(x){}},400)},true);
try{navigator.mediaSession.setActionHandler('play',()=>{if(!isOn()&&pb())pb().click()});navigator.mediaSession.setActionHandler('pause',()=>{if(isOn()&&pb())pb().click()})}catch(e){}})();
/*</ae-media>*/
'''
if '/*<ae-media>*/' in h:
    a=h.index('/*<ae-media>*/');b=h.index('/*</ae-media>*/')+len('/*</ae-media>*/\n');h=h[:a]+J+h[b:]
else:
    mk='/*</ae-install>*/\n';assert h.count(mk)==1;h=h.replace(mk,mk+J)
CSS='<style id="ae-tier-css">.pdCatItem.pdTierLocked{opacity:.62}.pdCatItem .pdTier{align-self:flex-start;font:700 10px/1.5 system-ui,sans-serif;letter-spacing:.08em;padding:1px 6px;border-radius:5px;background:rgba(230,194,122,.16);color:#e6c27a;margin-bottom:2px}.pdCard.pdLocked{opacity:.7}.pdLockNote{display:block;color:#e6c27a;margin-top:4px}</style>'
if '<style id="ae-tier-css">' in h:
    a=h.index('<style id="ae-tier-css">');b=h.index('</style>',a)+8;h=h[:a]+CSS+h[b:]
else:h=h.replace('</head>',CSS+'\n</head>',1)
# 英語
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'DAW は PRO で使えます。':'The DAW is available with PRO.'}
q=lambda x:x.replace('\\','\\\\').replace("'","\\'")
add=[k for k in E if "'"+q(k)+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v1.04\n'+','.join("'"+q(k)+"':'"+q(E[k])+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('tiers ok')
