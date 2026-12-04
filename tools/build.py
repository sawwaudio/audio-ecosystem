#!/usr/bin/env python3
"""saww audio ecosystem の紹介サイト（https://sawwaudio.github.io/）を作る。2026-12-04。
python3 tools/build.py → index.html・en/index.html・download/index.html・en/download/index.html・sitemap.xml
数字（録音の本数など）はアプリの台帳に合わせて FACTS を書き換える。効能はうたわない。"""
import json,os,html
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE='https://sawwaudio.github.io/';APP=SITE+'audio-ecosystem/'
REL='https://github.com/sawwaudio/audio-ecosystem/releases/latest/download/'
FACTS=dict(recs=165,inst_kinds=50,inst_samples=275,pedals=100,loops=6,updated='2026-12-04')
DL=dict(mac=REL+'saww-audio-ecosystem-mac.dmg',win=REL+'saww-audio-ecosystem-windows-setup.exe')
MARK=open(os.path.join(ROOT,'assets/saww-mark.svg'),encoding='utf-8').read()
# ヒーロー用：声の弧に class を付けて動かす
def hero_mark():
    s=MARK.replace('<svg ','<svg aria-hidden="true" focusable="false" ',1)
    i=0
    def rep(m):
        nonlocal i;i+=1;return m.group(0).replace('<path ',f'<path class="v{i}" ',1)
    import re
    return re.sub(r'<path d="M[^"]*A[^"]*" fill="none"',rep,s)
