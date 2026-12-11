#!/usr/bin/env python3
"""AXIOM LINK v7：wire_axiom_link_v6.py の後に適用する（2026-12-11、オーナー「画面切り替わんなくてもプレビューできるといい、音の形が」）。

SAE の画面のまま、AXIOM VISION の映像を右下の小窓（iframe、AXIOM VISION の ?mode=preview）で見られるようにする。
- 「◎ 映像」の隣に「◎ プレビュー」。押すと小窓が開き、もう一度押すか × で閉じる。「大きく／小さく」「大きい窓で開く」。
- 小窓は AXIOM LINK で SAE につながる（sender.embed。接続先のオリジンは従来どおり AXIOM VISION に固定）。
- 「大きい窓で開く」は「◎ 映像」と同じ（大きい窓がつながると、小窓は「大きい AXIOM VISION で表示中」になる）。
再生経路・音質・認証・課金・書き出し権限には触れない。各置換は1回だけ一致すること。
"""
import os, sys, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
s = open(P, encoding='utf-8').read()
if '<ae-axiom-link-v7>' in s:
    print('already wired'); sys.exit(0)
if '/*ae-axiom-link-v6*/' not in s:
    raise SystemExit('run build/wire_axiom_link_v6.py first')


def rep(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f'patch {label}: expected 1 match, got {n}')
    s = s.replace(old, new)


rep('<button id="axiomVision" type="button" hidden aria-label="映像アプリ（AXIOM VISION）を開いて接続">◎ 映像</button>',
    '<button id="axiomVision" type="button" hidden aria-label="映像アプリ（AXIOM VISION）を開いて接続">◎ 映像</button>'
    '<button id="axlPreviewBtn" type="button" hidden aria-pressed="false" aria-label="この画面のまま、映像を小窓でプレビュー">◎ プレビュー</button>', 'button')

PANEL = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'axiom_preview_panel.js'), encoding='utf-8').read()
GLUE = ("/*<ae-axiom-link-v7>*/ /* v1.18 AXIOM VISION のプレビュー小窓 */\n(()=>{\n"
        "const L=window.sawwAxiomLink;if(!L||!L.config||!L.config.url)return;\n"
        "const URL0=L.config.url,ENSURE=()=>L.ensure(),OPEN_FULL=()=>{const b=document.getElementById('axiomVision');if(b)b.click()};\n"
        "const TX=i=>[null,sawwL('大きく','Larger'),sawwL('小さく','Smaller'),sawwL('大きい窓で開く','Open full window'),sawwL('閉じる','Close')][i];\n"
        + PANEL +
        "const btn=document.getElementById('axlPreviewBtn');if(btn){btn.hidden=false;btn.addEventListener('click',()=>axpOpen())}\n"
        "})(); /*</ae-axiom-link-v7>*/\n")
rep("/*</ae-axiom-link-v3>*/\n", "/*</ae-axiom-link-v3>*/\n" + GLUE, 'glue')

I18N_OLD = "'◎ 映像':'◎ Visuals',"
I18N_NEW = I18N_OLD + "'◎ プレビュー':'◎ Preview','この画面のまま、映像を小窓でプレビュー':'Preview the visuals in a small window on this screen','大きく':'Larger','小さく':'Smaller','大きい窓で開く':'Open full window',"
rep(I18N_OLD, I18N_NEW, 'i18n')
PI = os.path.join(ROOT, 'build', 'src_i18n.js')
si = open(PI, encoding='utf-8').read()
if I18N_NEW not in si:
    if si.count(I18N_OLD) != 1:
        raise SystemExit('patch src_i18n: expected 1 match')
    open(PI, 'w', encoding='utf-8').write(si.replace(I18N_OLD, I18N_NEW))

TAG = '<script type="application/json" id="ae-i18n-x">'
i = s.find(TAG) + len(TAG); j = s.find('</script>', i)
X = json.loads(s[i:j])
ADD = {
 '◎ Preview': {'es': '◎ Vista previa', 'pt': '◎ Prévia', 'de': '◎ Vorschau', 'fr': '◎ Aperçu', 'ko': '◎ 미리보기', 'zh': '◎ 预览'},
 'Preview the visuals in a small window on this screen': {'es': 'Ver las imágenes en una ventana pequeña en esta pantalla', 'pt': 'Ver o visual numa janela pequena nesta tela', 'de': 'Visuals in einem kleinen Fenster auf diesem Bildschirm ansehen', 'fr': 'Voir les visuels dans une petite fenêtre sur cet écran', 'ko': '이 화면에서 작은 창으로 영상 미리보기', 'zh': '在此画面的小窗口中预览影像'},
 'Larger': {'es': 'Más grande', 'pt': 'Maior', 'de': 'Größer', 'fr': 'Plus grand', 'ko': '크게', 'zh': '放大'},
 'Smaller': {'es': 'Más pequeño', 'pt': 'Menor', 'de': 'Kleiner', 'fr': 'Plus petit', 'ko': '작게', 'zh': '缩小'},
 'Open full window': {'es': 'Abrir en ventana completa', 'pt': 'Abrir em janela inteira', 'de': 'Im großen Fenster öffnen', 'fr': 'Ouvrir en grand', 'ko': '큰 창으로 열기', 'zh': '在大窗口中打开'},
 'Close': {'es': 'Cerrar', 'pt': 'Fechar', 'de': 'Schließen', 'fr': 'Fermer', 'ko': '닫기', 'zh': '关闭'},
}
for en, tr in ADD.items():
    for l, t in tr.items():
        X.setdefault(l, {}).setdefault(en, t)
s = s[:i] + json.dumps(X, ensure_ascii=False) + s[j:]
open(P, 'w', encoding='utf-8').write(s)
print('wired axiom link v7')
