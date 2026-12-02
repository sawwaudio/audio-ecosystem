#!/usr/bin/env python3
"""data/instrument_samples.json・audio_manifest.json・source_audit.json を index.html の JSON ブロックへ入れ直す（取り込みの後、index.html を作り直す時用）。"""
import json,re,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=lambda *a:os.path.join(ROOT,*a)
html=open(P('index.html'),encoding='utf-8').read()
for i,f in (('ae-instruments','instrument_samples'),('ae-audio-manifest','audio_manifest'),('ae-source-audit','source_audit')):
    obj=json.load(open(P('data',f+'.json'),encoding='utf-8'));m=re.search(r'(<script type="application/json" id="'+i+r'">)(.*?)(</script>)',html,re.S)
    html=html[:m.start(2)]+json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+html[m.end(2):]
open(P('index.html'),'w',encoding='utf-8').write(html)
