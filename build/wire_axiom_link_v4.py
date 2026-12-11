#!/usr/bin/env python3
"""AXIOM LINK v4（v1.17）：wire_axiom_link_v3.py の後に適用する。

AXIOM VISION のリールのクレジットと投稿文に、タイルで鳴らしている録音も入れる。
これまで送っていたのは自律演奏の生き物（activeBio）と環境の層（fieldVoices）だけで、タイルをタップして鳴らした録音
（tileState の voice）が抜けていた。CC BY の録音はリールに帰属表示が要るため、同じ source.add で送る。
再生経路・音質・認証・課金・書き出し権限には触れない。各置換は1回だけ一致すること。
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
s = open(P, encoding='utf-8').read()
OLD = "const now=new Set([...activeBio.keys(),...[...fieldVoices].map(v=>v.id)]);"
NEW = "const now=new Set([...activeBio.keys(),...[...fieldVoices].map(v=>v.id),...(typeof playingIds==='function'?playingIds().filter(id=>!userSounds.has(id)):[])]);/*ae-axiom-link-v4*/"
if NEW in s:
    print('already wired'); sys.exit(0)
if '<ae-axiom-link-v3>' not in s:
    raise SystemExit('run build/wire_axiom_link_v3.py first')
if s.count(OLD) != 1:
    raise SystemExit(f'patch tiles: expected 1 match, got {s.count(OLD)}')
open(P, 'w', encoding='utf-8').write(s.replace(OLD, NEW))
print('wired axiom link v4')