ICON={
 'apple':'<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M16.4 12.6c0-2.5 2-3.7 2.1-3.8-1.2-1.7-3-1.9-3.6-2-1.5-.2-3 .9-3.8.9-.8 0-2-.9-3.3-.9-1.7 0-3.3 1-4.2 2.5-1.8 3.1-.5 7.7 1.3 10.2.9 1.2 1.9 2.6 3.2 2.6 1.3-.1 1.8-.8 3.3-.8s2 .8 3.3.8c1.4 0 2.3-1.3 3.1-2.5 1-1.4 1.4-2.8 1.4-2.9-.1 0-2.8-1-2.8-4.1zM14 5.1c.7-.8 1.2-2 1-3.1-1 0-2.2.7-2.9 1.5-.6.7-1.2 1.9-1 3 1.1.1 2.2-.6 2.9-1.4z"/></svg>',
 'win':'<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M3 5.5 10.5 4.5v7H3zM11.5 4.4 21 3v8.5h-9.5zM3 12.5h7.5v7L3 18.5zM11.5 12.5H21V21l-9.5-1.4z"/></svg>',
 'globe':'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg>',
 'phone':'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M10.5 18.5h3"/></svg>',
 'mic':'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/></svg>',
 'wave':'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M3 12h2M7 8v8M11 5v14M15 9v6M19 11v2"/></svg>',
 'knob':'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="13" r="7"/><path d="M12 13l3-4M4 5l2 2M20 5l-2 2M12 2v2"/></svg>',
 'leaf':'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M5 19c0-8 5-13 14-14 0 9-5 14-13 14z"/><path d="M5 19l8-8"/></svg>',
 'film':'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 5v14M17 5v14M3 9.5h4M3 14.5h4M17 9.5h4M17 14.5h4"/></svg>',
 'ear':'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M7 9a5 5 0 1 1 10 0c0 3-3 3.5-3 6.5a2.5 2.5 0 0 1-5 0"/><path d="M10 9.5a2 2 0 1 1 4 0"/></svg>',
}
T={
'ja':dict(lang='ja',hl='ja',other='en',other_label='English',other_href='/en/',home='/',dlhref='/download/',
 title='saww audio ecosystem — 自然の音を、楽器のように鳴らす｜鳥・虫・雨の実録音で作曲',
 desc=f'本物の自然の録音（鳥・虫・カエル・水・森・雨）{FACTS["recs"]} 本と、実際に録音された楽器 {FACTS["inst_kinds"]} 種を重ね、{FACTS["pedals"]} 種類のペダル・ルーパー・DAW で曲にする音のアプリ。ブラウザーで無料ではじめられ、Mac・Windows のアプリもあります。',
 nav=[('#features','特長'),('#how','使い方'),('#pricing','料金'),('/download/','ダウンロード'),('#faq','よくある質問')],
 open_app='アプリを開く',eyebrow='SAWW · NATURE AS AN INSTRUMENT',
 h1='<span class="nb">自然の音を、</span><span class="nb">楽器のように</span><span class="nb">鳴らす。</span>',
 lead=f'鳥・虫・カエル・水・森・雨。世界の実録音 {FACTS["recs"]} 本と、実際に録音された楽器の音を重ねて、ペダル・ルーパー・DAW で曲にする。ブラウザーでも、Mac・Windows のアプリでも。',
 cta1='無料でブラウザーで開く',cta_dl={'mac':'Mac 版をダウンロード','win':'Windows 版をダウンロード','other':'ダウンロード'},
 note='登録なしで、すぐに鳴らせます。',
 shot_alt='DAW の画面：自然の録音と楽器のクリップをトラックに並べている',phone_alt='スマホで開いた DAW',
 f_h='本物の自然の音だけで、曲を作る',f_lead='合成の鳴き声は使いません。どの音も、だれが・どこで録ったかがわかる実録音です。',
 feats=[('leaf',f'{FACTS["recs"]}','本の実録音','本物の録音だけ',f'鳥・虫・カエル・哺乳類・水の生き物・雨や川。すべての録音に、録った人・録音地・ライセンスを表示し、書き出したファイルのクレジットには原本の SHA-256 まで添えます。'),
  ('wave',f'{FACTS["inst_kinds"]}','種の楽器','実録音の楽器',f'ハープ・カリンバ・ヴァイオリン・フルートなど {FACTS["inst_samples"]} の音。自然の音に合わせて自動で演奏し、鳴る頻度と長さは楽器ごとに変えられます。'),
  ('knob',f'{FACTS["pedals"]}','種類のペダル','作る道具がそろう',f'リバーブ・ディレイ・シマー・フリーズなどのペダル、{FACTS["loops"]} チャンネルのルーパー、トラックに並べて編集できる DAW（PRO）。')],
 how_h='使い方は 3 つだけ',
 steps=[('開く','ブラウザーでページを開くか、アプリを起動して ▶ を押す。森や水辺の音が鳴りはじめます。'),('重ねる','鳥の声・虫の声・楽器を足して、ペダルで響きを変える。気に入った瞬間はルーパーや DAW に残せます。'),('書き出す','曲やリール動画を書き出す。使った録音のクレジットは自動で付きます。')],
 who_h='聴く人にも、作る人にも',who=[('ear','聴く','仕事や読書のそばで、世界の森や水辺の音を流しっぱなしに。'),('wave','曲を作る','実録音の自然と楽器で、アンビエントやサウンドスケープを。'),('film','動画を作る','縦長のリール動画を、クレジット付きでそのまま書き出し。'),('mic','録る','自分の録音を送って、ライブラリに加わる「録音プログラム」。')],
 p_h='料金',p_lead='まずは無料で。もっと使いたくなったら、いつでも始めて、いつでも解約できます。',
 plans=[('FREE','$0','ずっと無料',['アカウントなしで使える','自然の音と楽器を鳴らす','ペダル 2 種（マルチリバーブ・マルチコーラス）','リール動画の書き出し'],'無料で開く',False),
  ('SEMI-PRO','US$5','/ 月（年額 US$50）',['すべての録音','ミキサー・FX・トラック','ペダル 5 種（＋デジタルディレイ・フェイザー・トレモロ）','リール動画の書き出し'],'くわしく見る',False),
  ('PRO','US$9.99','/ 月',['SEMI-PRO のすべて','100 種類すべてのペダル','DAW・サンプラー','音声ファイルの書き出し（WAV・AIFF）'],'くわしく見る',True)],
 p_note='価格は税込みです。お支払いは Stripe で行います。プランの細かい違いはアプリの料金欄に載っています。',
 dl_h='どこでも鳴らせる',dl_lead='ブラウザーならインストールなしで。いつも使うなら、アプリにしておくと Dock やタスクバーからすぐ開けます。',
 dlc=[('mac','apple','Mac','macOS 11 以降・Apple シリコン / Intel（.dmg）'),('win','win','Windows','Windows 10・11・64 ビット（.exe）'),('web','globe','ブラウザー','Chrome・Edge・Safari・Firefox。インストール不要'),('mobile','phone','iPhone・Android','ブラウザーで開いて「ホーム画面に追加」')],
 faq_h='よくある質問',
 faq=[('無料で使えますか？','はい。アカウントなしで、自然の音と楽器を鳴らし、ペダル 2 種を使い、リール動画を書き出せます。すべての録音は SEMI-PRO から、100 種類すべてのペダル・DAW・音声ファイルの書き出しは PRO です。'),
  ('本物の録音ですか？',f'はい。{FACTS["recs"]} 本すべてが実際の野外録音で、合成した鳴き声は使っていません。録った人・録音地・録音日・ライセンスはアプリのクレジットで確認できます。'),
  ('書き出した音を自分の作品に使えますか？','書き出すと、使った録音のクレジットが自動で付きます。録音ごとのライセンス（CC0・パブリックドメイン・クリエイティブ・コモンズ）に従って使ってください。クレジットの表記が要る録音もあります。'),
  ('電波がない場所でも使えますか？','一度鳴らした音は端末に保存されるので、次からはオフラインでも鳴ります。最初の 1 回だけ接続が必要です。'),
  ('スマホでも使えますか？','iPhone・Android のブラウザーで動きます。「ホーム画面に追加」すると、アプリのように開けます。'),
  ('Mac・Windows のアプリはなぜ警告が出るのですか？','いまはまだ Apple・Microsoft の開発者の署名を付けていないためです。開き方はダウンロードのページに書いています。')],
 foot_tag='自然の音を、楽器のように鳴らす。',links=[('アプリを開く',APP),('ダウンロード','/download/'),('クレジット',APP+'credits.html'),('プライバシーポリシー',APP+'privacy.html'),('特定商取引法に基づく表記',APP+'legal.html'),('Instagram','https://www.instagram.com/saww_audio_ecosystem/'),('YouTube','https://www.youtube.com/@sawwaudioecosystem')],
 contact='お問い合わせ',
 # ダウンロードのページ
 d_title='ダウンロード — saww audio ecosystem（Mac・Windows・iPhone・Android）',d_desc='saww audio ecosystem を Mac・Windows のアプリとして入れる。iPhone・Android はホーム画面に追加。ブラウザーならインストール不要。',
 d_h1='ダウンロード',d_lead='あなたの端末に合わせたボタンを出しています。',
 d_auto={'mac':('Mac 版をダウンロード','macOS 11 以降 · Apple シリコン / Intel · .dmg'),'win':('Windows 版をダウンロード','Windows 10・11（64 ビット）· .exe'),'ios':('ホーム画面に追加する','Safari の共有ボタン → 「ホーム画面に追加」'),'android':('アプリとして入れる','Chrome のメニュー → 「アプリをインストール」'),'other':('ブラウザーで開く','インストールなしで、そのまま鳴らせます')},
 d_all='ほかの端末',d_first='初めて開く時',d_first_mac='Mac：ダウンロードした .dmg を開き、アプリを「アプリケーション」へ。最初の 1 回は、アプリを右クリック（control＋クリック）→「開く」→「開く」。開けない時は「システム設定」→「プライバシーとセキュリティ」の「このまま開く」。',
 d_first_win='Windows：「Windows によって PC が保護されました」と出たら「詳細情報」→「実行」。',d_why='警告が出るのは、まだ Apple・Microsoft の開発者の署名を付けていないためです。中身は Web 版と同じで、更新は自動で届きます。',
 d_ios=['Safari で <a href="'+APP+'">アプリのページ</a>を開く','下の共有ボタン（四角から上向きの矢印）を押す','「ホーム画面に追加」→「追加」'],d_android=['Chrome で <a href="'+APP+'">アプリのページ</a>を開く','右上の「︙」を押す','「アプリをインストール」または「ホーム画面に追加」'],
 d_install='ブラウザーからアプリとして入れる',d_install_note='Chrome・Edge（Mac・Windows・Chromebook）でアプリのページを開くと、いちばん下に「アプリとして入れる」ボタンが出ます。',d_install_btn='アプリのページを開く',
 crumbs='ホーム'),
'en':dict(lang='en',hl='en',other='ja',other_label='日本語',other_href='/',home='/en/',dlhref='/en/download/',
 title='saww audio ecosystem — Play real nature recordings like instruments',
 desc=f'Layer {FACTS["recs"]} real field recordings of birds, insects, frogs, water, forests and rain with {FACTS["inst_kinds"]} real recorded instruments, then shape them into tracks with {FACTS["pedals"]} effect pedals, a looper and a DAW. Free in your browser, with apps for Mac and Windows.',
 nav=[('#features','Features'),('#how','How it works'),('#pricing','Pricing'),('/en/download/','Download'),('#faq','FAQ')],
 open_app='Open the app',eyebrow='SAWW · NATURE AS AN INSTRUMENT',
 h1='<span class="nb">Play nature</span> <span class="nb">like an instrument.</span>',
 lead=f'Birds, insects, frogs, water, forests and rain. Layer {FACTS["recs"]} real field recordings with real recorded instruments, then shape them with pedals, a looper and a DAW — in your browser or as a Mac and Windows app.',
 cta1='Open free in your browser',cta_dl={'mac':'Download for Mac','win':'Download for Windows','other':'Download'},
 note='No sign-up. Start playing right away.',
 shot_alt='The DAW: nature recordings and instrument clips arranged on tracks',phone_alt='The DAW on a phone',
 f_h='Make music from real nature only',f_lead='No synthesized animal calls. Every sound is a real recording, with who recorded it and where.',
 feats=[('leaf',f'{FACTS["recs"]}','field recordings','Only real recordings','Birds, insects, frogs, mammals, underwater life, rain and rivers. Each one shows its recordist, location and license, and exported credits even include the original file’s SHA-256.'),
  ('wave',f'{FACTS["inst_kinds"]}','instruments','Real recorded instruments',f'{FACTS["inst_samples"]} samples of harp, kalimba, violin, flute and more play along with nature automatically. Set how often and how long each one sounds.'),
  ('knob',f'{FACTS["pedals"]}','effect pedals','Everything to make a track',f'Reverbs, delays, shimmer and freeze pedals, a {FACTS["loops"]}-channel looper and a DAW to arrange clips on tracks (PRO).')],
 how_h='Three steps',
 steps=[('Open','Open the page or launch the app and press ▶. Forest and waterside sounds start playing.'),('Layer','Add birdsong, insects and instruments, and change the space with pedals. Keep a moment with the looper or the DAW.'),('Export','Export a track or a reel. Credits for every recording you used are added automatically.')],
 who_h='For listeners and makers',who=[('ear','Listen','Let the world’s forests and waters play while you work or read.'),('wave','Compose','Ambient and soundscapes from real nature and instruments.'),('film','Make videos','Export vertical reels with credits, ready to post.'),('mic','Record','Send your own recordings and join the library through the recordist program.')],
 p_h='Pricing',p_lead='Start free. Upgrade any time, cancel any time.',
 plans=[('FREE','$0','forever',['No account needed','Play nature and instruments','2 pedals (Multi reverb, Multi chorus)','Reel video export'],'Open free',False),
  ('SEMI-PRO','US$5','/ month (US$50 / year)',['Every recording','Mixer, FX and tracks','5 pedals (+ Digital delay, Phaser, Tremolo)','Reel video export'],'See details',False),
  ('PRO','US$9.99','/ month',['Everything in SEMI-PRO','All 100 pedals','DAW and sampler','Audio file export (WAV, AIFF)'],'See details',True)],
 p_note='Prices include tax. Payments are handled by Stripe. Full plan details are in the app’s pricing section.',
 dl_h='Play it anywhere',dl_lead='No install needed in the browser. If you use it often, install the app and open it from your Dock or taskbar.',
 dlc=[('mac','apple','Mac','macOS 11 or later · Apple silicon / Intel (.dmg)'),('win','win','Windows','Windows 10 / 11 · 64-bit (.exe)'),('web','globe','Browser','Chrome, Edge, Safari, Firefox. No install'),('mobile','phone','iPhone & Android','Open in your browser and “Add to Home Screen”')],
 faq_h='FAQ',
 faq=[('Is it free?','Yes. Without an account you can play nature and instruments, use 2 pedals and export reel videos. Every recording comes with SEMI-PRO; all 100 pedals, the DAW and audio file export come with PRO.'),
  ('Are the recordings real?',f'Yes. All {FACTS["recs"]} are real field recordings — no synthesized calls. The recordist, location, date and license of each are listed in the app’s credits.'),
  ('Can I use exports in my own work?','Exports include credits for every recording used. Follow each recording’s license (CC0, public domain or Creative Commons); some require attribution.'),
  ('Does it work offline?','Sounds you have played are kept on your device, so they play offline afterwards. You need a connection the first time.'),
  ('Does it work on phones?','Yes, in the iPhone and Android browsers. “Add to Home Screen” to open it like an app.'),
  ('Why does my Mac or PC show a warning?','The apps are not yet signed with Apple or Microsoft developer certificates. The download page explains how to open them.')],
 foot_tag='Play nature like an instrument.',links=[('Open the app',APP+'?lang=en'),('Download','/en/download/'),('Credits',APP+'credits.html'),('Privacy',APP+'privacy.html'),('Legal notice (Japan)',APP+'legal.html'),('Instagram','https://www.instagram.com/saww_audio_ecosystem/'),('YouTube','https://www.youtube.com/@sawwaudioecosystem')],
 contact='Contact',
 d_title='Download saww audio ecosystem — Mac, Windows, iPhone, Android',d_desc='Install saww audio ecosystem as a Mac or Windows app, or add it to your iPhone or Android home screen. No install needed in the browser.',
 d_h1='Download',d_lead='We picked the right button for your device.',
 d_auto={'mac':('Download for Mac','macOS 11 or later · Apple silicon / Intel · .dmg'),'win':('Download for Windows','Windows 10 / 11 (64-bit) · .exe'),'ios':('Add to Home Screen','Safari Share button → “Add to Home Screen”'),'android':('Install the app','Chrome menu → “Install app”'),'other':('Open in your browser','Play right away, no install')},
 d_all='Other devices',d_first='Opening it the first time',d_first_mac='Mac: open the .dmg and drag the app to Applications. The first time, right-click (control-click) the app → Open → Open. If it still won’t open, go to System Settings → Privacy & Security and choose “Open Anyway”.',
 d_first_win='Windows: if you see “Windows protected your PC”, click “More info” → “Run anyway”.',d_why='You see a warning because the apps are not yet signed with Apple or Microsoft developer certificates. The app is the same as the web version and updates automatically.',
 d_ios=['Open <a href="'+APP+'?lang=en">the app page</a> in Safari','Tap the Share button (square with an up arrow)','“Add to Home Screen” → “Add”'],d_android=['Open <a href="'+APP+'?lang=en">the app page</a> in Chrome','Tap “⋮” at the top right','“Install app” or “Add to Home screen”'],
 d_install='Install from your browser',d_install_note='Open the app page in Chrome or Edge (Mac, Windows, Chromebook); an “Install as an app” button appears at the bottom.',d_install_btn='Open the app page',
 crumbs='Home'),
}
def head(t,title,desc,path,alt_path_ja,alt_path_en,jsonld):
    e=html.escape
    return f'''<!doctype html>
<html lang="{t['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path.lstrip('/')}">
<link rel="alternate" hreflang="ja" href="{SITE}{alt_path_ja.lstrip('/')}"><link rel="alternate" hreflang="en" href="{SITE}{alt_path_en.lstrip('/')}"><link rel="alternate" hreflang="x-default" href="{SITE}{alt_path_ja.lstrip('/')}">
<meta name="theme-color" content="#0f1913">
<meta name="robots" content="index,follow,noai,noimageai"><meta name="tdm-reservation" content="1"><meta name="tdm-policy" content="{APP}ai-policy.html">
<meta property="og:type" content="website"><meta property="og:site_name" content="saww audio ecosystem"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}{path.lstrip('/')}"><meta property="og:image" content="{SITE}assets/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="saww audio ecosystem"><meta property="og:locale" content="{'ja_JP' if t['lang']=='ja' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/svg+xml" href="/assets/icon-small.svg"><link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png"><link rel="apple-touch-icon" href="/assets/apple-touch-180.png">
<link rel="stylesheet" href="/assets/site.css?v=2">
<script type="application/ld+json">{json.dumps(jsonld,ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">{'本文へ' if t['lang']=='ja' else 'Skip to content'}</a>
<header class="top"><div class="wrap">
<a class="brand" href="{t['home']}" aria-label="saww audio ecosystem"><img src="/assets/icon.svg" alt="" width="32" height="32"><span>saww<small>AUDIO ECOSYSTEM</small></span></a>
<nav class="links" aria-label="{'メニュー' if t['lang']=='ja' else 'Menu'}">{''.join(f'<a href="{(t["home"]+h) if h.startswith("#") else h}">{e(l)}</a>' for h,l in t['nav'])}<a class="lang keep" href="{t['other_href'] if path in ('/','/en/') else ('/download/' if t['lang']=='en' else '/en/download/')}" hreflang="{t['other']}" lang="{t['other']}">{t['other_label']}</a><a class="btn primary small keep" href="{APP}{'?lang=en' if t['lang']=='en' else ''}">{e(t['open_app'])}</a></nav>
</div></header>
'''
def foot(t):
    return f'''<footer><div class="wrap">
<div><a class="brand" href="{t['home']}"><img src="/assets/icon.svg" alt="" width="32" height="32"><span>saww<small>AUDIO ECOSYSTEM</small></span></a><p style="margin:10px 0 0">{t['foot_tag']}</p><p style="margin:4px 0 0">{t['contact']}：<a href="mailto:info@saw-saww-official.com" style="display:inline;min-height:0">info@saw-saww-official.com</a></p><p style="margin:4px 0 0">© 2026 saw</p></div>
<nav aria-label="{'サイトのリンク' if t['lang']=='ja' else 'Site links'}">{''.join(f'<a href="{h}">{html.escape(l)}</a>' for l,h in t['links'])}</nav>
</div></footer>
<script src="/assets/site.js?v=1" defer></script>
</body></html>
'''
def ld_app(t,url):
    return [{"@context":"https://schema.org","@type":"SoftwareApplication","name":"saww audio ecosystem","alternateName":"SAWW","url":url,"applicationCategory":"MultimediaApplication","applicationSubCategory":"Music","operatingSystem":"Web, macOS, Windows, iOS, Android","inLanguage":["ja","en"],"description":t['desc'],"image":SITE+"assets/og.jpg","screenshot":SITE+"assets/daw-wide.webp",
 "offers":[{"@type":"Offer","name":"FREE","price":"0","priceCurrency":"USD"},{"@type":"Offer","name":"SEMI-PRO","price":"5","priceCurrency":"USD"},{"@type":"Offer","name":"PRO","price":"9.99","priceCurrency":"USD"}],
 "downloadUrl":[DL['mac'],DL['win']],"publisher":{"@type":"Organization","name":"saw","url":SITE,"logo":SITE+"assets/icon-512.png","email":"info@saw-saww-official.com","sameAs":["https://www.instagram.com/saww_audio_ecosystem/","https://www.youtube.com/@sawwaudioecosystem"]}},
 {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in t['faq']]}]
