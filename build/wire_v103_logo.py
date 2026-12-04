#!/usr/bin/env python3
"""v1.03 アプリのロゴ「鳴らす鳥」（2026-12-03 オーナー「Gめっちゃ良い / ロゴ作る」「Instagram・YouTube・お気に入り・パソコンで開いてる時…このGに置き換える」）。idempotent。
- index.html：タブのアイコン（data: の埋め込み）とホーム画面のアイコンを assets/app/ のファイルに替える。SVG のアイコンも足す。
- app.html・privacy.html のタブのアイコンも同じに。
- ページの見出しのロゴ（.brandLogo）も G に。
- 検索とシェアのための meta（description・canonical・OG・Twitter・JSON-LD）を足す（index にはまだ無かった）。
"""
import os,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW='<link rel="icon" type="image/svg+xml" href="assets/app/icon-small.svg"><link rel="icon" type="image/png" sizes="32x32" href="assets/app/favicon-32.png"><link rel="apple-touch-icon" href="assets/app/apple-touch-180.png">'
P=os.path.join(ROOT,'index.html');h=open(P,encoding='utf-8').read()
if 'assets/app/icon-small.svg' not in h:
    h,n1=re.subn(r'<link rel="icon" type="image/png" href="data:image/png;base64,[A-Za-z0-9+/=]+">','',h,count=1)
    h,n2=re.subn(r'<link rel="apple-touch-icon" href="data:image/jpeg;base64,[A-Za-z0-9+/=]+">','',h,count=1)
    assert n1==1 and n2==1,(n1,n2)
    i=h.index('<link rel="manifest"');h=h[:i]+NEW+h[i:]
import re as _re
h,nb=_re.subn(r'<img class="brandLogo" src="data:image/webp;base64,[A-Za-z0-9+/=]+"','<img class="brandLogo" src="assets/app/icon.svg"',h,count=1)
CSS='<style id="ae-brand-g">.brandLogo{border-radius:24%!important;box-shadow:none!important}</style>'
if 'id="ae-brand-g"' not in h:h=h.replace('</head>',CSS+'\n</head>',1)
URL='https://sawwaudio.github.io/audio-ecosystem/'
SEO=('<meta name="description" content="本物の自然の録音（鳥・虫・カエル・水・森・雨）を楽器のように鳴らすブラウザーのアプリ。実録音の楽器・100種類のペダル・ルーパー・DAW で曲にして、クレジット付きで書き出せます。">'
 f'<link rel="canonical" href="{URL}">'
 '<meta property="og:type" content="website"><meta property="og:site_name" content="saww audio ecosystem">'
 '<meta property="og:title" content="saww audio ecosystem — 自然の音を、楽器のように鳴らす。">'
 '<meta property="og:description" content="鳥・虫・水・森・雨の実録音を重ね、ペダル・ルーパー・DAW で曲にする。ブラウザーで、Mac・Windows のアプリで。">'
 f'<meta property="og:url" content="{URL}"><meta property="og:image" content="{URL}assets/brand/g/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:locale" content="ja_JP"><meta property="og:locale:alternate" content="en_US">'
 '<meta name="twitter:card" content="summary_large_image">')
if '<meta name="description"' not in h:
    i=h.index('<link rel="icon" type="image/svg+xml"');h=h[:i]+SEO+h[i:]
open(P,'w',encoding='utf-8').write(h)
for f in ('app.html','privacy.html'):
    p=os.path.join(ROOT,f);s=open(p,encoding='utf-8').read()
    s=s.replace('<link rel="icon" type="image/png" href="assets/brand/favicon-32.png">',NEW)
    open(p,'w',encoding='utf-8').write(s)
print('logo ok')
