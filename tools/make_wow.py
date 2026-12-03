#!/usr/bin/env python3
"""「聞いたことない自然の音」— 1本＝驚きのある実録音1件を、音が絵を描いていくスペクトログラムで見せる縦動画（1080×1920・12秒・H.264/AAC）。
2026-11-29 オーナー「動画の伸び悪い。映像としてもっと伸びてるやつ参考にして神改善したい。数十万回は回るようなやつ」。
これまでの数字（公開30本ほど）：視聴を継続 5〜16%、再生 100〜300 で配信が止まる。クイズ型（英語）も 11.9%。
伸びている自然音の動画（凍った湖が鳴る・コウモリの声を遅くする・カバの本当の声 など）に共通するのは：
  1) 最初のコマに「え？」と思う一文（音を出していなくても伝わる）  2) 0秒目から一番すごい音  3) 正体が分かる答え  4) 短くて繰り返して見られる。
この型を、SAE の実録音だけで作る（音は加工しない・足さない。映像は音そのものから描く＝うそがない）。
- 画面：全面のスペクトログラム（右端の「いま」の線で音が絵を描き、左へ流れる）。最初のコマから絵が埋まっている（前の4秒を先に描く）。
- 文字：日本語が主（視聴者の99%が日本）。上に問いかけ、6.5秒で答え（正体と場所）。英語は小さく添える。「🔊音を出して」。
- 長さ12秒、終わりと始まりを 0.4 秒で重ねて繰り返しにつなぐ。開始位置は「最初の0.5秒に一番強い立ち上がりがある」所。
- 録音は CC0・PD・CC BY のみ。帰属表示を画面と説明欄に。効能はうたわない。事実でない言い方（「人の声に聞こえる」等）はしない。
使い方：python3 tools/make_wow.py --app ../audio-ecosystem/index.html --out <出力> --ids yellowstone-lake-sings,bat-slowed [--start 2026-12-04]
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'reels')); import encode as ENC  # 書き出しの設定（tools/reels/encode.py）
import argparse, datetime, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib import colormaps
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc' if os.path.exists('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc') else '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FR = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
URL = 'sawwaudio.github.io/audio-ecosystem'
W, H, FPS, SEC, SR = 1080, 1920, 30, 12.0, 48000
CX = 480  # 文字の中心（右 120px は YouTube のボタンの帯なので避ける）
# 問いかけ（q）と答え（a）。録音の台帳に書いてあることだけを言う
COPY = {
    'yellowstone-lake-sings': {'q': '凍った湖が\n「歌う」音', 'a': '冬のイエローストーン湖。\n氷がきしんで鳴る、本物の録音', 'en': 'A frozen lake that sings — real recording, Yellowstone'},
    'bat-slowed': {'q': 'コウモリの声を\n20分の1の速さにすると', 'a': '人には聞こえない超音波を\n0.05倍速で（録音者による）', 'en': 'Bat echolocation slowed to 0.05×'},
    'lyrebird-healesville': {'q': 'この鳥、\nほかの鳥の声を\nまねしています', 'a': 'コトドリ（オーストラリア）\n物まねで知られる鳥', 'en': 'Superb lyrebird mimicry, Australia'},
    'snapping-shrimp': {'q': '海の中の\nパチパチ音。\n正体は？', 'a': 'テッポウエビの仲間\nはさみを閉じる勢いで\n泡がはじける音（フロリダ）', 'en': 'Snapping shrimp, underwater, Florida'},
    'yellowstone-black-sand-pool': {'q': '地面の下で\n何かがはじける音', 'a': 'イエローストーンの温泉\nブラックサンド・プールの泡', 'en': 'Imploding bubbles, Black Sand Pool, Yellowstone'},
    'yellowstone-dragons-mouth': {'q': '「竜の口」と\n呼ばれる泉の音', 'a': 'イエローストーンの\nドラゴンズ・マウス泉\n洞窟から蒸気と水が噴く', "en": "Dragon's Mouth Spring, Yellowstone"},
    'humpback': {'q': 'クジラの「歌」を\n深い海で録ると', 'a': 'ザトウクジラの歌\n（米国モントレー湾）', 'en': 'Humpback whale song, Monterey Bay'},
    'howler-belize': {'q': '夜のジャングルの\nこの声、なに？', 'a': 'クロホエザル（ベリーズ）\nサルの声です', 'en': 'Black howler monkeys at night, Belize'},
    'yellowstone-black-growler': {'q': '地球が\nうなっている音', 'a': 'イエローストーンの噴気孔\nブラック・グロウラー', 'en': 'Black Growler Steam Vent, Yellowstone'},
    'sea-lion-valparaiso': {'q': '港で聞こえる\nこの叫び声、\n正体は？', 'a': 'アシカの仲間\n（チリ・バルパライソ）', 'en': 'Sea lions, Valparaíso, Chile'},
    'amazon-river-dolphins': {'q': 'アマゾンの川の中で\n録った音', 'a': 'アマゾンのカワイルカ\n（テフェ川・水中）', 'en': 'Amazonian river dolphins underwater, Rio Tefé'},
    'whales-orcas-norway': {'q': '海の中で\nクジラとシャチが\n鳴き交わす', 'a': 'ザトウクジラとシャチ\n（ノルウェーの海中）', 'en': 'Humpback whales and orcas underwater, Norway'},
    # 「遅くすると」シリーズ（2026-12-03 神俯瞰：継続 42.7% のコウモリと同じ作り。最初の 9 秒がスロー、最後の 3 秒が元の速さ）
    'nightingale-vendee': {'q': 'ナイチンゲールの歌を\n4分の1の速さにすると', 'a': 'ナイチンゲール（フランス・ヴァンデ県）\n0.25倍速・最後の3秒が元の速さ', 'en': 'Nightingale song at 0.25× speed, Vendée, France', 'slow': 4},
    'eurasian-wren': {'q': 'ミソサザイのさえずりを\n4分の1の速さにすると', 'a': 'ミソサザイ（フランス・イゼール県）\n0.25倍速・最後の3秒が元の速さ', 'en': 'Eurasian wren song at 0.25× speed, Isère, France', 'slow': 4},
    'woodpecker-illinois': {'q': 'キツツキの連打を\n4分の1の速さにすると', 'a': 'キツツキのドラミング（米国イリノイ州）\n0.25倍速・最後の3秒が元の速さ', 'en': 'Woodpecker drumming at 0.25× speed, Illinois, USA', 'slow': 4},
    'cicada': {'q': 'アブラゼミの声を\n4分の1の速さにすると', 'a': 'アブラゼミ（神奈川県川崎市）\n0.25倍速・最後の3秒が元の速さ', 'en': 'Large brown cicada at 0.25× speed, Kawasaki, Japan', 'slow': 4},
    'song-thrush': {'q': 'ウタツグミの歌を\n4分の1の速さにすると', 'a': 'ウタツグミ（英国ケンブリッジシャー）\n0.25倍速・最後の3秒が元の速さ', 'en': 'Song thrush at 0.25× speed, Cambridgeshire, UK', 'slow': 4},
    'dolphin': {'q': 'イルカの声を\n4分の1の速さにすると', 'a': 'イルカ・水中（メキシコ・カリブ海）\n0.25倍速・最後の3秒が元の速さ', 'en': 'Dolphin underwater at 0.25× speed, Caribbean Sea, Mexico', 'slow': 4},
}
# 英語版（2026-12-03）。日本語版と同じ事実だけ
COPY_EN = {
    'yellowstone-lake-sings': {'q': 'A frozen lake\nthat "sings"', 'a': 'Yellowstone Lake in winter —\nthe ice creaks and rings. Real recording'},
    'bat-slowed': {'q': 'A bat\'s call,\nslowed down 20×', 'a': 'Ultrasound we can\'t hear,\nplayed at 0.05× (by the recordist)'},
    'lyrebird-healesville': {'q': 'This bird is\ncopying\nother birds', 'a': 'Superb lyrebird (Australia),\nknown for its mimicry'},
    'snapping-shrimp': {'q': 'Crackling under\nthe sea.\nWhat is it?', 'a': 'Snapping shrimp — a claw snaps\nso fast a bubble pops (Florida)'},
    'yellowstone-black-sand-pool': {'q': 'Something is\npopping under\nthe ground', 'a': 'Black Sand Pool, Yellowstone —\nimploding bubbles in a hot spring'},
    'yellowstone-dragons-mouth': {'q': 'A spring called\n"the Dragon\'s Mouth"', 'a': "Dragon's Mouth Spring, Yellowstone —\nsteam and water from a cave"},
    'humpback': {'q': 'Whale "song",\nrecorded in\nthe deep sea', 'a': 'Humpback whale song\n(Monterey Bay, USA)'},
    'howler-belize': {'q': 'What is this\nsound in the\njungle at night?', 'a': 'Black howler monkeys (Belize)'},
    'yellowstone-black-growler': {'q': 'The sound of\nthe Earth growling', 'a': 'Black Growler Steam Vent,\nYellowstone'},
    'sea-lion-valparaiso': {'q': 'Screams at\nthe harbor.\nWhat is it?', 'a': 'Sea lions\n(Valparaíso, Chile)'},
    'amazon-river-dolphins': {'q': 'Recorded inside\nthe Amazon river', 'a': 'Amazon river dolphins\n(Rio Tefé, underwater)'},
    'whales-orcas-norway': {'q': 'Whales and orcas\ncalling\nunder the sea', 'a': 'Humpback whales and orcas\n(underwater, Norway)'},
    'nightingale-vendee': {'q': 'Nightingale song,\nslowed down 4×', 'a': 'Nightingale (Vendée, France)\n0.25× speed — last 3 s at real speed'},
    'eurasian-wren': {'q': 'A wren\'s song,\nslowed down 4×', 'a': 'Eurasian wren (Isère, France)\n0.25× speed — last 3 s at real speed'},
    'woodpecker-illinois': {'q': 'Woodpecker drumming,\nslowed down 4×', 'a': 'Woodpecker (Illinois, USA)\n0.25× speed — last 3 s at real speed'},
    'cicada': {'q': 'A cicada,\nslowed down 4×', 'a': 'Large brown cicada (Kawasaki, Japan)\n0.25× speed — last 3 s at real speed'},
    'song-thrush': {'q': 'Song thrush,\nslowed down 4×', 'a': 'Song thrush (Cambridgeshire, UK)\n0.25× speed — last 3 s at real speed'},
    'dolphin': {'q': 'A dolphin\'s call,\nslowed down 4×', 'a': 'Dolphin underwater (Caribbean, Mexico)\n0.25× speed — last 3 s at real speed'},
}
ap = argparse.ArgumentParser(); ap.add_argument('--lang', default='ja', choices=['ja', 'en']); ap.add_argument('--app', required=True); ap.add_argument('--out', required=True); ap.add_argument('--ids', required=True); ap.add_argument('--start', default=datetime.date.today().isoformat())
a = ap.parse_args(); LANG = a.lang; SUF = '_en' if LANG == 'en' else ''
h = open(a.app, encoding='utf-8').read(); appdir = os.path.dirname(os.path.abspath(a.app))
blk = lambda i: json.loads(re.search(r'id="%s">(.*?)</script>' % i, h, re.S).group(1))
recs = {r['id']: r for r in blk('ae-recordings')}; man = blk('ae-audio-manifest')['recordings']; meta = blk('ae-wildlife-meta')
def allowed(r):
    L = r['license']; return (L.startswith('CC0') or L == 'Public domain' or L.startswith('CC BY ')) and 'SA' not in L and 'NC' not in L
def src(i): e = man[i]; return os.path.normpath(os.path.join(appdir, (e.get('pcm') or e['compat'])['parts'][0]['path']))
def decode(p, sr=SR, ch=2):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', str(ch), '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch)
F = {}
def font(b, n):
    if (b, n) not in F: F[(b, n)] = ImageFont.truetype(FB if b else FR, n)
    return F[(b, n)]
def stft(x, n=4096, hop=None):
    hop = hop or n // 8; win = np.hanning(n); fr = []
    for i in range(0, len(x) - n, hop): fr.append(np.abs(np.fft.rfft(x[i:i + n] * win)))
    return np.array(fr), hop
def text_block(d, cx, y, txt, f, fill, stroke=8, lh=1.18, maxw=820):
    while max(d.textlength(ln, font=f) for ln in txt.split('\n')) > maxw and f.size > 30: f = font(f.path == FB, f.size - 4)
    for ln in txt.split('\n'):
        d.text((cx, y), ln, font=f, fill=fill, anchor='ma', stroke_width=stroke, stroke_fill=(0, 0, 0, 230)); y += int(f.size * lh)
    return y
def build(day, rid):
    r = recs[rid]; assert allowed(r), rid; cp = dict(COPY[rid]); m = meta.get(rid) or {}
    if LANG == 'en': cp.update(COPY_EN[rid])
    od = os.path.join(a.out, f'{day}_wow_{rid}{SUF}'); os.makedirs(od, exist_ok=True)
    x2 = decode(src(rid)); x = x2.mean(1); dur = len(x) / SR
    # 開始位置：最初の0.5秒に強い立ち上がりがあり、12秒全体もよく鳴っている所
    env = np.sqrt(np.convolve(x ** 2, np.ones(SR // 50) / (SR // 50), 'same'))[::SR // 100]  # 10ms ごと
    flux = np.maximum(0, np.diff(env, prepend=env[0])); best, bs = 0.0, -1
    for s in np.arange(0, max(0.01, dur - SEC - 0.6), 0.1):
        i0 = int(s * 100); onset = flux[i0:i0 + 50].max() if i0 + 50 <= len(flux) else 0; body = env[i0:i0 + int(SEC * 100)].mean()
        sc = onset * 0.6 + body * 0.4 + env[i0:i0 + 30].mean() * 0.5
        if sc > bs: bs, best = sc, float(s)
    st = best
    # 音：加工しない。12秒＋重ね0.4秒を切り出し、終わりを頭に重ねて繰り返しにつなぐ。最後に −14 LUFS
    SLOW = cp.get('slow'); T_N = 9.0  # スローの時：0〜9秒が 1/SLOW の速さ、9〜12秒が元の速さ（同じ所から）
    if SLOW:
        i0 = int(st * SR); src_s = x2[i0:i0 + int(T_N / SLOW * SR)]
        sl_ = np.stack([np.interp(np.arange(int(T_N * SR)) / SLOW, np.arange(len(src_s)), src_s[:, c]) for c in (0, 1)], 1).astype(np.float32)
        nm = x2[i0:i0 + int((SEC - T_N) * SR)].copy(); k = int(0.05 * SR)
        sl_[-k:] *= np.linspace(1, 0, k)[:, None]; nm[:k] *= np.linspace(0, 1, k)[:, None]; nm[-k:] *= np.linspace(1, 0, k)[:, None]; sl_[:k] *= np.linspace(0, 1, k)[:, None]
        nm = nm / (np.sqrt((nm ** 2).mean()) + 1e-9) * np.sqrt((sl_ ** 2).mean()); out = np.concatenate([sl_, nm])[:int(SEC * SR)]
    else:
        XF = 0.4; n = int(SEC * SR); k = int(XF * SR); i0 = int(st * SR); seg = x2[i0:i0 + n + k].copy(); ramp = np.linspace(0, 1, k)[:, None]
        out = seg[:n].copy(); out[:k] = seg[:k] * ramp + seg[n:n + k] * (1 - ramp)
    raw = os.path.join(od, 'raw.wav'); wav = os.path.join(od, 'audio.wav')
    pcm = (np.clip(out, -1, 1) * 32767).astype('<i2').tobytes(); hd = bytearray(b'RIFF'); hd += (36 + len(pcm)).to_bytes(4, 'little') + b'WAVEfmt ' + (16).to_bytes(4, 'little') + (1).to_bytes(2, 'little') + (2).to_bytes(2, 'little') + SR.to_bytes(4, 'little') + (SR * 4).to_bytes(4, 'little') + (4).to_bytes(2, 'little') + (16).to_bytes(2, 'little') + b'data' + len(pcm).to_bytes(4, 'little')
    open(raw, 'wb').write(bytes(hd) + pcm)
    m1 = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(m1[m1.rindex('{'):m1.rindex('}') + 1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.6:attack=0.5:release=30:level=false", '-ar', '48000', wav], check=True)
    os.remove(raw)
    # スペクトログラム：前の4秒＋12秒。縦＝周波数（対数）、横＝時間。表示は「いま」の線から左へ流れる
    PPS = 300; VIS = 0.80 * W / PPS  # 画面に見える秒数
    # 最初のコマの「過去」には、この12秒の終わりの部分を置く（繰り返し再生で絵もつながる）
    xm = out.mean(1); xx = np.concatenate([xm[-int(VIS * SR):], xm])
    S, hop = stft(xx); S = 20 * np.log10(S + 1e-7); fq = np.fft.rfftfreq(4096, 1 / SR)
    # 周波数の範囲：この録音のエネルギーがある所で画面を埋める
    prof = (10 ** (S / 20)).mean(0); cum = np.cumsum(prof) / prof.sum(); flo = max(30, fq[np.searchsorted(cum, 0.01)] * 0.7); fhi = min(20000, fq[np.searchsorted(cum, 0.995)] * 1.6)
    if SLOW:  # スローの所（音の主役）で範囲を決める。低い雑音と高い空白で画面が埋まらないように
        nS = int(S.shape[0] * T_N / (len(xx) / SR)); P = (10 ** (S[-int(SEC * SR / hop):][:nS] / 20)); P = P / (P.max(0, keepdims=True).mean() + 1e-12)
        prof = np.percentile(P, 90, axis=0) - np.median(P, axis=0); prof = np.maximum(prof, 0) + 1e-12; cum = np.cumsum(prof) / prof.sum()
        flo = max(80, fq[np.searchsorted(cum, 0.03)] * 0.7); fhi = min(20000, max(flo * 8, fq[np.searchsorted(cum, 0.97)] * 1.4))
    ys = np.geomspace(fhi, flo, H)  # 上が高い
    img = np.array([np.interp(ys, fq, row) for row in S]).T  # H × frames（周波数はなめらかに補間）
    lo, hi = np.percentile(img, 50), np.percentile(img, 99.8); v = np.clip((img - lo) / (hi - lo), 0, 1) ** 1.15
    cols = int(len(xx) / SR * PPS); tf = np.linspace(0, v.shape[1] - 1, cols); i0 = np.floor(tf).astype(int); i1 = np.minimum(i0 + 1, v.shape[1] - 1); w_ = (tf - i0)[None, :]; v = v[:, i0] * (1 - w_) + v[:, i1] * w_
    rgb = (colormaps['magma'](v)[..., :3] * 255).astype(np.uint8)  # H × cols × 3
    play = int(W * 0.80); total = rgb.shape[1]
    # 文字（日本語が主）
    def overlay(phase, t, spd=None):
        o = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(o)
        if spd:
            lab = {'s': (f'{1 / SLOW:.2f}×  スロー' if LANG != 'en' else f'{1 / SLOW:.2f}×  slowed'), 'n': ('1×  元の速さ' if LANG != 'en' else '1×  real speed')}[spd]
            d.rounded_rectangle((CX - 260, 1420, CX + 260, 1510), 45, fill=(255, 228, 150, 235) if spd == 's' else (255, 255, 255, 230)); d.text((CX, 1465), lab, font=font(1, 46), fill=(10, 10, 10, 255), anchor='mm')
        d.rounded_rectangle((W // 2 - 150, 92, W // 2 + 150, 148), 28, fill=(0, 0, 0, 150)); d.text((W // 2, 120), 'Turn the sound on' if LANG == 'en' else '音を出して聴いてください', font=font(0, 26), fill=(255, 255, 255, 235), anchor='mm')
        if phase == 'q':
            y = text_block(d, CX, 210, cp['q'], font(1, 96), (255, 255, 255, 255), stroke=10)
        else:
            y = text_block(d, CX, 210, cp['q'], font(1, 64), (255, 255, 255, 200), stroke=8)
            al = int(255 * min(1, (t - 6.5) / 0.3)); d.rounded_rectangle((40, y + 20, 920, y + 40 + 66 * len(cp['a'].split('\n')) + 20), 26, fill=(0, 0, 0, int(al * .62)))
            text_block(d, CX, y + 40, cp['a'], font(1, 54), (255, 228, 150, al), stroke=6, lh=1.22)
        d.text((W // 2, 1560), '' if LANG == 'en' else cp['en'], font=font(0, 30), fill=(235, 235, 235, 220), anchor='ma', stroke_width=3, stroke_fill=(0, 0, 0, 200))
        cred = f'Recording: {r["author"]} · {r["license"]}'; d.text((60, 1610), cred[:60], font=font(0, 26), fill=(225, 225, 225, 220), stroke_width=2, stroke_fill=(0, 0, 0, 200))
        d.text((60, 1648), f'Real field recording · {URL}', font=font(0, 22), fill=(200, 200, 200, 210), stroke_width=2, stroke_fill=(0, 0, 0, 200))
        return o
    ovq = overlay('q', 0); ova = {}
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a',
                           *ENC.V_FINAL, '-pix_fmt', 'yuv420p', *ENC.A_FINAL, '-ar', '48000', '-t', str(SEC), '-movflags', '+faststart', os.path.join(od, 'video.mp4')], stdin=subprocess.PIPE)
    fade = np.linspace(0.25, 1, 140)[None, :, None]  # 左端を少し暗く
    for f in range(int(SEC * FPS)):
        t = f / FPS; c1 = int(VIS * PPS + t * PPS); c0 = c1 - play
        fr = np.zeros((H, W, 3), np.uint8); part = rgb[:, max(0, c0):min(total, c1)]; fr[:, play - part.shape[1]:play] = part
        fr[:, :140] = (fr[:, :140] * fade).astype(np.uint8)
        # いまの線（光る）
        fr[600:, play - 2:play + 2] = np.maximum(fr[600:, play - 2:play + 2], 230)  # 上の文字にかからないように
        im = Image.fromarray(fr).convert('RGBA')
        spd = (('s' if t < T_N else 'n') if SLOW else None)
        if t < 6.5:
            if ('q', spd) not in ova: ova[('q', spd)] = overlay('q', 0, spd)
            im.alpha_composite(ova[('q', spd)])
        else:
            key = (min(10, int((t - 6.5) / 0.03)), spd)
            if key not in ova: ova[key] = overlay('a', 6.5 + key[0] * 0.03, spd)
            im.alpha_composite(ova[key])
        ff.stdin.write(im.convert('RGB').tobytes())
    ff.stdin.close(); ff.wait()
    out_mp4 = os.path.join(od, f'saww_wow_{day}_{rid}{SUF}.mp4'); os.replace(os.path.join(od, 'video.mp4'), out_mp4)
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'reels', 'qa.py'), out_mp4], capture_output=True)
    loc = ' · '.join(v_ for v_ in [m.get('recordedArea'), m.get('recordedCountry')] if v_) or r.get('location') or ''
    qline = cp['q'].replace('\n', ' ' if LANG == 'en' else '')
    cap = f"""[YouTube Shorts title]
{qline}【本物の録音】 #Shorts