def dl_cards(t,base):
    hrefs={'mac':DL['mac'],'win':DL['win'],'web':APP+('?lang=en' if t['lang']=='en' else ''),'mobile':t['dlhref']+'#mobile'}
    return '<div class="dl">'+''.join(f'<a class="dlc" data-os="{k}" href="{hrefs[k]}"><strong>{ICON[ic]}{html.escape(n)}</strong><span>{html.escape(s)}</span></a>' for k,ic,n,s in t['dlc'])+'</div>'
def page_home(t):
    path=t['home'];e=html.escape
    h=head(t,t['title'],t['desc'],path,'/','/en/',ld_app(t,SITE+path.lstrip('/')))
    apph=APP+('?lang=en' if t['lang']=='en' else '')
    h+=f'''<main id="main">
<section class="hero" aria-labelledby="h1"><div class="wrap">
<div><p class="eyebrow">{t['eyebrow']}</p><h1 id="h1">{t['h1']}</h1><p class="lead">{e(t['lead'])}</p>
<div class="ctas"><a class="btn primary" href="{apph}" data-track="open">{ICON['globe']}{e(t['cta1'])}</a><a class="btn ghost" id="heroDl" href="{t['dlhref']}" data-mac="{DL['mac']}" data-win="{DL['win']}" data-label-mac="{e(t['cta_dl']['mac'])}" data-label-win="{e(t['cta_dl']['win'])}">{ICON['apple'] if False else ''}<span>{e(t['cta_dl']['other'])}</span></a></div>
<p class="note">{e(t['note'])}</p></div>
<div class="mark">{hero_mark()}</div>
</div></section>
<section class="alt" aria-label="{e(t['shot_alt'])}"><div class="wrap"><div class="shots"><img class="shot" src="/assets/daw-wide.webp" width="1440" height="900" alt="{e(t['shot_alt'])}" loading="lazy" decoding="async"><img class="shot phone" src="/assets/daw-phone.webp" width="780" height="1688" alt="{e(t['phone_alt'])}" loading="lazy" decoding="async"></div></div></section>
<section id="features" aria-labelledby="fh"><div class="wrap"><h2 id="fh">{e(t['f_h'])}</h2><p class="sec-lead big">{e(t['f_lead'])}</p>
<div class="grid3">{''.join(f'<article class="card"><div class="num">{n}<small>{e(u)}</small></div><h3>{e(hh)}</h3><p>{e(p)}</p></article>' for ic,n,u,hh,p in t['feats'])}</div></div></section>
<section id="how" class="alt" aria-labelledby="hh"><div class="wrap"><h2 id="hh">{e(t['how_h'])}</h2><ol class="steps">{''.join(f'<li><h3>{e(a)}</h3><p>{e(b)}</p></li>' for a,b in t['steps'])}</ol></div></section>
<section aria-labelledby="wh"><div class="wrap"><h2 id="wh">{e(t['who_h'])}</h2><div class="grid4" style="margin-top:28px">{''.join(f'<article class="card"><div class="ic">{ICON[ic]}</div><h3>{e(a)}</h3><p>{e(b)}</p></article>' for ic,a,b in t['who'])}</div></div></section>
<section id="pricing" class="alt" aria-labelledby="ph"><div class="wrap"><h2 id="ph">{e(t['p_h'])}</h2><p class="sec-lead">{e(t['p_lead'])}</p>
<div class="plans">{''.join(f'<article class="plan{" hi" if hi else ""}"><div class="name">{n}</div><div class="price">{pr}<small>{e(per)}</small></div><ul>{"".join(f"<li>{e(x)}</li>" for x in items)}</ul><a class="btn {"primary" if hi or n=="FREE" else "ghost"} small" href="{apph}{"#plansSection" if n!="FREE" else ""}">{e(btn)}</a></article>' for n,pr,per,items,btn,hi in t['plans'])}</div>
<p class="note">{e(t['p_note'])}</p></div></section>
<section id="download" aria-labelledby="dh"><div class="wrap"><h2 id="dh">{e(t['dl_h'])}</h2><p class="sec-lead">{e(t['dl_lead'])}</p>{dl_cards(t,path)}</div></section>
<section id="faq" class="alt" aria-labelledby="qh"><div class="wrap" style="max-width:860px"><h2 id="qh">{e(t['faq_h'])}</h2>{''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q,a in t['faq'])}</div></section>
</main>
'''
    return h+foot(t)
