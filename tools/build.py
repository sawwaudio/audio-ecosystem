#!/usr/bin/env python3
"""saww audio ecosystem の紹介サイト（https://sawwaudio.github.io/）v2。2026-12-05。
python3 tools/build.py → index.html・en/index.html・download/index.html・en/download/index.html・sitemap.xml
- 音の形（assets/v/*.mp4）：実録音の声から描いた形の動画（latest52 の make_variety.py --shapes と同じ描き方・文字なし・720×720）。音あり（押すと鳴る）。クレジットは STAGE に。
- YouTube：押すまで読み込まない（youtube-nocookie）。サムネイルは i.ytimg.com。
- 数字（録音の本数など）は FACTS。効能はうたわない。"""
import json,os,html,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE='https://sawwaudio.github.io/';APP=SITE+'audio-ecosystem/'
REL='https://github.com/sawwaudio/audio-ecosystem/releases/latest/download/'
FACTS=dict(recs=165,inst_kinds=50,inst_samples=275,pedals=100,loops=6,updated='2026-12-05')
DL=dict(mac=REL+'saww-audio-ecosystem-mac.dmg',win=REL+'saww-audio-ecosystem-windows-setup.exe')
YT_CH='https://www.youtube.com/@sawwaudioecosystem';IG='https://www.instagram.com/saww_audio_ecosystem/'
PL_JA='https://www.youtube.com/playlist?list=PLY0ansQd9b3w';PL_EN='https://www.youtube.com/playlist?list=PLfeDIL4Z0C6g'
# 姉妹アプリ sound archeology（2026-12-08）
SA='https://sawwaudio.github.io/sound-archeology/'
SA_UTM='utm_source=sae_site&utm_medium=referral&utm_campaign=sister'
SA_HOME_JA=SA+'home.html?'+SA_UTM; SA_HOME_EN=SA+'en/home.html?'+SA_UTM
e=html.escape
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
ICON['check']='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
ICON['play']='<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7 4.5v15l13-7.5z"/></svg>'
ICON['speaker']='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11"/></svg>'
ICON['arrow']='<svg class="ar" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
ICON['yt']='<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2 26 26 0 0 0 2 12a26 26 0 0 0 .4 4.8 2.5 2.5 0 0 0 1.8 1.8c1.6.4 7.8.4 7.8.4s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8A26 26 0 0 0 22 12a26 26 0 0 0-.4-4.8zM10 15V9l5.2 3z"/></svg>'
ICON['ig']='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.2" cy="6.8" r="1" fill="currentColor"/></svg>'
# ───────── 音の形（ステージ） ─────────
STAGE=[ # (file, 名前ja, 場所ja, 名前en, 場所en, クレジット)
 ('humpback','ザトウクジラの歌','米国カリフォルニア州沖の深海','Humpback whale song','Deep sea off California, USA','<a href="https://freesound.org/people/MBARI_MARS/sounds/496870/">MBARI_MARS</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>'),
 ('loon','ハシグロアビの声','米国ウィスコンシン州','Common loon','Wisconsin, USA','<a href="https://freesound.org/people/nicStage/sounds/432605/">nicStage</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>'),
 ('nightingale','ナイチンゲールの歌','フランス・ヴァンデ県','Nightingale','Vendée, France','<a href="https://freesound.org/people/bruno.auzet/sounds/852685/">bruno.auzet</a> · CC0 1.0'),
 ('wolf','オオカミの遠吠え','フランス・ヴェルコールの森','Wolves howling','Vercors forest, France','<a href="https://freesound.org/people/Sacha.Julien/sounds/762242/">Sacha.Julien</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>'),
 ('elk','エルクの鳴き声','イエローストーン国立公園','Elk bugle','Yellowstone National Park, USA','<a href="https://www.nps.gov/yell/learn/photosmultimedia/sounds-elk.htm">NPS / Neal Herbert</a> · Public domain'),
]
# ───────── YouTube のショート（公開済みのもの） ─────────
REELS=[ # (id, 型ja, 題ja, 型en, 題en)
 ('Ay8-cxPYFaA','遅くすると','コウモリの声を20分の1の速さにすると','SLOWED DOWN','A bat’s call, 20× slower'),
 ('o51Jg9EaXAY','聞いたことない音','凍った湖が「歌う」音','UNHEARD SOUNDS','A frozen lake that “sings”'),
 ('ODagCCZT7p4','ビート','キツツキの音だけでビートを作ると','BEAT','A beat made only from a woodpecker'),
 ('urCYpLZ6J6I','エフェクター','キツツキをエフェクターに通すと','THROUGH PEDALS','A woodpecker through effect pedals'),
 ('ob-o72tH5po','聞いたことない音','ほかの鳥の声をまねする鳥','UNHEARD SOUNDS','A bird that copies other birds'),
 ('fko_2tHWBJY','聞いたことない音','海の中のパチパチ音の正体','UNHEARD SOUNDS','Crackling under the sea'),
]
T={
'ja':dict(lang='ja',other='en',other_label='EN',other_href='/en/',home='/',dlhref='/download/',
 title='公式サイト｜saww audio ecosystem — 自然の音を、楽器のように鳴らすアプリ',
 desc=f'本物の自然の録音（鳥・虫・カエル・クジラ・雨）{FACTS["recs"]} 本と、実際に録音された楽器 {FACTS["inst_kinds"]} 種を重ね、ペダル・ルーパー・DAW で曲にする。ブラウザーで無料ではじめられ、Mac・Windows のアプリもあります。',
 nav=[('#shape','音の形'),('#features','できること'),('#watch','動画'),('#pricing','料金'),('#sister','姉妹アプリ'),('/download/','ダウンロード')],
 eyebrow='NATURE AS AN INSTRUMENT',h1='<span class="nb">自然の音を、</span><span class="nb">楽器のように</span><span class="nb">鳴らす。</span>',
 lead=f'鳥、虫、カエル、クジラ、雨。世界中で録られた本物の自然の音 {FACTS["recs"]} 本を、実際に録音された楽器と重ねて、あなたの曲にする。',
 dl_default=('ダウンロード','/download/'),dl_mac='Mac 版をダウンロード',dl_win='Windows 版をダウンロード',dl_mobile='アプリとして入れる',open_web='ブラウザーで開く',
 note='無料・登録なし。Mac・Windows・iPhone・Android・ブラウザーで。',plats=('Mac','Windows','iPhone','Android'),
 stage_k='THE SHAPE OF SOUND',stage_p='声の高さと倍音が、生き物ごとにちがう形を描きます。映像は、その録音の波だけから描いたものです。',sound_on='音を出す',sound_off='音を止める',stage_head='音の形',
 stats=[(f'{FACTS["recs"]}','本の実録音'),(f'{FACTS["inst_kinds"]}','種の実録音の楽器'),(f'{FACTS["pedals"]}','種類のペダル'),(f'{FACTS["loops"]}ch','ルーパー'),('0','合成の鳴き声')],
 f_k='WHAT YOU CAN DO',f_h='本物の自然の音だけで、曲を作る。',f_lead='合成の鳴き声は使いません。どの音も、だれが・どこで・いつ録ったかがわかる実録音です。',
 feats=[('provenance','一つひとつの音に、出どころがある。',f'{FACTS["recs"]} 本すべての録音に、録った人・録音地・録音日・ライセンスを表示します。書き出したファイルのクレジットには、原本ファイルの SHA-256 まで添えます。',['CC0・パブリックドメイン・クリエイティブ・コモンズの録音だけ','書き出すと、使った録音のクレジットが自動で付く','録った人のほかの録音へのリンク付き']),
  ('img:daw-wide.webp','並べて、重ねて、曲にする。','自然の録音、実録音の楽器、ルーパー、いま鳴っている音を録ったもの。トラックに並べて、切って、重ねて、WAV で書き出せる DAW を備えています。',['移動・分割・フェード・ループ・逆再生・ピッチ','元に戻す 100 手、この端末に自動保存','パソコンでもスマホでも']),
  ('img:pedals-ja.webp','100 種類のペダルで、響きを変える。','鳥の声に深いリバーブを、雨にゆらぐコーラスを。リバーブ・ディレイ・シマー・フリーズなど 100 種類のペダルと、6 チャンネルのルーパーで、自然の音を楽器に変えます。',['マルチリバーブは最大 3 台を同時に','ルーパーは 6 チャンネル','急に大きな音にならないよう、出口で音割れを防ぐ']),
  ('img:daw-phone.webp','ポケットの中の森。',f'ハープ・カリンバ・ヴァイオリン・フルートなど {FACTS["inst_samples"]} の楽器の音が、自然の音に合わせて自動で演奏します。一度鳴らした音は端末に残り、電波のない場所でも鳴ります。',['楽器ごとに鳴る頻度と長さを調整','オフラインでも動く','iPhone・Android のホーム画面に追加できる'])],
 w_k='WATCH',w_h='見て、聴いてみる。',w_lead='SAE で作った自然の音のショート動画を、YouTube と Instagram で毎日出しています。押すと再生します（YouTube が読み込まれます）。',
 pl=[('音の形（日本語）',PL_JA),('The Shape of Sound（English）',PL_EN),('YouTube チャンネル',YT_CH)],
 soc=[('yt','YouTube','@sawwaudioecosystem · ショートと再生リスト',YT_CH),('ig','Instagram','@saww_audio_ecosystem · 毎日のリール',IG)],
 r_k='FOR EVERYONE',r_h='聴く人にも、作る人にも。',roles=[('ear','聴く','仕事や読書のそばで、世界の森や水辺の音を流しっぱなしに。'),('wave','曲を作る','実録音の自然と楽器で、アンビエントやサウンドスケープを。'),('film','動画を作る','縦長のリール動画を、クレジット付きでそのまま書き出し。'),('mic','録る','自分の録音を送って、ライブラリに加わる「録音プログラム」。')],
 p_k='PRICING',p_h='まずは無料で。',p_lead='いつでも始めて、いつでも解約できます。',
 plans=[('FREE','$0','ずっと無料',['アカウントなしで使える','自然の音と楽器を鳴らす','ペダル 2 種（マルチリバーブ・マルチコーラス）','リール動画の書き出し'],'無料で開く',False,None),
  ('SEMI-PRO','US$5','/ 月（年額 US$50）',['すべての録音','ミキサー・FX・トラック','ペダル 5 種（＋デジタルディレイ・フェイザー・トレモロ）','リール動画の書き出し','姉妹アプリ sound archeology でも使える'],'くわしく見る',False,None),
  ('PRO','US$9.99','/ 月',['SEMI-PRO のすべて','100 種類すべてのペダル','DAW・サンプラー','音声ファイルの書き出し（WAV・AIFF）','姉妹アプリ sound archeology でも使える'],'くわしく見る',True,'いちばん人気')],
 p_note='価格は税込み。お支払いは Stripe。2026 年 12 月 31 日までは年末の無料開放中です（音声ファイルの書き出しは PRO）。',
 d_k='DOWNLOAD',d_h='どこでも鳴らせる。',d_lead='ブラウザーならインストールなしで。いつも使うなら、アプリにしておくと Dock やタスクバーからすぐ開けます。',
 dlc=[('mac','apple','Mac','macOS 11 以降 · Apple シリコン / Intel','.dmg'),('win','win','Windows','Windows 10・11 · 64 ビット','.exe'),('web','globe','ブラウザー','Chrome・Edge・Safari・Firefox','インストール不要'),('ios','apple','iPhone・iPad','Safari で開いて「ホーム画面に追加」','ホーム画面'),('android','phone','Android','Chrome で「アプリをインストール」','ホーム画面')],
 faq_h='よくある質問',
 faq=[('無料で使えますか？','はい。アカウントなしで、自然の音と楽器を鳴らし、ペダル 2 種を使い、リール動画を書き出せます。すべての録音は SEMI-PRO から、100 種類すべてのペダル・DAW・音声ファイルの書き出しは PRO です。'),
  ('本物の録音ですか？',f'はい。{FACTS["recs"]} 本すべてが実際の野外録音で、合成した鳴き声は使っていません。録った人・録音地・録音日・ライセンスはアプリのクレジットで確認できます。'),
  ('書き出した音を自分の作品に使えますか？','書き出すと、使った録音のクレジットが自動で付きます。録音ごとのライセンス（CC0・パブリックドメイン・クリエイティブ・コモンズ）に従って使ってください。クレジットの表記が要る録音もあります。'),
  ('電波がない場所でも使えますか？','一度鳴らした音は端末に保存されるので、次からはオフラインでも鳴ります。最初の 1 回だけ接続が必要です。'),
  ('「音の形」の映像はどうやって作っていますか？','録音の波を、「いま」と「少し前」の 2 つの軸に描いた図（位相の図）です。声の高さと倍音で形が決まり、絵を足したり音を加工したりはしていません。'),
  ('Mac・Windows のアプリで警告が出るのはなぜですか？','いまはまだ Apple・Microsoft の開発者の署名を付けていないためです。開き方はダウンロードのページに書いています。')],
 final_h='自然を、あなたの楽器に。',final_p='登録なしで、いますぐ鳴らせます。',
 foot_tag='自然の音を、楽器のように鳴らす。',foot_cols=[('アプリ',[('ブラウザーで開く',APP),('ダウンロード','/download/'),('Mac 版','/download/mac/'),('Windows 版','/download/windows/')]),('見る',[('YouTube',YT_CH),('音の形（再生リスト）',PL_JA),('Instagram',IG)]),('姉妹アプリ',[('sound archeology',SA_HOME_JA),('名曲を実録の楽器で鳴らす',SA_HOME_JA)]),('情報',[('クレジット',APP+'credits.html'),('プライバシーポリシー',APP+'privacy.html'),('特定商取引法に基づく表記',APP+'legal.html'),('お問い合わせ','mailto:info@saw-saww-official.com')])],
 # ダウンロードのページ
 d_title='ダウンロード｜saww audio ecosystem 公式サイト（Mac・Windows・iPhone・Android）',d_desc='saww audio ecosystem を Mac・Windows のアプリとして入れる。iPhone・Android はホーム画面に追加。ブラウザーならインストール不要。',
 d_h1='ダウンロード',d_lead2='あなたの端末に合わせたボタンを出しています。',
 d_auto={'mac':('Mac 版をダウンロード','macOS 11 以降 · Apple シリコン / Intel · .dmg'),'win':('Windows 版をダウンロード','Windows 10・11（64 ビット）· .exe'),'ios':('ホーム画面に追加する','Safari の共有ボタン → 「ホーム画面に追加」'),'android':('アプリとして入れる','Chrome のメニュー → 「アプリをインストール」'),'other':('ブラウザーで開く','インストールなしで、そのまま鳴らせます')},
 d_all='ほかの端末',d_first='初めて開く時',d_first_mac='Mac：ダウンロードした .dmg を開き、アプリを「アプリケーション」へ。最初の 1 回は、アプリを右クリック（control＋クリック）→「開く」→「開く」。開けない時は「システム設定」→「プライバシーとセキュリティ」の「このまま開く」。',
 d_first_win='Windows：「Windows によって PC が保護されました」と出たら「詳細情報」→「実行」。',d_why='警告が出るのは、まだ Apple・Microsoft の開発者の署名を付けていないためです。中身は Web 版と同じで、更新は自動で届きます。',
 d_ios=['Safari で <a href="'+APP+'">アプリのページ</a>を開く','下の共有ボタン（四角から上向きの矢印）を押す','「ホーム画面に追加」→「追加」'],d_android=['Chrome で <a href="'+APP+'">アプリのページ</a>を開く','右上の「︙」を押す','「アプリをインストール」または「ホーム画面に追加」'],
 d_install='パソコンのブラウザーから',d_install_note='Chrome・Edge（Mac・Windows・Chromebook）でアプリのページを開くと、いちばん下に「アプリとして入れる」ボタンが出ます。',d_install_btn='アプリのページを開く',crumbs='ホーム'),
'en':dict(lang='en',other='ja',other_label='日本語',other_href='/',home='/en/',dlhref='/en/download/',
 title='Official site｜saww audio ecosystem — play real nature recordings like instruments',
 desc=f'Layer {FACTS["recs"]} real field recordings of birds, insects, frogs, whales and rain with {FACTS["inst_kinds"]} real recorded instruments, then shape them into tracks with pedals, a looper and a DAW. Free in your browser, with apps for Mac and Windows.',
 nav=[('#shape','Shape of sound'),('#features','Features'),('#watch','Watch'),('#pricing','Pricing'),('#sister','Sister app'),('/en/download/','Download')],
 eyebrow='NATURE AS AN INSTRUMENT',h1='<span class="nb">Play nature</span> <span class="nb">like an instrument.</span>',
 lead=f'Birds, insects, frogs, whales, rain. Layer {FACTS["recs"]} real field recordings from around the world with real recorded instruments, and turn them into your own music.',
 dl_default=('Download','/en/download/'),dl_mac='Download for Mac',dl_win='Download for Windows',dl_mobile='Install the app',open_web='Open in your browser',
 note='Free, no sign-up. Mac, Windows, iPhone, Android and the web.',plats=('Mac','Windows','iPhone','Android'),
 stage_k='THE SHAPE OF SOUND',stage_p='Pitch and overtones give every voice its own shape. Each picture is drawn only from the recording’s waveform.',sound_on='Sound on',sound_off='Sound off',stage_head='Shape of sound',
 stats=[(f'{FACTS["recs"]}','field recordings'),(f'{FACTS["inst_kinds"]}','real instruments'),(f'{FACTS["pedals"]}','effect pedals'),(f'{FACTS["loops"]}ch','looper'),('0','synthesized calls')],
 f_k='WHAT YOU CAN DO',f_h='Make music from real nature only.',f_lead='No synthesized animal calls. Every sound is a real recording — with who recorded it, where and when.',
 feats=[('provenance','Every sound has a source.',f'All {FACTS["recs"]} recordings show their recordist, location, date and license. Exported credits even include the SHA-256 of the original file.',['Only CC0, public domain and Creative Commons recordings','Credits added automatically when you export','Links to more recordings by the same recordist']),
  ('img:daw-wide.webp','Arrange, layer, make a track.','Nature recordings, real instruments, looper takes and live recordings of what you are playing. Place them on tracks, cut, layer and export WAV with the built-in DAW.',['Move, split, fade, loop, reverse, pitch','100 undo steps, autosaved on your device','On computers and phones']),
  ('img:pedals-en.webp','Change the space with 100 pedals.','Deep reverb on birdsong, a drifting chorus on rain. Reverbs, delays, shimmer, freeze and more — 100 pedals and a six-channel looper turn nature into an instrument.',['Up to 3 Multi reverbs at once','Six-channel looper','An output limiter prevents clipping']),
  ('img:daw-phone.webp','A forest in your pocket.',f'{FACTS["inst_samples"]} samples of harp, kalimba, violin, flute and more play along with nature automatically. Sounds you have played stay on your device and work offline.',['Set how often and how long each instrument plays','Works offline','Add it to your iPhone or Android home screen'])],
 w_k='WATCH',w_h='Watch and listen.',w_lead='We post nature-sound shorts made with SAE every day on YouTube and Instagram. Tap to play (loads YouTube).',
 pl=[('The Shape of Sound',PL_EN),('音の形 (Japanese)',PL_JA),('YouTube channel',YT_CH)],
 soc=[('yt','YouTube','@sawwaudioecosystem · shorts and playlists',YT_CH),('ig','Instagram','@saww_audio_ecosystem · daily reels',IG)],
 r_k='FOR EVERYONE',r_h='For listeners and makers.',roles=[('ear','Listen','Let the world’s forests and waters play while you work or read.'),('wave','Compose','Ambient and soundscapes from real nature and instruments.'),('film','Make videos','Export vertical reels with credits, ready to post.'),('mic','Record','Send your own recordings and join the library.')],
 p_k='PRICING',p_h='Start free.',p_lead='Upgrade any time, cancel any time.',
 plans=[('FREE','$0','forever',['No account needed','Play nature and instruments','2 pedals (Multi reverb, Multi chorus)','Reel video export'],'Open free',False,None),
  ('SEMI-PRO','US$5','/ month (US$50 / year)',['Every recording','Mixer, FX and tracks','5 pedals (+ Digital delay, Phaser, Tremolo)','Reel video export','Also works in the sister app sound archeology'],'See details',False,None),
  ('PRO','US$9.99','/ month',['Everything in SEMI-PRO','All 100 pedals','DAW and sampler','Audio file export (WAV, AIFF)','Also works in the sister app sound archeology'],'See details',True,'MOST POPULAR')],
 p_note='Prices include tax. Payments by Stripe. Everything is open for free until Dec 31, 2026 (audio file export needs PRO).',
 d_k='DOWNLOAD',d_h='Play it anywhere.',d_lead='No install needed in the browser. If you use it often, install the app and open it from your Dock or taskbar.',
 dlc=[('mac','apple','Mac','macOS 11+ · Apple silicon / Intel','.dmg'),('win','win','Windows','Windows 10 / 11 · 64-bit','.exe'),('web','globe','Browser','Chrome, Edge, Safari, Firefox','No install'),('ios','apple','iPhone & iPad','Open in Safari → “Add to Home Screen”','Home Screen'),('android','phone','Android','Chrome → “Install app”','Home Screen')],
 faq_h='FAQ',
 faq=[('Is it free?','Yes. Without an account you can play nature and instruments, use 2 pedals and export reel videos. Every recording comes with SEMI-PRO; all 100 pedals, the DAW and audio file export come with PRO.'),
  ('Are the recordings real?',f'Yes. All {FACTS["recs"]} are real field recordings — no synthesized calls. The recordist, location, date and license of each are listed in the app’s credits.'),
  ('Can I use exports in my own work?','Exports include credits for every recording used. Follow each recording’s license (CC0, public domain or Creative Commons); some require attribution.'),
  ('Does it work offline?','Sounds you have played are kept on your device, so they play offline afterwards. You need a connection the first time.'),
  ('How are the “shape of sound” videos made?','Each picture plots the recording’s waveform against itself a moment earlier (a phase portrait). Pitch and overtones decide the shape; nothing is drawn by hand and the audio is not processed.'),
  ('Why does my Mac or PC show a warning?','The apps are not yet signed with Apple or Microsoft developer certificates. The download page explains how to open them.')],
 final_h='Make nature your instrument.',final_p='No sign-up. Start playing right now.',
 foot_tag='Play nature like an instrument.',foot_cols=[('App',[('Open in browser',APP+'?lang=en'),('Download','/en/download/'),('Mac','/download/mac/'),('Windows','/download/windows/')]),('Watch',[('YouTube',YT_CH),('The Shape of Sound',PL_EN),('Instagram',IG)]),('Sister app',[('sound archeology',SA_HOME_EN),('Play public-domain masterpieces',SA_HOME_EN)]),('About',[('Credits',APP+'credits.html'),('Privacy',APP+'privacy.html'),('Legal notice (Japan)',APP+'legal.html'),('Contact','mailto:info@saw-saww-official.com')])],
 d_title='Download｜saww audio ecosystem official site — Mac, Windows, iPhone, Android',d_desc='Install saww audio ecosystem as a Mac or Windows app, or add it to your iPhone or Android home screen. No install needed in the browser.',
 d_h1='Download',d_lead2='We picked the right button for your device.',
 d_auto={'mac':('Download for Mac','macOS 11 or later · Apple silicon / Intel · .dmg'),'win':('Download for Windows','Windows 10 / 11 (64-bit) · .exe'),'ios':('Add to Home Screen','Safari Share button → “Add to Home Screen”'),'android':('Install the app','Chrome menu → “Install app”'),'other':('Open in your browser','Play right away, no install')},
 d_all='Other devices',d_first='Opening it the first time',d_first_mac='Mac: open the .dmg and drag the app to Applications. The first time, right-click (control-click) the app → Open → Open. If it still won’t open, go to System Settings → Privacy & Security and choose “Open Anyway”.',
 d_first_win='Windows: if you see “Windows protected your PC”, click “More info” → “Run anyway”.',d_why='You see a warning because the apps are not yet signed with Apple or Microsoft developer certificates. The app is the same as the web version and updates automatically.',
 d_ios=['Open <a href="'+APP+'?lang=en">the app page</a> in Safari','Tap the Share button (square with an up arrow)','“Add to Home Screen” → “Add”'],d_android=['Open <a href="'+APP+'?lang=en">the app page</a> in Chrome','Tap “⋮” at the top right','“Install app” or “Add to Home screen”'],
 d_install='From your computer’s browser',d_install_note='Open the app page in Chrome or Edge (Mac, Windows, Chromebook); an “Install as an app” button appears at the bottom.',d_install_btn='Open the app page',crumbs='Home'),
}
def app_url(t):return APP+('?lang=en' if t['lang']=='en' else '')
def dl_json(t):
    return e(json.dumps({'mac':[DL['mac'],t['dl_mac']],'win':[DL['win'],t['dl_win']],'ios':[t['dlhref']+'#mobile',t['dl_mobile']],'android':[t['dlhref']+'#mobile',t['dl_mobile']],'other':[t['dlhref'],t['dl_default'][0]]},ensure_ascii=False))
