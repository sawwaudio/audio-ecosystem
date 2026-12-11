#!/usr/bin/env python3
"""AXIOM LINK v5：wire_axiom_link_v4.py の後に適用する（2026-12-11、オーナー「SAE と SSA ともにスムーズに接続できるように UI 高めて」）。

AXIOM VISION から開かれた時の案内（#axlOpenerBar）：
1. 何が起きるかの 1 行を足す（「AXIOM VISION（映像アプリ）から開かれました。押すと音が鳴り、映像がこの音に反応します」）。
2. 押した後「つないでいます…」と出す（押してから繋がるまで数秒かかることがあり、反応が無いように見えていた）。
3. 案内を出した時点で axiom-link-sender.js を先読みする（押してからの読み込みの待ちを減らす。音は鳴らさない）。
再生経路・音質・認証・課金・書き出し権限・接続先のオリジンには触れない。各置換は1回だけ一致すること。
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
s = open(P, encoding='utf-8').read()
if '/*ae-axiom-link-v5*/' in s:
    print('already wired'); sys.exit(0)
if '/*ae-axiom-link-v4*/' not in s:
    raise SystemExit('run build/wire_axiom_link_v4.py first')


def rep(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f'patch {label}: expected 1 match, got {n}')
    s = s.replace(old, new)


rep("if(/(^|[#&])axl=vision(&|$)/.test(location.hash.slice(1))&&window.opener){\n const box=document.createElement('div');box.id='axlOpenerBar';",
    "if(/(^|[#&])axl=vision(&|$)/.test(location.hash.slice(1))&&window.opener){/*ae-axiom-link-v5*/\n"
    " if(!window.AxiomLink){const pl=document.createElement('link');pl.rel='preload';pl.as='script';pl.href='axiom-link-sender.js';document.head.appendChild(pl)}\n"
    " const box=document.createElement('div');box.id='axlOpenerBar';", 'preload')
rep("box.append(go,no);document.body.appendChild(box);\n no.onclick=()=>box.remove();\n go.onclick=()=>{startPlay();go.disabled=true;L.ensure()",
    "const tip=document.createElement('p');tip.style.cssText='flex-basis:100%;margin:0 0 2px;font-size:13px;line-height:1.5;text-align:center';"
    "tip.textContent=sawwL('AXIOM VISION（映像アプリ）から開かれました。押すと音が鳴り、映像がこの音に反応します。','Opened from AXIOM VISION (visual app). Press to play; the visuals will react to this sound.');\n"
    " box.append(tip,go,no);document.body.appendChild(box);\n no.onclick=()=>box.remove();\n"
    " go.onclick=()=>{startPlay();go.disabled=true;go.textContent=sawwL('つないでいます…','Connecting…');L.ensure()", 'tip')
rep(".catch(e=>{go.disabled=false;say('AXIOM VISION とつなげませんでした（'",
    ".catch(e=>{go.disabled=false;go.textContent=sawwL('▶ もう一度つなぐ','▶ Try again');say('AXIOM VISION とつなげませんでした（'", 'retry')
# 3b. 日本語 → 英語の辞書（index.html の ae-i18n と build/src_i18n.js の両方。文字は画面の翻訳がこの辞書で置き換える）
I18N_OLD = "'▶ 音を流して AXIOM VISION とつなぐ':'▶ Play and connect to AXIOM VISION','あとで':'Later',"
I18N_NEW = I18N_OLD + ("'AXIOM VISION（映像アプリ）から開かれました。押すと音が鳴り、映像がこの音に反応します。':'Opened from AXIOM VISION (visual app). Press to play; the visuals will react to this sound.',"
                       "'つないでいます…':'Connecting…','▶ もう一度つなぐ':'▶ Try again',")
rep(I18N_OLD, I18N_NEW, 'i18n')
PI = os.path.join(ROOT, 'build', 'src_i18n.js')
si = open(PI, encoding='utf-8').read()
if I18N_NEW not in si:
    if si.count(I18N_OLD) != 1:
        raise SystemExit('patch src_i18n: expected 1 match')
    open(PI, 'w', encoding='utf-8').write(si.replace(I18N_OLD, I18N_NEW))

# 4. 案内の文言をほかの 6 言語にも（ae-i18n-x：英語の文言をキーにした辞書。既存の「▶ Play and connect…」「Later」も未登録だった）
import json
TAG = '<script type="application/json" id="ae-i18n-x">'
i = s.find(TAG) + len(TAG); j = s.find('</script>', i)
X = json.loads(s[i:j])
ADD = {
 'Opened from AXIOM VISION (visual app). Press to play; the visuals will react to this sound.': {
  'es': 'Abierto desde AXIOM VISION (app visual). Pulsa para reproducir; las imágenes reaccionarán a este sonido.',
  'pt': 'Aberto a partir do AXIOM VISION (app visual). Toque para reproduzir; o visual reagirá a este som.',
  'de': 'Von AXIOM VISION (Visual-App) geöffnet. Drücken zum Abspielen – die Visuals reagieren auf diesen Klang.',
  'fr': 'Ouvert depuis AXIOM VISION (app visuelle). Appuyez pour jouer ; les visuels réagiront à ce son.',
  'ko': 'AXIOM VISION(영상 앱)에서 열렸습니다. 누르면 소리가 나고 영상이 이 소리에 반응합니다.',
  'zh': '从 AXIOM VISION（影像应用）打开。点击播放，影像会随这段声音变化。'},
 '▶ Play and connect to AXIOM VISION': {'es': '▶ Reproducir y conectar con AXIOM VISION', 'pt': '▶ Reproduzir e conectar ao AXIOM VISION', 'de': '▶ Abspielen und mit AXIOM VISION verbinden', 'fr': '▶ Jouer et connecter à AXIOM VISION', 'ko': '▶ 재생하고 AXIOM VISION에 연결', 'zh': '▶ 播放并连接 AXIOM VISION'},
 'Later': {'es': 'Más tarde', 'pt': 'Depois', 'de': 'Später', 'fr': 'Plus tard', 'ko': '나중에', 'zh': '稍后'},
 'Connecting…': {'es': 'Conectando…', 'pt': 'Conectando…', 'de': 'Verbinde…', 'fr': 'Connexion…', 'ko': '연결 중…', 'zh': '正在连接…'},
 '▶ Try again': {'es': '▶ Reintentar', 'pt': '▶ Tentar de novo', 'de': '▶ Erneut versuchen', 'fr': '▶ Réessayer', 'ko': '▶ 다시 연결', 'zh': '▶ 重新连接'},
}
for en, tr in ADD.items():
    for l, t in tr.items():
        X.setdefault(l, {}).setdefault(en, t)
s = s[:i] + json.dumps(X, ensure_ascii=False) + s[j:]
open(P, 'w', encoding='utf-8').write(s)
print('wired axiom link v5')
