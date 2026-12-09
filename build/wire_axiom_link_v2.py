#!/usr/bin/env python3
"""AXIOM LINK v2（v1.15）：wire_axiom_link.py の後に適用する。

1. リール欄に「◎ AXIOM VISION で映像を作る」：AXIOM VISION を 9:16・リール用（?mode=reel）で開き、止まっていれば演奏を始めて接続する。
   SAE のリール録画（既存）はそのまま。AXIOM VISION 側で音の形を操作しながら録画・投影できる。
2. 逆向きの接続：AXIOM VISION の「SAE」ボタンから開かれた時（URL に #axl=vision があり、window.opener がある）、
   「▶ 音を流して AXIOM VISION とつなぐ」を出す。押した時だけ演奏を始め、開いた窓（opener）からの接続要求に応じる。
   応答先のオリジンは AXIOM_VISION（公開版は https://sawwwvision.github.io）に固定で照合する（axiom-link-sender の listenForDiscover）。
   URL の値で接続先は変えられない。押さなければ何も送らない。
3. axiom-link-sender.js を AXIOM LINK 1.0.0-draft.3（acceptOpener）に更新する（別途コピー）。

再生経路・音質・認証・課金・書き出し権限には触れない（PCM と audioExport は従来どおり exportAllowedNow の時だけ）。
各置換は1回だけ一致すること。
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
PI = os.path.join(ROOT, 'build', 'src_i18n.js')
s = open(P, encoding='utf-8').read()


def rep(src, old, new, label):
    n = src.count(old)
    if n != 1:
        raise SystemExit(f'patch {label}: expected 1 match, got {n}')
    return src.replace(old, new)


if '<ae-axiom-link-v2>' in s:
    print('already wired'); sys.exit(0)
if '<ae-axiom-link>' not in s:
    raise SystemExit('run build/wire_axiom_link.py first')

# 1. リール欄のボタン（AXIOM VISION の設定がない間は hidden のまま）
s = rep(s, '<div class="buttons"><button id="liveOpenBtn" type="button">▭ 配信用の横長画面を開く</button></div>',
        '<div class="buttons"><button id="liveOpenBtn" type="button">▭ 配信用の横長画面を開く</button><button id="axiomVisionReel" type="button" hidden aria-label="AXIOM VISION で、いま鳴っている音の形を操作しながらリールを作る">◎ AXIOM VISION で映像を作る</button></div>',
        'reel button')

# 2. 英語表示の辞書（index.html の ae-i18n と build/src_i18n.js の両方）
I18N_OLD = "'◎ 映像':'◎ Visuals',"
I18N_NEW = ("'◎ 映像':'◎ Visuals','◎ AXIOM VISION で映像を作る':'◎ Make visuals in AXIOM VISION',"
            "'AXIOM VISION で、いま鳴っている音の形を操作しながらリールを作る':'Make a reel in AXIOM VISION while shaping the sound you are playing',"
            "'▶ 音を流して AXIOM VISION とつなぐ':'▶ Play and connect to AXIOM VISION','あとで':'Later',")
s = rep(s, I18N_OLD, I18N_NEW, 'i18n')
si = open(PI, encoding='utf-8').read()
if I18N_NEW not in si:
    open(PI, 'w', encoding='utf-8').write(rep(si, I18N_OLD, I18N_NEW, 'src_i18n'))

GLUE = r'''/*<ae-axiom-link-v2>*/ /* v1.15 AXIOM LINK：リール欄から AXIOM VISION を開く／AXIOM VISION から開かれた時に音を流してつなぐ */
(()=>{
const L=window.sawwAxiomLink;if(!L||!L.config||!L.config.url)return;
const say=(jp,en)=>{const m=document.getElementById('message');if(m)m.textContent=sawwL(jp,en)};
const startPlay=()=>{if(!playing){const p=document.getElementById('play');if(p)p.click()}};
// 1. リール欄
const rb=document.getElementById('axiomVisionReel');
if(rb){rb.hidden=false;rb.addEventListener('click',()=>{
 const u=L.config.url+(L.config.url.includes('?')?'&':'?')+'mode=reel';
 const w=window.open(u,'axiom-vision');
 if(!w){say('映像アプリの窓を開けませんでした。ブラウザーのポップアップの許可を確かめてください。','Could not open the visual app window. Please allow pop-ups for this site.');return}
 startPlay();
 L.ensure().then(s=>s.windows.add(w)).catch(e=>say('映像アプリとの接続を準備できませんでした（'+e.message+'）。','Could not prepare the visual app connection ('+e.message+').'));
})}
// 2. AXIOM VISION から開かれた時
if(/(^|[#&])axl=vision(&|$)/.test(location.hash.slice(1))&&window.opener){
 const box=document.createElement('div');box.id='axlOpenerBar';box.setAttribute('role','dialog');box.setAttribute('aria-label','AXIOM VISION');
 box.style.cssText='position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:9999;display:flex;gap:10px;align-items:center;flex-wrap:wrap;justify-content:center;padding:14px 16px;background:var(--panel,#1b2420);border:1px solid var(--accent,#e6c27a);border-radius:14px;box-shadow:0 10px 40px #000a;max-width:calc(100vw - 24px)';
 const go=document.createElement('button');go.type='button';go.className='primary';go.textContent=sawwL('▶ 音を流して AXIOM VISION とつなぐ','▶ Play and connect to AXIOM VISION');
 const no=document.createElement('button');no.type='button';no.textContent=sawwL('あとで','Later');
 box.append(go,no);document.body.appendChild(box);
 no.onclick=()=>box.remove();
 go.onclick=()=>{startPlay();go.disabled=true;L.ensure().then(s=>{if(!s.acceptOpener||!s.acceptOpener())throw Error('opener');box.remove();say('AXIOM VISION につなぎました。映像の窓で音の形を操作できます。','Connected to AXIOM VISION. Shape the visuals in its window.')}).catch(e=>{go.disabled=false;say('AXIOM VISION とつなげませんでした（'+e.message+'）。AXIOM VISION の窓が開いているか確かめてください。','Could not connect to AXIOM VISION ('+e.message+'). Check that its window is still open.')})};
}
})(); /*</ae-axiom-link-v2>*/'''

s = rep(s, '/*</ae-axiom-link>*/\n', '/*</ae-axiom-link>*/\n' + GLUE + '\n', 'glue')
open(P, 'w', encoding='utf-8').write(s)
print('wired axiom link v2')