[Caption — Instagram and YouTube]
{qline}
答え：{cp['a'].replace(chr(10), ' ')}
{'最初の9秒は0.25倍速（音の高さも2オクターブ下がる）、最後の3秒が元の速さ。' if SLOW else ''}映像は、この音そのものを描いたもの（スペクトログラム：縦が音の高さ、明るさが音の強さ）。{'速さのほかは' if SLOW else '音は'}加工していません。

{cp['en']}. A real field recording, nothing added. The picture is the sound itself (spectrogram).

▶ この音をアプリで鳴らす・重ねる・ペダルで遊ぶ（無料）: https://{URL}/

— Recording credit / 録音クレジット —
{r.get('title') or rid} — {r['author']} / {r['license']} {r.get('licenseURL') or ''}
Source / 出典: {r.get('url') or ''}
Location / 録音地: {loc or '記載なし'}
Changes / 加工: excerpt (from {st:.1f} s), {'speed changed to 0.25× for the first 9 s,' if SLOW else 'ends crossfaded for looping,'} loudness adjusted, spectrogram visual added / 抜粋・ループのためのつなぎ・音量の調整・映像の追加

#自然の音 #フィールドレコーディング #不思議な音 #生き物 #音 #shorts #naturesounds #fieldrecording #saww
"""
    if LANG == 'en':
        cap = f"""[YouTube Shorts title]
{qline} (real recording) #Shorts