def head(t,title,desc,path,ja,en,ld):
    return f'''<!doctype html>
<html lang="{t['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path.lstrip('/')}">
<link rel="alternate" hreflang="ja" href="{SITE}{ja.lstrip('/')}"><link rel="alternate" hreflang="en" href="{SITE}{en.lstrip('/')}"><link rel="alternate" hreflang="x-default" href="{SITE}{ja.lstrip('/')}">
<meta name="theme-color" content="#07090a"><meta name="color-scheme" content="dark">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1,noai,noimageai"><meta name="tdm-reservation" content="1"><meta name="tdm-policy" content="{APP}ai-policy.html">
<meta property="og:type" content="website"><meta property="og:site_name" content="saww audio ecosystem"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}{path.lstrip('/')}"><meta property="og:image" content="{SITE}assets/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="saww audio ecosystem"><meta property="og:locale" content="{'ja_JP' if t['lang']=='ja' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="/assets/bricolage.woff2" as="font" type="font/woff2" crossorigin><link rel="icon" type="image/svg+xml" href="/assets/icon-site-small.svg"><link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-site-32.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png?v=site"><meta name="apple-mobile-web-app-title" content="{'SAWW 公式サイト' if t['lang']=='ja' else 'SAWW site'}">
<link rel="preconnect" href="https://i.ytimg.com" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v=3">
<script type="application/ld+json">{json.dumps(ld,ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">{'本文へ' if t['lang']=='ja' else 'Skip to content'}</a>
<header class="top"><div class="wrap">
<a class="brand" href="{t['home']}" aria-label="saww audio ecosystem"><img src="/assets/icon-site.svg" alt="" width="30" height="30"><span class="bname"><b>saww audio ecosystem</b><em class="site-tag">{'公式サイト' if t['lang']=='ja' else 'Official site'}</em></span></a>
<nav class="links" aria-label="{'メニュー' if t['lang']=='ja' else 'Menu'}">{''.join(f'<a href="{(t["home"]+h) if h.startswith("#") else h}">{e(l)}</a>' for h,l in t['nav'])}<span class="langsw keep" role="group" aria-label="Language / 言語">{''.join(f'<a class="keep" data-lsw href="{h}" hreflang="{c}" lang="{c}"'+(' aria-current="true"' if c==t['lang'] else '')+f'>{l}</a>' for c,l,h in (('ja','日本語',('/' if path in ('/','/en/') else '/download/')),('en','EN',('/en/' if path in ('/','/en/') else '/en/download/'))))}</span><a class="btn primary small keep" data-keeplabel data-dl="{dl_json(t)}" href="{t['dlhref']}"><span class="t">{e(t['dl_default'][0])}</span></a></nav>
</div></header>
'''
def foot(t):
    cols=''.join(f'<div><h4>{e(h)}</h4><nav>{"".join(f"<a href=\"{u}\">{e(l)}</a>" for l,u in ls)}</nav></div>' for h,ls in t['foot_cols'])
    return f'''<footer><div class="wrap">
<div><a class="brand" href="{t['home']}"><img src="/assets/icon-site.svg" alt="" width="30" height="30"><span>saww<small>AUDIO ECOSYSTEM</small></span></a><p style="margin:14px 0 4px">{e(t['foot_tag'])}</p><p style="margin:0;color:var(--dim)">© 2026 saw</p></div>
{cols}
</div></footer>
<script src="/assets/site.js?v=3" defer></script>
</body></html>
'''
def ld_app(t,url):
    return [{"@context":"https://schema.org","@type":"SoftwareApplication","name":"saww audio ecosystem","alternateName":"SAWW","url":url,"applicationCategory":"MultimediaApplication","applicationSubCategory":"Music","operatingSystem":"Web, macOS, Windows, iOS, Android","inLanguage":["ja","en"],"description":t['desc'],"image":SITE+"assets/og.jpg","screenshot":SITE+"assets/daw-wide.webp",
 "offers":[{"@type":"Offer","name":"FREE","price":"0","priceCurrency":"USD"},{"@type":"Offer","name":"SEMI-PRO","price":"5","priceCurrency":"USD"},{"@type":"Offer","name":"PRO","price":"9.99","priceCurrency":"USD"}],
 "downloadUrl":[DL['mac'],DL['win']],"publisher":{"@type":"Organization","name":"saw","url":SITE,"logo":SITE+"assets/icon-site-512.png","email":"info@saw-saww-official.com","sameAs":[IG,YT_CH]}},
 {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in t['faq']]}]
