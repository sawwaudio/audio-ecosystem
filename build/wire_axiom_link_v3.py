#!/usr/bin/env python3
"""AXIOM LINK v3（v1.16）：wire_axiom_link_v2.py の後に適用する。AXIOM VISION のリールを無料でも音つきにする。

オーナー確認 2026-12-11：「無料でも音つき（SAE のリールと同じ）」。
- SAE 自身のリール動画は無料でも音つき（EXPORT_FREE_KINDS に 'video'）。AXIOM VISION で作るリールも同じ扱いにする。
  そのため AXIOM VISION への生の音声（PCM）と、リールの音としての書き出し（audioExport）を、プランに関係なく許す。
  WAV・AIFF などの音声ファイルとプリセットの書き出しは今まで通り PRO だけ（exportGate は変えない）。
- BY-SA の音はリールに入れない（SAE のリールと同じ）：
  1. リール欄の「◎ AXIOM VISION で映像を作る」を押した時、商用モードが「すべての素材」なら「BY-SAを除く」に切り替えて知らせる
     （SAE のリール録画と同じ文言）。
  2. 商用モードは metadata.rightsMode で AXIOM VISION に送り、変わったらすぐ送り直す。AXIOM VISION（2.5 以降、m09）は
     「すべての素材」の間は映像のみで録る。
再生経路・音質・認証・課金には触れない。各置換は1回だけ一致すること。
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
s = open(P, encoding='utf-8').read()


def rep(src, old, new, label):
    n = src.count(old)
    if n != 1:
        raise SystemExit(f'patch {label}: expected 1 match, got {n}')
    return src.replace(old, new)


if '<ae-axiom-link-v3>' in s:
    print('already wired'); sys.exit(0)
if '<ae-axiom-link-v2>' not in s:
    raise SystemExit('run build/wire_axiom_link_v2.py first')

# 1. 権限：リールの音は無料でも（SAE のリールと同じ）
s = rep(s, "getGrant:ids=>{const ok=!!(window.exportAllowedNow&&window.exportAllowedNow());return AxiomLink.makeGrant({pcm:ok,audioExport:ok,channels:ids})}",
        "getGrant:ids=>AxiomLink.makeGrant({pcm:true,audioExport:true,channels:ids}) /* v1.16 リールの音は無料でも（SAE のリールと同じ。オーナー確認 2026-12-11） */",
        'grant')

# 2. リール欄のボタン：BY-SA を外してから開く（v2 のクリック処理より先に動くよう、捕捉段階で）
GLUE = r'''/*<ae-axiom-link-v3>*/ /* v1.16 AXIOM VISION のリール：BY-SA を外す・商用モードを送る */
(()=>{
const L=window.sawwAxiomLink;if(!L)return;
const rb=document.getElementById('axiomVisionReel');
if(rb)rb.addEventListener('click',()=>{if(typeof RIGHTS==='object'&&RIGHTS.mode==='all'){applyRights('nosa');const m=document.getElementById('message');if(m)m.textContent=sawwL('リールに BY-SA を含めないため、商用モードを「'+RIGHTS_MODES.nosa+'」に切り替えました。','Switched the commercial mode to “no BY-SA” so the reel contains no CC BY-SA sounds.')}},true);
let last=null;setInterval(()=>{try{const s=L.sender;if(!s)return;const m=RIGHTS.mode;if(m!==last){last=m;s.metadataChanged()}}catch(e){}},400);
})(); /*</ae-axiom-link-v3>*/'''
s = rep(s, '/*</ae-axiom-link-v2>*/\n', '/*</ae-axiom-link-v2>*/\n' + GLUE + '\n', 'glue')
open(P, 'w', encoding='utf-8').write(s)
print('wired axiom link v3')