[Caption — Instagram and YouTube]
{qline}
Answer: {cp['a'].replace(chr(10), ' ')}
{'First 9 s at 0.25× speed (pitch drops two octaves), last 3 s at real speed. ' if SLOW else ''}The picture is the sound itself (a spectrogram: height = pitch, brightness = loudness). {'Nothing else is changed.' if SLOW else 'The audio is not processed.'}

{cp['en']}. A real field recording, nothing added.

▶ Play, layer and run this sound through pedals in the free web app: https://{URL}/

— Recording credit —
{r.get('title') or rid} — {r['author']} / {r['license']} {r.get('licenseURL') or ''}
Source: {r.get('url') or ''}
Changes: excerpt (from {st:.1f} s), {'speed changed to 0.25× for the first 9 s,' if SLOW else 'ends crossfaded for looping,'} loudness adjusted, spectrogram visual added

#naturesounds #fieldrecording #nature #wildlife #weirdsounds #shorts #saww
"""
    open(os.path.join(od, 'caption.txt'), 'w', encoding='utf-8').write(cap)
    print('made', out_mp4, 'start', round(st, 1), 'freq', int(flo), int(fhi), flush=True)
d0 = datetime.date.fromisoformat(a.start)
for k, rid in enumerate(a.ids.split(',')): build((d0 + datetime.timedelta(days=k)).isoformat(), rid)