def video_ld(t):
    return [{"@context":"https://schema.org","@type":"VideoObject","name":(n if t['lang']=='ja' else ne),"description":(t['stage_p']),"thumbnailUrl":SITE+f"assets/v/{f}.webp","contentUrl":SITE+f"assets/v/{f}.mp4","uploadDate":"2026-12-05","duration":"PT12S"} for f,n,p,ne,pe,c in STAGE]
def dl_cards(t):
    hrefs={'mac':DL['mac'],'win':DL['win'],'web':app_url(t),'ios':t['dlhref']+'#mobile','android':t['dlhref']+'#mobile'}
    return '<div class="dl">'+''.join(f'<a class="dlc" data-os="{k}" href="{hrefs[k]}">{ICON[ic]}<strong>{e(n)}</strong><span>{e(s)}</span><span class="tag">{e(tg)}</span></a>' for k,ic,n,s,tg in t['dlc'])+'</div>'

# 生き物の声の「音の形」ショート（2026-12-06 オーナー「写真入れるの下手すぎ…ショート動画で作ってる感じのやつ参考にして入れて」）
# 写真はやめて、ショートと同じ縦の映像（音の形）を 4 本、横に並べる。見えている間だけ再生（音なし）。
RAIL=[('salt_wolf','オオカミの遠吠えで塩が模様を描くと','What salt does to a wolf howl','Sacha.Julien · CC BY 4.0','https://freesound.org/people/Sacha.Julien/'),
 ('water_loon-1','ハシグロアビの声で水面が揺れると','A loon call on the water','nicStage · CC BY 4.0','https://freesound.org/people/nicStage/'),
 ('phase_howler-belize','ホエザルの声を形にすると','What howler monkeys look like','RTB45 · CC BY 4.0','https://freesound.org/people/RTB45/'),
 ('print_lyrebird','コトドリの歌の声紋を描くと','A lyrebird song’s voiceprint','samarobryn · CC0 1.0','https://freesound.org/people/samarobryn/')]
