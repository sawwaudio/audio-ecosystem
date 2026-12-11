#!/usr/bin/env python3
"""AXIOM LINK v6：wire_axiom_link_v5.py の後に適用する（オーナー承認 2026-12-11「全部 OK」）。

チャンネルごとの分岐に direct レーンも入れる。タッチ演奏の楽器は mixLane('music','direct')（マスターのリミッター前に直結）に
流れるが、これまでは dry レーンだけを分岐していたため、AXIOM VISION の「音楽」チャンネルにタッチ演奏が入らなかった
（Master には入っていた。2026-12-11 の実ブラウザ調査）。
あわせて、接続した時点でまだ作られていないレーン（レーンは最初に使われた時に作られる）も、後から作られたら分岐に足す。
方法：チャンネルごとに分岐専用の GainNode（音量 1）を 1 つ作り、各レーンの出口をそこへ並列に繋ぐ（分岐を足すだけで、
鳴っている音の経路・音量には触れない。分岐先は AXIOM LINK の Audio Tap だけ）。リバーブ（wet）は従来どおり含めない。
各置換は1回だけ一致すること。
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
s = open(P, encoding='utf-8').read()
if '/*ae-axiom-link-v6*/' in s:
    print('already wired'); sys.exit(0)
if '/*ae-axiom-link-v5*/' not in s:
    raise SystemExit('run build/wire_axiom_link_v5.py first')
OLD = "for(const [ch,id] of [['bio',1],['field',2],['music',3],['sampler',4]]){const l=mixLanes[ch]&&mixLanes[ch].dry;if(l&&l.out)src.push({id,node:l.out,label:ch,position:'channel post-fader (dry lane)',includesReverb:false})}"
NEW = ("/*ae-axiom-link-v6*/const taps={},tapped=new Set();"
       "const tapLanes=()=>{for(const ch in taps)for(const k of ['dry','direct']){const l=mixLanes[ch]&&mixLanes[ch][k];if(l&&l.out&&!tapped.has(l.out)){tapped.add(l.out);l.out.connect(taps[ch])}}};"
       "for(const [ch,id] of [['bio',1],['field',2],['music',3],['sampler',4]]){taps[ch]=ctx.createGain();src.push({id,node:taps[ch],label:ch,position:'channel post-fader (dry + direct lanes)',includesReverb:false})}"
       "tapLanes();setInterval(tapLanes,1000);")
if s.count(OLD) != 1:
    raise SystemExit(f'patch lanes: expected 1 match, got {s.count(OLD)}')
open(P, 'w', encoding='utf-8').write(s.replace(OLD, NEW))
print('wired axiom link v6')