def page_dl(t):
    e=html.escape;path=t['dlhref']
    ld=[{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":t['crumbs'],"item":SITE+t['home'].lstrip('/')},{"@type":"ListItem","position":2,"name":t['d_h1'],"item":SITE+path.lstrip('/')}]},ld_app(t,SITE+t['home'].lstrip('/'))[0]]
    h=head(t,t['d_title'],t['d_desc'],path,'/download/','/en/download/',ld)
    auto=json.dumps({k:[v[0],v[1]] for k,v in t['d_auto'].items()},ensure_ascii=False)
    links=json.dumps({'mac':DL['mac'],'win':DL['win'],'ios':'#mobile','android':'#mobile','other':APP+('?lang=en' if t['lang']=='en' else '')})
    h+=f'''<main id="main">
<section class="hero" aria-labelledby="h1" style="padding-bottom:40px"><div class="wrap" style="grid-template-columns:minmax(0,1fr)">
<div><p class="eyebrow">DOWNLOAD</p><h1 id="h1">{e(t['d_h1'])}</h1><p class="lead">{e(t['d_lead'])}</p>
<div class="ctas"><a class="btn primary" id="autoBtn" href="{APP}" style="min-height:64px;padding:16px 32px;font-size:18px" data-auto='{e(auto)}' data-links='{e(links)}'><span id="autoLabel">{e(t['d_auto']['other'][0])}</span></a><a class="btn ghost" href="{APP}{'?lang=en' if t['lang']=='en' else ''}">{ICON['globe']}{e(t['cta1'])}</a></div>
<p class="note" id="autoSub">{e(t['d_auto']['other'][1])}</p></div></div></section>
<section class="alt" aria-labelledby="ah"><div class="wrap"><h2 id="ah">{e(t['d_all'])}</h2>{dl_cards(t,path)}</div></section>
<section aria-labelledby="fh"><div class="wrap" style="max-width:860px"><h2 id="fh">{e(t['d_first'])}</h2><p>{e(t['d_first_mac'])}</p><p>{e(t['d_first_win'])}</p><p class="note">{e(t['d_why'])}</p></div></section>
<section id="mobile" class="alt" aria-labelledby="mh"><div class="wrap"><h2 id="mh">iPhone・iPad / Android</h2><div class="grid3" style="margin-top:20px">
<article class="card"><div class="ic">{ICON['apple']}</div><h3>iPhone・iPad</h3><ol style="margin:0;padding-left:1.2em;color:var(--sub)">{''.join(f'<li>{x}</li>' for x in t['d_ios'])}</ol></article>
<article class="card"><div class="ic">{ICON['phone']}</div><h3>Android</h3><ol style="margin:0;padding-left:1.2em;color:var(--sub)">{''.join(f'<li>{x}</li>' for x in t['d_android'])}</ol></article>
<article class="card"><div class="ic">{ICON['globe']}</div><h3>{e(t['d_install'])}</h3><p>{e(t['d_install_note'])}</p><p style="margin-top:14px"><a class="btn primary small" id="installBtn" href="{APP}{'?lang=en' if t['lang']=='en' else ''}">{e(t['d_install_btn'])}</a></p></article>
</div></div></section>
</main>
'''
    return h+foot(t)
out={'index.html':page_home(T['ja']),'en/index.html':page_home(T['en']),'download/index.html':page_dl(T['ja']),'en/download/index.html':page_dl(T['en'])}
for p,s in out.items():
    os.makedirs(os.path.dirname(os.path.join(ROOT,p)) or ROOT,exist_ok=True);open(os.path.join(ROOT,p),'w',encoding='utf-8').write(s)
sm=['<?xml version="1.0" encoding="UTF-8"?>','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for ja,en in (('','en/'),('download/','en/download/')):
    for u in (ja,en):
        sm.append(f'<url><loc>{SITE}{u}</loc><lastmod>{FACTS["updated"]}</lastmod><xhtml:link rel="alternate" hreflang="ja" href="{SITE}{ja}"/><xhtml:link rel="alternate" hreflang="en" href="{SITE}{en}"/></url>')
for u in ('audio-ecosystem/','audio-ecosystem/app.html','audio-ecosystem/credits.html','audio-ecosystem/privacy.html'):sm.append(f'<url><loc>{SITE}{u}</loc><lastmod>{FACTS["updated"]}</lastmod></url>')
sm.append('</urlset>')
open(os.path.join(ROOT,'sitemap.xml'),'w').write('\n'.join(sm)+'\n')
print('built',list(out))