def rail(t):
    ja=t['lang']=='ja';L='ja' if ja else 'en'
    items=''.join(f'<figure class="sr"><video src="/assets/s/{L}_{k}.mp4" poster="/assets/s/{L}_{k}.webp" muted loop playsinline preload="none" aria-label="{e(tj if ja else te)}"></video><figcaption><span>{"録音" if ja else "Recording"}: <a href="{u}" rel="noopener">{e(c)}</a></span></figcaption></figure>' for k,tj,te,c,u in RAIL)
    head='ショートでも、生き物の声を形にしています。' if ja else 'Our shorts turn animal calls into shapes.'
    more=f'<a class="sr-more" href="{PL_JA if ja else PL_EN}" rel="noopener">{"再生リストを見る" if ja else "Watch the playlist"}</a>'
    return f'<section class="srail" aria-label="{e(head)}"><div class="wrap"><div class="sr-head"><p class="il-line">{e(head)}</p>{more}</div><div class="sr-row">{items}</div></div></section>'


# 姉妹アプリ sound archeology（2026-12-08 オーナー「姉妹アプリ作った…saeのサイトとかアプリに導線作りたい」）
def sister(t):
    ja=t['lang']=='ja'
    app=SA+'?lang='+('ja' if ja else 'en')+'&'+SA_UTM
    home=SA_HOME_JA if ja else SA_HOME_EN
    h='名曲で遊ぶなら、sound archeology。' if ja else 'For the classics, there’s sound archeology.'
    p=('同じ作り手の姉妹アプリです。ハイドン、モーツァルト、サティ、ドビュッシー、日本の歌。著作権の切れた名曲を、実際に録音された楽器の音で鳴らし、変えて、重ねて、動画にできます。' if ja else
       'Our sister app, by the same maker. Haydn, Mozart, Satie, Debussy and Japanese songs: public-domain masterpieces played on real recorded instruments, which you can change, layer and turn into videos.')
    facts=(('219','曲'),('29','種の実録の楽器'),('100','種類のエフェクター')) if ja else (('219','pieces'),('29','real recorded instruments'),('100','effects'))
    plan='SEMI-PRO・PRO は共通。saww audio ecosystem で契約すると、sound archeology でもそのまま使えます。' if ja else 'SEMI-PRO and PRO are shared: subscribe in saww audio ecosystem and they work in sound archeology too.'
    fx=''.join(f'<li><b>{a}</b><span>{e(b)}</span></li>' for a,b in facts)
    return f'''<section id="sister" class="sister" aria-labelledby="sih"><div class="wrap"><div class="sis">
<div class="sis-copy"><p class="sis-from"><img src="{SA}logo-mark.svg" alt="" width="40" height="40">{"姉妹アプリ" if ja else "Sister app"}</p>
<h2 id="sih">{e(h)}</h2><p class="sis-p">{e(p)}</p><ul class="sis-facts">{fx}</ul>
<div class="ctas"><a class="btn sis-primary" href="{app}" rel="noopener">{"sound archeology を開く" if ja else "Open sound archeology"}</a><a class="btn ghost" href="{home}" rel="noopener">{"公式サイト" if ja else "Official site"}</a></div>
<p class="sis-plan">{e(plan)}</p></div>
<div class="sis-media"><video src="{SA}media/01-haydn-emperor-strings.mp4" poster="{SA}media/01-haydn-emperor-strings.jpg" muted loop playsinline preload="none" aria-label="{"ハイドン「皇帝」第2楽章 · 弦楽" if ja else "Haydn, Emperor Quartet, 2nd mvt · strings"}"></video><p class="sis-cap">{"ハイドン「皇帝」第2楽章 · 弦楽（sound archeology で作ったリール）" if ja else "Haydn, Emperor Quartet, 2nd mvt · strings (a reel made in sound archeology)"}</p></div>
</div></div></section>'''

def stage(t):
    ja=t['lang']=='ja';f0=STAGE[0]
    picks=''.join(f'<button type="button" class="pick" role="tab" aria-selected="{"true" if i==0 else "false"}" data-src="/assets/v/{f}.mp4" data-poster="/assets/v/{f}.webp" data-name="{e(n if ja else ne)}" data-place="{e(p if ja else pe)}" data-credit="{e(c)}"><img src="/assets/v/{f}.webp" alt="" width="64" height="64" loading="lazy"><strong>{e(n if ja else ne)}</strong></button>' for i,(f,n,p,ne,pe,c) in enumerate(STAGE))
    return f'''<div class="screen"><video src="/assets/v/{f0[0]}.mp4" poster="/assets/v/{f0[0]}.webp" autoplay muted loop playsinline preload="metadata" aria-label="{e(t['stage_head'])}"></video>
<div class="hud"><div class="now"><b>{e(f0[1] if ja else f0[3])}</b><span>{e(f0[2] if ja else f0[4])}</span></div><button type="button" class="sound" aria-pressed="false" data-on="{e(t['sound_on'])}" data-off="{e(t['sound_off'])}">{ICON['speaker']}<span class="t">{e(t['sound_on'])}</span></button></div></div>
<div class="strip"><p class="pp">{e(t['stage_p'])}</p><div class="list" role="tablist" aria-label="{e(t['stage_head'])}">{picks}</div><p class="cr">{('録音：' if ja else 'Recording: ')}<span>{f0[5]}</span></p></div>'''
def prov_box(t):
    ja=t['lang']=='ja'
    return f'''<div class="fm pad"><p class="prov"><b>{'実録音の証明 / Provenance' if ja else 'Provenance'}</b>
Humpback whale song — MBARI_MARS
CC BY 4.0 · freesound.org/people/MBARI_MARS/sounds/496870
{'録音地' if ja else 'Location'}: {'米国カリフォルニア州沖の深海（36.71, −122.186）' if ja else 'Deep sea off Santa Cruz, California (36.71, −122.186)'}
{'録った人のほかの録音' if ja else 'More by this recordist'}: sawwaudio.github.io/audio-ecosystem/#by=MBARI_MARS

<b>Nightingale — bruno.auzet</b>
CC0 1.0 · freesound.org/people/bruno.auzet/sounds/852685
{'録音地' if ja else 'Location'}: {'フランス・ヴァンデ県 Terval' if ja else 'Terval, Vendée, France'}</p></div>'''
def page_home(t):
    path=t['home'];ja=t['lang']=='ja'
    ld=ld_app(t,SITE+path.lstrip('/'))+video_ld(t)
    h=head(t,t['title'],t['desc'],path,'/','/en/',ld)
    feats=''
    for media,h3,p,items in t['feats']:
        if media=='provenance':m=prov_box(t)
        else:
            img=media[4:];w,hh=(1440,900) if 'wide' in img else (780,1688) if 'phone' in img else (1464,966)
            m=f'<div class="fm{" phone" if "phone" in img else ""}"><img src="/assets/{img}" width="{w}" height="{hh}" alt="{e(h3)}" loading="lazy" decoding="async"{" style=\"max-height:620px;width:auto;margin:auto\"" if "phone" in img else ""}></div>'
        h3h=''.join(f'<span class="nb">{e(x)}</span>' for x in re.split(r'(?<=、)',h3) if x) if ja else e(h3)
        feats+=f'<div class="feat reveal"><div><h3>{h3h}</h3><p>{e(p)}</p><ul>{"".join(f"<li>{e(x)}</li>" for x in items)}</ul></div>{m}</div>'
    reels=''.join(f'<button type="button" class="reel" data-yt="{i}" data-title="{e(tj if ja else te)}"><img src="https://i.ytimg.com/vi/{i}/hqdefault.jpg" alt="" loading="lazy" decoding="async"><span class="play">{ICON["play"]}</span><span class="rt"><small>{e(kj if ja else ke)}</small>{e(tj if ja else te)}</span></button>' for i,kj,tj,ke,te in REELS)
    thumbs=''.join(f'<img src="/assets/v/{f}.webp" alt="" width="56" height="76" loading="lazy">' for f in ('loon','humpback','wolf'))
    soc=''.join(f'<a class="sc" href="{u}"><span class="thumbs">{thumbs}</span><span><strong>{ICON[ic].replace("<svg ","<svg style=\"width:18px;height:18px;vertical-align:-3px;margin-right:6px\" ")}{e(n)}</strong><span>{e(d)}</span></span>{ICON["arrow"]}</a>' for ic,n,d,u in t['soc'])
    h+=f'''<main id="main">
<section class="hero" aria-labelledby="h1"><div class="wrap hgrid" id="stage">
<div class="hcopy"><p class="hname"><img src="/assets/icon-site.svg" alt="" width="40" height="40">saww audio ecosystem</p><h1 id="h1">{t['h1']}</h1><p class="lead">{e(t['lead'])}</p>
<div class="ctas"><a class="btn primary" data-dl="{dl_json(t)}" href="{t['dlhref']}">{ICON['play'].replace('<svg ','<svg style="width:16px;height:16px" ')}<span class="t">{e(t['dl_default'][0])}</span></a><a class="btn ghost" href="{app_url(t)}">{ICON['globe']}{e(t['open_web'])}</a></div>
<p class="note">{e(t['note'])}</p></div>
<div class="hstage" id="shape">{stage(t)}</div>
</div><div class="wrap">
<div class="stats reveal">{''.join(f'<div class="stat"><b>{n}</b><span>{e(u)}</span></div>' for n,u in t['stats'])}</div>
</div></section>
{rail(t)}<section id="features" aria-labelledby="fh"><div class="wrap"><p class="kicker">{t['f_k']}</p><h2 id="fh">{e(t['f_h'])}</h2><p class="sec-lead">{e(t['f_lead'])}</p>{feats}</div></section>
<section id="watch" class="tight" aria-labelledby="wh" style="background:var(--bg2);border-block:1px solid var(--line)"><div class="wrap"><p class="kicker">{t['w_k']}</p><h2 id="wh">{e(t['w_h'])}</h2><p class="sec-lead">{e(t['w_lead'])}</p>
<div class="reels reveal">{reels}</div>
<div class="chips">{''.join(f'<a class="btn ghost small" href="{u}">{ICON["yt"]}{e(l)}</a>' for l,u in t['pl'])}</div>
<div class="social">{soc}</div></div></section>
<section aria-labelledby="rh"><div class="wrap"><p class="kicker">{t['r_k']}</p><h2 id="rh">{e(t['r_h'])}</h2><div class="roles reveal" style="margin-top:36px">{''.join(f'<article class="role"><div class="ic">{ICON[ic]}</div><h3>{e(a)}</h3><p>{e(b)}</p></article>' for ic,a,b in t['roles'])}</div></div></section>
<section id="pricing" aria-labelledby="ph" style="background:var(--bg2);border-block:1px solid var(--line)"><div class="wrap"><div class="center"><p class="kicker">{t['p_k']}</p><h2 id="ph">{e(t['p_h'])}</h2><p class="sec-lead">{e(t['p_lead'])}</p></div>
<div class="plans reveal">{''.join(f'<article class="plan{" hi" if hi else ""}">{f"<span class=\"badge\">{e(bd)}</span>" if bd else ""}<div class="name">{n}</div><div class="price">{pr}<small>{e(per)}</small></div><ul>{"".join(f"<li>{ICON['check']}{e(x)}</li>" for x in items)}</ul><a class="btn {"gold" if hi else "ghost"} small" href="{app_url(t)}{"#plansSection" if n!="FREE" else ""}">{e(btn)}</a></article>' for n,pr,per,items,btn,hi,bd in t['plans'])}</div>
<p class="note center">{e(t['p_note'])}</p></div></section>
{sister(t)}<section id="download" aria-labelledby="dh"><div class="wrap"><p class="kicker">{t['d_k']}</p><h2 id="dh">{e(t['d_h'])}</h2><p class="sec-lead">{e(t['d_lead'])}</p>{dl_cards(t)}</div></section>
<section id="faq" class="tight" aria-labelledby="qh"><div class="narrow"><h2 id="qh">{e(t['faq_h'])}</h2>{''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q,a in t['faq'])}</div></section>
<section class="final" aria-labelledby="xh"><div class="wrap" style="position:relative"><img class="mk" src="/assets/icon.svg" alt="" width="96" height="96"><h2 id="xh">{e(t['final_h'])}</h2><p class="sec-lead" style="margin:0 auto 32px">{e(t['final_p'])}</p>
<div class="ctas"><a class="btn primary" data-dl="{dl_json(t)}" href="{t['dlhref']}"><span class="t">{e(t['dl_default'][0])}</span></a><a class="btn ghost" href="{app_url(t)}">{ICON['globe']}{e(t['open_web'])}</a></div></div></section>
</main>
'''
    return h+foot(t)
def page_dl(t):
    path=t['dlhref']
    ld=[{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":t['crumbs'],"item":SITE+t['home'].lstrip('/')},{"@type":"ListItem","position":2,"name":t['d_h1'],"item":SITE+path.lstrip('/')}]},ld_app(t,SITE+t['home'].lstrip('/'))[0]]
    h=head(t,t['d_title'],t['d_desc'],path,'/download/','/en/download/',ld)
    auto=json.dumps({k:[v[0],v[1]] for k,v in t['d_auto'].items()},ensure_ascii=False)
    links=json.dumps({'mac':DL['mac'],'win':DL['win'],'ios':'#mobile','android':'#mobile','other':app_url(t)})
    h+=f'''<main id="main">
<section class="hero" aria-labelledby="h1" style="padding-bottom:56px"><div class="wrap">
<img src="/assets/icon.svg" alt="" width="88" height="88" style="margin:0 auto 26px;border-radius:22px;box-shadow:0 20px 60px rgba(232,195,122,.15)">
<p class="eyebrow">DOWNLOAD</p><h1 id="h1">{e(t['d_h1'])}</h1><p class="lead">{e(t['d_lead2'])}</p>
<div class="ctas"><a class="btn primary" id="autoBtn" href="{APP}" style="min-height:62px;padding:16px 34px;font-size:18px" data-auto='{e(auto)}' data-links='{e(links)}'><span id="autoLabel">{e(t['d_auto']['other'][0])}</span></a><a class="btn ghost" href="{app_url(t)}">{ICON['globe']}{e(t['open_web'])}</a></div>
<p class="note" id="autoSub">{e(t['d_auto']['other'][1])}</p></div></section>
<section class="tight" aria-labelledby="ah"><div class="wrap"><h2 id="ah">{e(t['d_all'])}</h2>{dl_cards(t)}</div></section>
<section class="tight" aria-labelledby="fh2" style="background:var(--bg2);border-block:1px solid var(--line)"><div class="narrow"><h2 id="fh2">{e(t['d_first'])}</h2><p>{e(t['d_first_mac'])}</p><p>{e(t['d_first_win'])}</p><p class="note">{e(t['d_why'])}</p></div></section>
<section id="mobile" class="tight" aria-labelledby="mh"><div class="wrap"><h2 id="mh">iPhone・iPad / Android</h2><div class="roles" style="grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));margin-top:24px">
<article class="role"><div class="ic">{ICON['apple']}</div><h3>iPhone・iPad</h3><ol style="margin:0;padding-left:1.2em;color:var(--sub)">{''.join(f'<li>{x}</li>' for x in t['d_ios'])}</ol></article>
<article class="role"><div class="ic">{ICON['phone']}</div><h3>Android</h3><ol style="margin:0;padding-left:1.2em;color:var(--sub)">{''.join(f'<li>{x}</li>' for x in t['d_android'])}</ol></article>
<article class="role"><div class="ic">{ICON['globe']}</div><h3>{e(t['d_install'])}</h3><p>{e(t['d_install_note'])}</p><p style="margin-top:16px"><a class="btn ghost small" href="{app_url(t)}">{e(t['d_install_btn'])}</a></p></article>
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

# ── AI の検索・回答からの発見（2026-12-06 オーナー「AIがサイト発見しやすく」）──
# 公式サイトのページだけ、AI の検索・回答用のクローラーと、人が頼んだ時の取得を許す。
# 学習用のクローラーは今まで通り全部断る。アプリ（/audio-ecosystem/）と音源（/audio-ecosystem-sounds-1/）は AI にはどれも許さない。
TRAIN=['GPTBot','ClaudeBot','anthropic-ai','Google-Extended','Applebot-Extended','CCBot','Bytespider','Meta-ExternalAgent','FacebookBot','Amazonbot','cohere-ai','cohere-training-data-crawler','Diffbot','Timpibot','omgili','ImagesiftBot','img2dataset','YouBot','Meta-ExternalFetcher']
SEARCH=['OAI-SearchBot','ChatGPT-User','Claude-SearchBot','Claude-User','PerplexityBot','Perplexity-User','DuckAssistBot','MistralAI-User']
rb=['# saww audio ecosystem — robots.txt（'+FACTS['updated']+'）','# AI の学習には使えません / No AI training: '+APP+'ai-policy.html','# AI の検索・回答は、公式サイトのページだけ読めます（アプリと音源は不可）。','# AI search and answer agents may read the official site pages only (not the app or the recordings).','']
for b in TRAIN:rb+=[f'User-agent: {b}','Disallow: /','']
for b in SEARCH:rb+=[f'User-agent: {b}','Allow: /$','Allow: /en/','Allow: /download/','Allow: /llms.txt','Allow: /assets/','Disallow: /audio-ecosystem/','Disallow: /audio-ecosystem-sounds-1/','Disallow: /','']
rb+=['# Ordinary search engines may index the public pages','User-agent: *','Allow: /','',f'Sitemap: {SITE}sitemap.xml','']
open(os.path.join(ROOT,'robots.txt'),'w',encoding='utf-8').write('\n'.join(rb))
J,E=T['ja'],T['en']
llms=f"""# saww audio ecosystem (SAWW)

> A free instrument app that lets you play real nature field recordings — birds, insects, frogs, whales, rain — like instruments, layered with real recorded instruments. Made in Japan by saw, an independent maker. Runs in the browser and as an app on Mac, Windows, iPhone and Android.
> 本物の自然の録音（鳥・虫・カエル・クジラ・雨）を楽器のように鳴らし、実際に録音された楽器と重ねて曲にする、無料から使えるアプリ。日本の個人制作（屋号 saw）。

## Key facts
- {FACTS['recs']} real field recordings; {FACTS['inst_kinds']} kinds of real recorded instruments ({FACTS['inst_samples']} samples); {FACTS['pedals']} effect pedals; {FACTS['loops']}-channel looper.
- No synthesized animal calls. Every recording is credited with who recorded it, where, and its license (CC0, public domain or CC BY; a few CC BY-SA recordings are used only inside the app, never in videos or live streams).
- "The Shape of Sound" (音の形): visuals drawn only from each recording's waveform; salt and water patterns are computed simulations.
- Plans: FREE (US$0), SEMI-PRO (US$5/month), PRO (US$9.99/month). Payments by Stripe.
- Recordings and content may not be used for AI training.

## Official pages
- [Official site (English)]({SITE}en/): overview, features, videos, pricing, FAQ
- [公式サイト（日本語）]({SITE}): 概要・機能・動画・料金・よくある質問
- [Download (English)]({SITE}en/download/) / [ダウンロード]({SITE}download/)
- [Open the app in your browser]({APP}?lang=en)
- [Credits — every recording and its license]({APP}credits.html)
- [Privacy]({APP}privacy.html) · [Terms]({APP}terms.html) · [AI policy]({APP}ai-policy.html)

## Sister app / 姉妹アプリ
- [sound archeology]({SA}en/home.html): public-domain masterpieces (Haydn, Mozart, Satie, Debussy, Japanese songs) played on real recorded instruments. SEMI-PRO and PRO are shared with saww audio ecosystem. / 著作権の切れた名曲を実録の楽器で鳴らす姉妹アプリ。プランは共通。[日本語]({SA}home.html)

## Videos
- [YouTube channel]({YT_CH})
- [The Shape of Sound (English playlist)]({PL_EN}) / [音の形（日本語の再生リスト）]({PL_JA})
- [Instagram]({IG})

## FAQ
""" + "\n".join(f"- **{q}** {a}" for q,a in E['faq']) + "\n\n## よくある質問\n" + "\n".join(f"- **{q}** {a}" for q,a in J['faq']) + f"\n\nContact: info@saw-saww-official.com · Updated {FACTS['updated']}\n"
open(os.path.join(ROOT,'llms.txt'),'w',encoding='utf-8').write(llms)
