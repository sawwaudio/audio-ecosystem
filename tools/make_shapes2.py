#!/usr/bin/env python3
"""「音の形」シリーズ その2：いろいろな描き方（2026-12-05〜）。
オーナー（12/05）「音の形は受けると思う」「いろんなやつで作った方がいい」「違う音の描き方、塩に音を当てた時のあれとか。音が視覚で見えるのはすごい面白い」。

描き方（どれも、流れる音そのものから1コマずつ計算する。音は録音のまま。音量だけそろえる）
  phase … 位相の図（x＝いま、y＝少し前）。make_variety.py の scope と同じ考え方
  salt  … 塩の模様（クラドニ図形）。正方形の金属板に塩をまき、その時の声の高さで板が揺れた時に、
           塩が「揺れない線（節）」へ集まる様子を計算で再現する（シミュレーション。撮影ではない）
  water … 水面の模様（サイマティクス）。丸い皿の水面にできる定在波を、声の高さから計算で再現する（シミュレーション）
  print … 声紋（スペクトログラム）。横＝時間、縦＝声の高さ、明るさ＝強さ。鳴った所から描かれていく
録音は CC0・PD・CC BY だけ。クレジットは画面と説明欄に。効能はうたわない。種は台帳に書いてあるものだけ。

使い方：
  python3 tools/make_shapes2.py --app /home/claude/sae-app/index.html --out /tmp/shapes2 --make salt:nightingale-vendee,water:humpback [--lang en] [--square]
  --square … 1080×1080・文字なし（サイト用）
"""
import os, sys, re, json, math, argparse, subprocess, colorsys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.special import jv, jn_zeros, jnp_zeros
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reels')); import encode as ENC
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc' if os.path.exists('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc') else '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FR = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
URL = 'sawwaudio.github.io/audio-ecosystem'
FPS, SR = 30, 48000
# 物理（12/19 オーナー「物理通りにやってくれ」）。どの録音でも同じ Hz なら同じ形
# 塩：一辺 24 cm・厚さ 1 mm の鋼板（E=200 GPa, ρ=7850, ν=0.3）。曲げ波の板の固有振動数 f_nm = C·(n²+m²)、C = (π/2)·h·√(E/12(1−ν²)ρ) / L² ≈ 41.7 Hz
PLATE_L, PLATE_H, STEEL_E, STEEL_RHO, STEEL_NU = 0.24, 1e-3, 200e9, 7850.0, 0.3
SALT_HZ = math.pi / 2 * PLATE_H * math.sqrt(STEEL_E / (12 * (1 - STEEL_NU ** 2) * STEEL_RHO)) / PLATE_L ** 2
SALT_Q = 50.0  # 板の Q（減衰）。共鳴の幅 f/Q
# 水面：半径 5 mm・深さ 5 mm の皿の水（σ=0.072 N/m, ρ=1000）。皿を f で上下に揺らすと、水面の波は f/2 で立つ（ファラデー波）。
# 波数 k は表面張力と重力の波の式 ω² = (g k + σ k³/ρ)·tanh(k d)、ω = 2π·f/2 から。皿の縁では水が出入りしないので、形は J_n(k r)cos(nθ) で J_n'(k a) = 0
DISH_A, DISH_D, WATER_SIG, WATER_RHO, GRAV = 0.005, 0.005, 0.072, 1000.0, 9.81
WATER_Q = 30.0
def water_ka(hz):
    w = 2 * math.pi * hz / 2; k = (WATER_RHO * w * w / WATER_SIG) ** (1 / 3)
    for _ in range(30):  # ニュートン法
        th = math.tanh(k * DISH_D); F = (GRAV * k + WATER_SIG * k ** 3 / WATER_RHO) * th - w * w
        dF = (GRAV + 3 * WATER_SIG * k * k / WATER_RHO) * th + (GRAV * k + WATER_SIG * k ** 3 / WATER_RHO) * DISH_D * (1 - th * th)
        k = max(1.0, k - F / dF)
    return k * DISH_A

# 生き物ごとの言葉と、声の高さを探す帯（Hz）。言葉は台帳（録音地・種）にあることだけ
SP = {
 'nightingale-vendee': ('ナイチンゲールの歌', 'Nightingale song', 'フランス・ヴァンデ県', 'Vendée, France', (1200, 9000)),
 'humpback': ('ザトウクジラの歌', 'Humpback whale song', '米国カリフォルニア州沖の深海', 'Deep sea off California, USA', (80, 2000)),
 'wolf': ('オオカミの遠吠え', 'Wolves howling', 'フランス・ヴェルコール', 'Vercors, France', (250, 1500)),
 'loon-1': ('ハシグロアビの声', 'Common loon', '米国ウィスコンシン州', 'Wisconsin, USA', (400, 2500)),
 'yellowstone-elk-bugle': ('エルクの鳴き声', 'Elk bugle', 'イエローストーン国立公園', 'Yellowstone, USA', (500, 3500)),
 'uguisu-yokohama': ('ウグイスの声', 'Japanese bush warbler', '神奈川県横浜市', 'Yokohama, Japan', (900, 6000)),
 'japanese-bush-warbler': ('ウグイスの声', 'Japanese bush warbler', '岐阜県・谷汲山華厳寺', 'Gifu, Japan', (900, 6000)),
 'hototogisu': ('ホトトギスの声', 'Lesser cuckoo', '神奈川県川崎市・東高根森林公園', 'Kawasaki, Japan', (800, 4000)),
 'higurashi': ('ヒグラシの声', 'Higurashi cicada', '神奈川県川崎市', 'Kawasaki, Japan', (2500, 9000)),
 'tsukutsukuboshi': ('ツクツクボウシの声', 'Tsukutsukuboshi cicada', '神奈川県川崎市', 'Kawasaki, Japan', (2500, 10000)),
 'song-thrush': ('ウタツグミの歌', 'Song thrush', '英国ケンブリッジシャー', 'Cambridgeshire, UK', (1200, 8000)),
 'eurasian-wren': ('ミソサザイの歌', 'Eurasian wren', 'フランス・イゼール県', 'Isère, France', (2500, 10000)),
 'lyrebird': ('コトドリの歌', 'Superb lyrebird', 'オーストラリア・ビクトリア州', 'Victoria, Australia', (600, 6000)),
 'siamang-belgium': ('フクロテナガザルの声', 'Siamang gibbons', 'ベルギー・エノー州', 'Hainaut, Belgium', (300, 3000)),
 'howler-belize': ('ホエザルの声', 'Howler monkeys', 'ベリーズ・カヨ地区', 'Cayo, Belize', (150, 1500)),
 'yellowstone-sandhill-cranes': ('カナダヅルの声', 'Sandhill crane', 'イエローストーン国立公園', 'Yellowstone, USA', (500, 3500)),
 'yellowstone-coyotes': ('コヨーテの声', 'Coyotes', 'イエローストーン国立公園', 'Yellowstone, USA', (400, 3000)),
 'tawny-owl': ('フクロウの声', 'Owls', '英国ウェールズ', 'Wales, UK', (300, 2000)),
 'dolphin': ('イルカの声（水中）', 'Dolphin (underwater)', 'メキシコ・キンタナロー州', 'Quintana Roo, Mexico', (2000, 16000)),
 'sea-lion-valparaiso': ('アシカの声', 'Sea lion', 'チリ・バルパライソ州', 'Valparaíso, Chile', (200, 2500)),
 'elephant-zoo': ('ゾウの声', 'Elephant', 'ベルギー・エノー州', 'Hainaut, Belgium', (150, 2000)),
 'fox': ('キツネの声', 'Fox cry', '', '', (400, 3000)),
 'bonsho-chomeiji': ('お寺の鐘', 'Temple bell', '滋賀県', 'Shiga, Japan', (60, 1200)),
}
VERB = {  # 描き方ごとの問いかけ（日本語・英語）と説明
 'fractal': ('で\nフラクタルを描くと', ' —\nas a fractal', '形は、この声の高さと強さで式（ジュリア集合 z→z²+c）の c を動かして計算したもの。声が変わると形が変わります。音は加工していません。', 'The shape is computed from this call: its pitch and loudness move c in the Julia set z→z²+c. The audio is not processed.'),
 'warp': ('で\n景色が歪む', ' —\nthe landscape melts', '景色は写真1枚。声が強いほど大きく歪み、高いほど細かくうねり、鳴き始めるたびに波紋が広がります。歪みと色のずれは、この録音から計算したもの。音は加工していません。写真と録音は別の場所のものです。', 'One photo of a landscape. The louder the call, the more it warps; the higher, the finer the ripples; each new call sends a ring outward. The warp and colour shifts are computed from this recording. The sound is unedited. The photo and the recording are from different places.'),
 'scene': ('が\n景色に模様を描く', ' —\ndrawn into the landscape', '景色は写真1枚。その上の光の模様は、この声の高さで金属の板が揺れた時に塩が集まる線（クラドニ図形）を計算で再現したもの（シミュレーション）。声が強いほどはっきりし、止むと消えます。音は加工していません。写真と録音は別の場所のものです。',
           'One still photo. The light pattern is a computer simulation of where salt would gather on a plate vibrating at the pitch of this call (Chladni figures). It brightens when the call is loud and fades when it stops. The audio is not processed. The photo and the recording come from different places.'),
 'phase': ('を\n形にすると', ' —\nwhat it looks like', '形は、この声の波を「いま」と「少し前」の2軸で描いたもの（位相の図）。音は加工していません。',
           'The shape plots this sound wave against itself a moment earlier (a phase portrait). The audio is not processed.'),
 'salt': ('で\n塩が模様を描くと', ' —\nwhat salt does to it', '一辺24cm・厚さ1mmの鋼板に塩をまき、この声の高さで板の中央を揺らした時に、塩が「揺れない線」に集まる様子を計算で再現したもの（クラドニ図形のシミュレーション。撮影ではありません）。音は加工していません。',
          'Salt on a 24 cm, 1 mm steel plate gathers on the lines that don\'t move when the centre of the plate is shaken at the pitch of this call. This is a computer simulation of Chladni figures, not footage. The audio is not processed.'),
 'water': ('で\n水面が揺れると', ' —\non the surface of water', '半径5mmの皿の水を、この声の高さで上下に揺らした時に水面に立つ波（波は揺れの半分の周波数）を計算で再現したもの（ファラデー波のシミュレーション。撮影ではありません）。音は加工していません。',
           'The waves that form on water in a 5 mm-radius dish shaken up and down at the pitch of this call (they ripple at half that frequency) — a computer simulation of Faraday waves, not footage. The audio is not processed.'),
 'print': ('の\n声紋を描くと', ' —\nits voiceprint', '横が時間、縦が声の高さ、明るさが強さ（スペクトログラム）。鳴った所から描かれていきます。音は加工していません。',
           'Time runs left to right, pitch bottom to top, brightness is loudness (a spectrogram). The audio is not processed.'),
}
SIM = {'salt': ('計算で再現（シミュレーション）', 'Computer simulation'), 'water': ('計算で再現（シミュレーション）', 'Computer simulation')}

ap = argparse.ArgumentParser(); ap.add_argument('--app', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--make', required=True); ap.add_argument('--frames', default=''); ap.add_argument('--lang', default='ja', choices=['ja', 'en']); ap.add_argument('--square', action='store_true'); ap.add_argument('--sec', type=float, default=14); ap.add_argument('--photo'); ap.add_argument('--photo-credit', default=''); ap.add_argument('--photo-place', default=''); ap.add_argument('--focus', type=float, default=.5); ap.add_argument('--tag', default='')
a = ap.parse_args(); LANG = a.lang; T = lambda ja, en: en if LANG == 'en' else ja; SUF = ('_en' if LANG == 'en' else '') + ('_sq' if a.square else '')
W, H = (1080, 1080) if a.square else (1080, 1920)
h = open(a.app, encoding='utf-8').read(); appdir = os.path.dirname(os.path.abspath(a.app))
blk = lambda i: json.loads(re.search(r'id="%s">(.*?)</script>' % i, h, re.S).group(1))
recs = {r['id']: r for r in blk('ae-recordings')}; man = blk('ae-audio-manifest')['recordings']; meta = blk('ae-wildlife-meta')
def allowed(r): L = r['license']; return (L.startswith('CC0') or L == 'Public domain' or L.startswith('CC BY ')) and 'SA' not in L and 'NC' not in L
def src(i): e = man[i]; return os.path.normpath(os.path.join(appdir, (e.get('pcm') or e['compat'])['parts'][0]['path']))
def decode(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
FC = {}
def font(b, n):
    if (b, n) not in FC: FC[(b, n)] = ImageFont.truetype(FB if b else FR, n)
    return FC[(b, n)]
def write_wav(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(); hd = bytearray(b'RIFF')
    hd += (36 + len(pcm)).to_bytes(4, 'little') + b'WAVEfmt ' + (16).to_bytes(4, 'little') + (1).to_bytes(2, 'little') + (2).to_bytes(2, 'little') + SR.to_bytes(4, 'little') + (SR * 4).to_bytes(4, 'little') + (4).to_bytes(2, 'little') + (16).to_bytes(2, 'little') + b'data' + len(pcm).to_bytes(4, 'little')
    open(path, 'wb').write(bytes(hd) + pcm)
def loudnorm(x, wav, I=-14):
    raw = wav + '.raw.wav'; write_wav(raw, x)
    m1 = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', f'loudnorm=I={I}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(m1[m1.rindex('{'):m1.rindex('}') + 1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', f"loudnorm=I={I}:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.6:attack=0.5:release=30:level=false", '-ar', str(SR), wav], check=True)
    os.remove(raw); return decode(wav)

SHARP_MIN = 4.0

def pitch_track(m, band, n):
    """1コマごとの「聞こえる高さ」（Hz）・その確かさ・音量。
    12/23（オーナー「出てる周波数と声の音が合ってない。適当やるのはやめて」）：
    前は窓ごとにいちばん強い山を取り、半分の高さに山があれば半分にしていた。倍音の重なった声（オオカミ・ホトトギス）では
    倍音へ跳び、2 つの帯で鳴く声（ヒグラシ）では帯の間を行き来して、聞こえる高さと合わなかった。
    いま：
      1. 4096 点の窓（85 ms、コマの時刻が中心）で、帯の中の候補の高さ f ごとに「f・2f・3f…の強さの重み付きの和」を出す（倍音の和）。
         基音が弱くても倍音がそろっていれば基音を選び、倍音へ跳ばない。
      2. コマをまたいで、高さの飛び（半音あたりの罰）と強さの釣り合いが最もよい 1 本の線を動的計画法で選ぶ（帯の行き来をしない）。
      3. 選んだ高さの近くの山で放物線補間して Hz を出す。
      4. 「鳴っている」は音量と、山のとがり具合（その高さの強さ÷帯の中央値）で決める。鳴っていないコマは形を替えない。
    確かめ方：tools/check_pitch.py が、録音のスペクトログラムに選んだ高さを重ねた画像を出す。"""
    hop = SR // FPS; N = 4096; win = np.hanning(N); pad = np.concatenate([np.zeros(N), m, np.zeros(N)])
    fq = np.fft.rfftfreq(N, 1 / SR); df = fq[1]
    lo, hi = float(band[0]), float(band[1]); K = int(np.ceil(12 * 8 * np.log2(hi / lo))) + 1
    cand = lo * 2 ** (np.arange(K) / 96.0)  # 1/8 半音きざみ
    H = 5; wts = 0.8 ** np.arange(H)
    mag = np.zeros((n, len(fq)), np.float32); rms = np.zeros(n)
    for f in range(n):
        c = N + f * hop; fr = pad[c - N // 2:c + N // 2]; rms[f] = np.sqrt((fr ** 2).mean()); mag[f] = np.abs(np.fft.rfft(fr * win))
    lm = np.log1p(mag / (np.median(mag[:, (fq >= lo) & (fq <= hi)]) + 1e-9))
    def at(mult):
        idx = cand * mult / df; ok = idx < len(fq) - 2; i0 = np.floor(idx).astype(int).clip(0, len(fq) - 2); fr_ = (idx - i0)[None, :]
        v = lm[:, i0] * (1 - fr_) + lm[:, i0 + 1] * fr_; v[:, ~ok] = 0; return v
    # 基音そのものに強さがある候補だけ、倍音の和で後押しする（基音の場所が空の「半分の高さ」を選ばない）
    s1 = at(1); hs = sum(wts[h - 1] * at(h) for h in range(2, H + 1)); g = np.clip(s1 / (s1.max(1, keepdims=True) + 1e-6), 0, 1) ** 4
    sal = ((s1 + 0.5 * g * hs) / (1 + 0.5 * wts[1:].sum())).astype(np.float32)
    # 動的計画法：コマごとの強さ − 半音あたり 0.35 の罰（8 半音を超える飛びは 1 コマでは許さない）
    lam = 0.35 / 8.0; R = 64; D = np.zeros((n, K), np.float32); B = np.zeros((n, K), np.int32); D[0] = sal[0]
    offs = np.arange(-R, R + 1)
    for f in range(1, n):
        prev = D[f - 1]; best = np.full(K, -1e9, np.float32); arg = np.zeros(K, np.int32)
        for o in offs:
            j = np.arange(K) - o; okj = (j >= 0) & (j < K); val = np.full(K, -1e9, np.float32); val[okj] = prev[j[okj]] - lam * abs(o)
            upd = val > best; best[upd] = val[upd]; arg[upd] = j[upd]
        D[f] = best + sal[f]; B[f] = arg
    path = np.zeros(n, int); path[-1] = int(np.argmax(D[-1]))
    for f in range(n - 1, 0, -1): path[f - 1] = B[f, path[f]]
    f0 = np.zeros(n); conf = np.zeros(n); sharp = np.zeros(n); kpk = np.zeros(n, int)
    for f in range(n):
        hz = cand[path[f]]; k = int(round(hz / df)); lo_k, hi_k = max(1, k - 2), min(len(fq) - 2, k + 2); kk = lo_k + int(np.argmax(mag[f, lo_k:hi_k + 1]))
        a_, b_, c_ = np.log(mag[f, kk - 1] + 1e-12), np.log(mag[f, kk] + 1e-12), np.log(mag[f, kk + 1] + 1e-12); d = 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_ + 1e-12)
        hz2 = (kk + float(np.clip(d, -0.5, 0.5))) * df
        f0[f] = hz2 if abs(12 * np.log2(hz2 / hz)) < 0.6 else hz
        conf[f] = sal[f, path[f]] / (np.median(sal[f]) + 1e-9)
        sharp[f] = mag[f, kk] / (np.median(mag[f, max(1, kk - 20):kk + 21]) + 1e-12); kpk[f] = kk
    rn = rms / (np.percentile(rms, 97) + 1e-9); conf = conf * 5.0
    # 12/24：雑音（川・風・遠くの車）の中の小さな盛り上がりを声と取り違えない。選んだ高さの山が、前後 ±230 Hz の中央値より
    # SHARP_MIN 倍（12 dB）以上とがっていなければ「鳴っていない」にする（ウグイス・横浜の録音で、声のない所の雑音を追っていた）
    # ただし、高さが速く動く口笛（ナイチンゲール・ミソサザイ）は窓の中で山がにじんでとがり具合が下がるので、
    # その高さ（±3 本）の強さが、録音のその高さのいちばん静かな所（下から 20%）より 16 dB 以上大きければ「鳴っている」に入れる
    sm = np.maximum.reduce([np.roll(mag, o, axis=1) for o in range(-3, 4)]); floor = np.percentile(sm, 20, axis=0)
    above = sm[np.arange(n), kpk] / (floor[kpk] + 1e-12)
    tonal = (sharp >= SHARP_MIN) | (above >= 6.3); conf = np.where(tonal, conf, np.minimum(conf, 4.99))
    # 小さくてもはっきりした音（ナイチンゲールの口笛のような音）も「鳴っている」に入れる：
    # とがり具合がこの録音の中央値の 1.5 倍以上で、音量が上位の 6% 以上なら、音量を「鳴っている」の下限（0.23）まで持ち上げる
    clear = (conf > 1.5 * np.median(conf[conf > 0]) if (conf > 0).any() else conf > 0) & (rn > 0.06) & tonal
    rn = np.where(clear & (rn < 0.23), 0.23, rn); conf = np.where(clear, np.maximum(conf, 5.01), conf)
    return f0, conf, rn

def pick_start(x2, band, sec):
    """声の高さがはっきりしていて、よく鳴っている区間を選ぶ"""
    m = x2.mean(1); dur = len(m) / SR
    if dur <= sec + 0.5: return 0.0
    step = 0.5; best, bs = 0.0, -1; N = 8192; fq = np.fft.rfftfreq(N, 1 / SR); sel = (fq >= band[0]) & (fq <= band[1]); win = np.hanning(N)
    sc = []
    for t in np.arange(0, dur - N / SR, 0.25):
        i = int(t * SR); sp = np.abs(np.fft.rfft(m[i:i + N] * win)); s = sp[sel]; sc.append((s.max() / (np.median(s) + 1e-9)) * np.sqrt((m[i:i + N] ** 2).mean()))
    sc = np.array(sc); k = int(sec / 0.25)
    for j in range(0, max(1, len(sc) - k), 2):
        v = np.mean(np.sort(sc[j:j + k])[-k // 2:]) + sc[j:j + 4].mean() * 0.5
        if v > bs: bs, best = v, j * 0.25
    return float(best)

def loopcut(x2, st, sec, xf=0.4):
    n = int(sec * SR); k = int(xf * SR); i0 = int(st * SR); seg = x2[i0:i0 + n + k].copy()
    if len(seg) < n + k: seg = np.concatenate([seg, np.zeros((n + k - len(seg), 2), np.float32)])
    r = np.linspace(0, 1, k)[:, None]; out = seg[:n].copy(); out[:k] = seg[:k] * r + seg[n:n + k] * (1 - r); return out

def hsv(hh, s, v): r, g, b = colorsys.hsv_to_rgb(hh % 1, s, v); return (int(r * 255), int(g * 255), int(b * 255))
def glow(img, k=0.9, small=4, sig=6):
    hh, ww = img.shape[:2]; s = cv2.resize(img, (ww // small, hh // small), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(s, (0, 0), sig)
    return cv2.add(img, (cv2.resize(b, (ww, hh)) * k).astype(np.uint8))

# ───────── 文字（問いかけ→答え） ─────────
def rgba(fn):
    o = Image.new('RGBA', (W, H)); fn(ImageDraw.Draw(o)); x = np.asarray(o).astype(np.float32) / 255.0; return x[..., :3] * 255 * x[..., 3:4], x[..., 3:4]
def comp(fr, ov):
    if ov is None: return fr
    pm, al = ov; return (fr.astype(np.float32) * (1 - al) + pm).astype(np.uint8)
def text_block(d, cx, y, txt, f, fill, stroke=8, lh=1.18, maxw=840):
    while max(d.textlength(ln, font=f) for ln in txt.split('\n')) > maxw and f.size > 30: f = font(f.path == FB, f.size - 4)
    for ln in txt.split('\n'): d.text((cx, y), ln, font=f, fill=fill, anchor='ma', stroke_width=stroke, stroke_fill=(0, 0, 0, 230)); y += int(f.size * lh)
    return y
def overlays(q, ans, r, sim, extra, t_ans=6.0):
    if a.square: return lambda t, f: None
    CX = 480
    def mk(phase, al=255):
        def fn(d):
            d.rounded_rectangle((W // 2 - 190, 92, W // 2 + 190, 148), 28, fill=(0, 0, 0, 150)); d.text((W // 2, 120), T('音を出して聴いてください', 'Turn the sound on'), font=font(0, 26), fill=(255, 255, 255, 235), anchor='mm')
            if phase == 'q': text_block(d, CX, 200, q, font(1, 92), (255, 255, 255, 255), stroke=10)
            else:
                y = text_block(d, CX, 200, q, font(1, 60), (255, 255, 255, 200), stroke=8)
                d.rounded_rectangle((40, y + 16, 920, y + 36 + 62 * len(ans.split('\n')) + 16), 26, fill=(0, 0, 0, int(al * .62)))
                text_block(d, CX, y + 36, ans, font(1, 46), (255, 228, 150, al), stroke=6, lh=1.22)
            if sim: d.text((W // 2, 1500), sim, font=font(0, 26), fill=(230, 230, 230, 200), anchor='ma', stroke_width=3, stroke_fill=(0, 0, 0, 200))
            yy = 1610
            d.text((60, yy), f'Recording: {r["author"]} · {r["license"]}'[:62], font=font(0, 24), fill=(225, 225, 225, 220), stroke_width=2, stroke_fill=(0, 0, 0, 200))
            d.text((60, yy + 34), f'Real field recording · {URL}', font=font(0, 22), fill=(200, 200, 200, 210), stroke_width=2, stroke_fill=(0, 0, 0, 200))
        return rgba(fn)
    Q = mk('q'); A = {k: mk('a', int(255 * min(1, k / 10))) for k in range(11)}
    return lambda t, f: Q if t < t_ans else A[min(10, int((t - t_ans) / 0.03))]

# ───────── 描き方 ─────────
class Phase:
    def __init__(s, y, f0, conf, rn):
        s.m = y.mean(1); s.rn = rn; m = s.m; sp = np.abs(np.fft.rfft(m * np.hanning(len(m)))); fq = np.fft.rfftfreq(len(m), 1 / SR)
        s.fmain = float(np.median(f0[rn > 0.3])) if (rn > 0.3).any() else float(np.median(f0)); s.tau = max(3, int(SR / (4 * s.fmain)))
        s.buf = np.zeros((H, W, 3), np.float32); s.env = np.percentile(np.abs(m), 99.7) * 0.3; s.PK = np.percentile(np.abs(m), 99.7) + 1e-9
        s.cy = H // 2 if a.square else 1010; s.R = 420 if a.square else 400
    def frame(s, f, t):
        hop = SR // FPS; i = f * hop; tau = s.tau; L = int(min(hop, max(400, 3 * SR / s.fmain))) + tau; seg = s.m[max(0, i - L // 2):i + L // 2]
        if len(seg) <= tau: seg = np.zeros(tau + 10)
        pk = np.abs(seg).max(); s.env = pk if pk > s.env else s.env * 0.93 + pk * 0.07; g = 0.9 / max(s.env, s.PK * 0.12)
        sq = lambda v: v / (1 + 0.35 * np.abs(v)); xs, ys = seg[tau:] * g, seg[:-tau] * g
        pts = np.stack([(W // 2 + sq(xs) * s.R), (s.cy - sq(ys) * s.R)], 1).astype(np.int32).reshape(-1, 1, 2)
        s.buf *= 0.62; lay = np.zeros((H, W, 3), np.uint8); cv2.polylines(lay, [pts], False, hsv(0.52 + 0.03 * t, 0.85, 1), 2, cv2.LINE_AA)
        s.buf = np.maximum(s.buf, lay.astype(np.float32) * (0.55 + 0.45 * min(1.2, s.rn[f]))); return glow(np.clip(s.buf, 0, 255).astype(np.uint8), 1.3)

class HzPick:
    """聞こえている高さ → 形（12/19）。板・皿の大きさは固定（どの録音でも同じ Hz なら同じ形。高いほど細かい）。
    key(Hz) にいちばん近い形を選ぶ。同じ候補が 2 コマ続き、いまの形を hold 秒以上見せていたら替える。"""
    def __init__(s, modes, keyfn, hzkey, hold):
        s.modes = sorted(modes, key=keyfn); s.keys = np.array([keyfn(q) for q in s.modes]); s.hzkey = hzkey; s.hold = hold
        s.cur = None; s.cand = None; s.n = 0; s.since = 99.0; s.changes = 0; s.hist = [0.0]; s.cur_hz = 1.0; s.cand_hz = 0.0
    def update(s, f0, voiced, dt):
        s.since += dt
        if not voiced: s.n = 0; return s.cur, False
        s.hist = [f0]
        # 12/23（オーナー「声の音と合ってない」）：耳で同じ高さ（0.75 半音未満の違い）なら形を替えない。
        # 前は 14 Hz の違いでも形の候補が替わり、同じ音に聞こえるのに模様が入れ替わっていた（板の共鳴は 40 Hz ごとに並ぶため）。
        if s.cur is not None and abs(12 * np.log2(max(f0, 1.0) / s.cur_hz)) < 0.75: s.n = 0; return s.cur, False
        q = s.modes[int(np.argmin(np.abs(s.keys - s.hzkey(f0))))]
        s.n = s.n + 1 if (s.cand_hz and abs(12 * np.log2(max(f0, 1.0) / s.cand_hz)) < 0.75) else 1; s.cand_hz = f0
        if s.cur is None or (s.n >= 2 and s.since >= s.hold):
            ch = q != s.cur; s.cur, s.cur_hz, s.since, s.n = q, f0, 0.0, 0
            if ch: s.changes += 1
            return s.cur, ch
        return s.cur, False

class ModePick:
    """声の高さ→形の選び方（2026-12-18 オーナー「音変わってるのに塩の形変わってないことが多い」）
    前は「同じ候補が 9 コマ続いたら替える」だったので、高さが揺れる鳴き声では候補が毎回替わって数え直しになり、形がほとんど替わらなかった。
    いまは：直近 5 コマの高さの中央値を、録音のいちばんよく出る高さからの半音の差にして、半音 1 つ＝形 1 つずらす。
    いまの形から 0.6 半音以上離れ、いまの形を 0.25 秒以上見せていたら替える（ちらつき防止）。"""
    def __init__(s, modes, fm, keyfn, mid_key):
        # 見た目がほぼ同じ形（固有値が近いもの）はまとめる
        ms = sorted(modes, key=keyfn); u = []
        for q in ms:
            if not u or abs(keyfn(q) - keyfn(u[-1])) > 1e-6: u.append(q)
        s.modes = u; s.fm = fm; s.base = min(range(len(u)), key=lambda i: abs(keyfn(u[i]) - mid_key)); s.hist = []; s.cur = None; s.cur_st = None; s.since = 99.0; s.changes = 0; s.hold = 0.25
    def update(s, f0, voiced, dt):
        s.since += dt
        if not voiced: return s.cur, False
        s.hist = (s.hist + [f0])[-5:]; fs = float(np.median(s.hist)); st = 12 * np.log2(max(30.0, fs) / s.fm)
        if s.cur is None or (abs(st - s.cur_st) >= 0.6 and s.since >= s.hold):
            i = int(np.clip(s.base + round(st), 0, len(s.modes) - 1)); nm = s.modes[i]; ch = nm != s.cur
            s.cur, s.cur_st, s.since = nm, st, 0.0
            if ch: s.changes += 1
            return s.cur, ch
        return s.cur, False

class SpecStrip:
    """12/23（オーナー「出てる周波数と声の音が合ってない」）：模様の下に、録音のスペクトログラム（直近 3 秒、縦が高さ）を流し、
    いま形を決めている高さに印を付ける。見ている人が「この線の高さで形が決まっている」と確かめられるようにする。"""
    def __init__(s, y, band, n, w=860, h=84):
        m = y.mean(1); hop = SR // FPS; N = 2048; s.w, s.h = w, h; s.lo, s.hi = band[0] * 0.7, band[1] * 1.3
        win = np.hanning(N); pad = np.concatenate([np.zeros(N), m, np.zeros(N)]); fq = np.fft.rfftfreq(N, 1 / SR)
        ys = np.geomspace(s.lo, s.hi, h)[::-1]; idx = np.searchsorted(fq, ys).clip(1, len(fq) - 1)
        cols = np.zeros((h, n), np.float32)
        for f in range(n):
            c = N + f * hop; cols[:, f] = np.abs(np.fft.rfft(pad[c - N // 2:c + N // 2] * win))[idx]
        db = 20 * np.log10(cols + 1e-6); db = np.clip((db - np.percentile(db, 99.5) + 55) / 55, 0, 1)
        s.cols = (db ** 1.4 * 255).astype(np.uint8); s.n = n; s.span = int(3 * FPS)
    def yof(s, hz): return int(np.clip((s.h - 1) * (1 - np.log(max(hz, s.lo) / s.lo) / np.log(s.hi / s.lo)), 0, s.h - 1))
    def draw(s, fr, f, hz, voiced, x0, y0):
        a0 = f - s.span + 1; idx = np.arange(a0, f + 1) % s.n; strip = s.cols[:, idx]
        strip = cv2.resize(strip, (s.w, s.h), interpolation=cv2.INTER_LINEAR)
        st = np.clip(strip.astype(np.float32) * 1.25 + 14, 0, 255); rgb = np.stack([st * 0.80, st * 0.88, st], -1).astype(np.uint8)
        fr[y0:y0 + s.h, x0:x0 + s.w] = rgb; cv2.rectangle(fr, (x0 - 1, y0 - 1), (x0 + s.w, y0 + s.h), (70, 74, 80), 1)
        cv2.line(fr, (x0 + s.w - 1, y0), (x0 + s.w - 1, y0 + s.h), (90, 90, 90), 1)
        if voiced and hz > 0:
            yy = y0 + s.yof(hz); cv2.line(fr, (x0 + s.w - 40, yy), (x0 + s.w + 6, yy), (120, 220, 255), 3, cv2.LINE_AA)
            cv2.circle(fr, (x0 + s.w - 1, yy), 6, (120, 220, 255), -1, cv2.LINE_AA)

class Salt:
    """クラドニ図形：正方形の板（縁は自由）の振動の形 z=cos(nπx)cos(mπy) ± cos(mπx)cos(nπy)。塩は揺れの大きい所で跳ね、節（z=0）に集まる"""
    G = 300
    def __init__(s, y, f0, conf, rn):
        s.f0, s.conf, s.rn = f0, conf, rn; rng = np.random.default_rng(3); s.rng = rng
        # 板の固有の形（自由な縁の近似）φ = cos(nπx)cos(mπy) ± cos(mπx)cos(nπy)。中央で揺らすので、中央で動かない形（反対称など）は鳴らない
        s.pm = []
        for n in range(0, 19):
            for m in range(0, n + 1):
                for sg in ((1,) if n == m else (1, -1)):
                    if n == 0 and m == 0: continue
                    c0 = math.cos(n * math.pi / 2) * math.cos(m * math.pi / 2) * (1 + sg)
                    if abs(c0) > 1e-6: s.pm.append((n * n + m * m, n, m, sg, c0))
        s.modes = [(q / 4,) for q in range(4, 4 * 400)]  # 選ぶのは「いまの周波数」（n²+m² の 1/4 刻み）
        voiced = (rn > 0.25) & (conf > 6); fm = float(np.median(f0[voiced])) if voiced.sum() > 5 else float(np.median(f0))
        s.fbase = fm / 48.0  # 板の大きさ：いちばんよく出る高さが n²+m²≈48 の模様になる（12/19：110 は線が細かすぎた）
        s.N = 130000; s.p = rng.random((s.N, 2)); s.cache = {}; s.cur = None; s.cand = None; s.cnt = 0
        u = np.linspace(0, 1, s.G); s.U, s.V = np.meshgrid(u, u)
        s.S = 860 if not a.square else 900; s.ox = (W - s.S) // 2; s.oy = (H - s.S) // 2 if a.square else 590
        yy, xx = np.mgrid[0:s.S, 0:s.S]; r = np.hypot(xx - s.S * 0.35, yy - s.S * 0.3) / s.S
        s.plate = np.clip(np.stack([34 - 14 * r, 36 - 14 * r, 40 - 14 * r], -1), 8, 60).astype(np.float32)  # 暗い金属の板
        s.fshow = fm; s.pick = HzPick(s.modes, lambda q: q[0], lambda hz: hz / SALT_HZ, 0.12); s.kick = 0; s.dom = None  # 板は固定（24 cm・1 mm の鋼板）
        # 12/19：板に細いヘアライン（磨いた金属）と斜めの光、塩粒の明るさのばらつき
        hl = cv2.GaussianBlur(rng.normal(0, 1, (s.S, 1)).repeat(s.S, 1).astype(np.float32), (0, 0), 0.7) * 1.2
        s.plate = np.clip(s.plate + hl[..., None] + (18 * np.exp(-((xx + yy - s.S * 0.6) / (s.S * 0.35)) ** 2))[..., None], 6, 80).astype(np.float32)
        s.gb = (0.75 + 0.5 * rng.random(s.N)).astype(np.float32)
        s.strip = SpecStrip(y, CUR_BAND, len(f0), s.S) if not a.square else None; s.vo = False
    def phi(s, n, m, sg):
        k = ('phi', n, m, sg)
        if k not in s.cache: s.cache[k] = (np.cos(n * np.pi * s.U) * np.cos(m * np.pi * s.V) + sg * np.cos(m * np.pi * s.U) * np.cos(n * np.pi * s.V)).astype(np.float32)
        return s.cache[k]
    def field(s, mode):
        """周波数 f で板の中央を揺らした時の揺れ w = Σ φ(中央)·φ / (f_nm² − f² + i·f·f_nm/Q)。塩は |w| の小さい所（節）に集まる"""
        if mode not in s.cache:
            f = mode[0] * SALT_HZ; resp = []
            for key, n, m, sg, c0 in s.pm:
                fn = key * SALT_HZ; resp.append((c0 / complex(fn * fn - f * f, f * fn / SALT_Q), n, m, sg))
            resp.sort(key=lambda q: -abs(q[0])); top = [q for q in resp[:8] if abs(q[0]) > 0.04 * abs(resp[0][0])]
            wr = np.zeros_like(s.U, dtype=np.float32); wi = np.zeros_like(wr)
            for A, n, m, sg in top: P = s.phi(n, m, sg); wr += np.float32(A.real) * P; wi += np.float32(A.imag) * P
            az = np.hypot(wr, wi); az /= az.max() + 1e-9; gy, gx = np.gradient(az)
            s.cache[mode] = (az.astype(np.float32), gx.astype(np.float32) * s.G, gy.astype(np.float32) * s.G, top[0][1:])
        return s.cache[mode]
    def nearest(s, f):
        k2 = f / s.fbase; return min(s.modes, key=lambda q: abs(q[0] - k2) + 0.001 * q[1])
    def frame(s, f, t):
        s.step(f); return s.render(f)
    def step(s, f):
        voiced = s.rn[f] > 0.22 and s.conf[f] > 5
        md, ch = s.pick.update(float(s.f0[f]), voiced, 1 / FPS)
        if md is not None: s.cur = md
        if ch:
            dm = s.field(s.cur)[3]
            if dm != s.dom: s.kick = 16  # いちばん強く鳴る固有の形が替わった：塩が跳ねて新しい節へ
            s.dom = dm
        s.vo = voiced
        if voiced: s.fshow = float(s.f0[f])  # 表示の Hz はいま聞こえている高さ  # 形が替わったら、しばらく強く揺らして塩を新しい節へ
        if s.cur is not None:
            az, gx, gy, _ = s.field(s.cur); amp = min(1.3, s.rn[f]) if voiced else 0.04 * min(1, s.rn[f] * 4)
            if s.kick > 0: amp = max(amp, 0.6 + 0.08 * s.kick); s.kick -= 1  # 替わった直後は強く跳ね、0.5 秒で落ち着く
            for _ in range(5):
                ix = np.clip((s.p[:, 0] * (s.G - 1)).astype(np.int32), 0, s.G - 1); iy = np.clip((s.p[:, 1] * (s.G - 1)).astype(np.int32), 0, s.G - 1)
                z = az[iy, ix]; step = 0.016 * amp * z
                s.p += s.rng.normal(0, 1, s.p.shape) * (step[:, None] + 0.0011 * min(1.0, amp + 0.2))  # 12/19：節の上でも少し跳ねて、線に沿って散らばる（数珠つなぎにしない）
                s.p[:, 0] -= 0.00022 * amp * gx[iy, ix]; s.p[:, 1] -= 0.00022 * amp * gy[iy, ix]
                s.p = np.abs(s.p); s.p = 1 - np.abs(1 - s.p)  # 板の縁で跳ね返る
    def render(s, f):
        img = np.zeros((s.S, s.S), np.float32); ix = np.clip((s.p[:, 0] * (s.S - 1)).astype(np.int32), 0, s.S - 1); iy = np.clip((s.p[:, 1] * (s.S - 1)).astype(np.int32), 0, s.S - 1)
        wgt = s.gb
        if s.cur is not None:  # 12/23：大きく揺れている所の粒は跳ねて宙にあるので薄く（中央に煙のような雲が出ないように）
            az = s.field(s.cur)[0]; gx_ = np.clip((s.p[:, 0] * (s.G - 1)).astype(np.int32), 0, s.G - 1); gy_ = np.clip((s.p[:, 1] * (s.G - 1)).astype(np.int32), 0, s.G - 1)
            wgt = s.gb * (1 - 0.85 * np.clip(az[gy_, gx_] * 3, 0, 1))
        np.add.at(img, (iy, ix), wgt); dens = cv2.GaussianBlur(img, (0, 0), 2.2)
        v = 1 - np.exp(-(cv2.GaussianBlur(img, (0, 0), 0.8) * 0.9 + dens * 1.2))  # 粒の輪郭＋盛り上がり
        sh = np.roll(np.roll(1 - np.exp(-dens * 1.5), 5, 0), 4, 1)  # 塩の山の影（右下へ）
        pl = s.plate * (1 - 0.55 * sh[..., None])
        hi = np.clip(dens * 0.35, 0, 1)[..., None]  # 盛り上がった所ほど明るい
        salt = np.array([226, 220, 206], np.float32) * (1 - hi) + np.array([255, 252, 244], np.float32) * hi
        pl = pl * (1 - v[..., None]) + salt * v[..., None]
        fr = np.zeros((H, W, 3), np.uint8); fr[s.oy:s.oy + s.S, s.ox:s.ox + s.S] = np.clip(pl, 0, 255).astype(np.uint8)
        cv2.rectangle(fr, (s.ox - 2, s.oy - 2), (s.ox + s.S + 1, s.oy + s.S + 1), (90, 92, 98), 2, cv2.LINE_AA)
        cv2.circle(fr, (W // 2, s.oy + s.S // 2), 7, (70, 72, 78), -1, cv2.LINE_AA)  # 板を支える中央のねじ
        if s.strip is not None:
            y0 = s.oy - s.strip.h - 22; s.strip.draw(fr, f, s.fshow, s.vo, s.ox, y0)
            if s.cur is not None: cv2.putText(fr, f'{int(round(s.fshow)):,} Hz', (s.ox + s.S - 150, y0 + s.strip.h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (230, 230, 230), 2, cv2.LINE_AA)
        return fr


class Scene(Salt):
    """景色に重ねる（2026-12-06）：1枚の景色に、声の高さで計算した塩の模様を光としてうっすらにじませる。声が強いほどはっきり、止むと溶ける。文字なし（クレジットだけ小さく）"""
    def __init__(s, y, f0, conf, rn):
        super().__init__(y, f0, conf, rn); s.S = 1080; s.lit = 0.0
        im = cv2.cvtColor(cv2.imread(a.photo), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        h0, w0 = im.shape[:2]; tw = int(h0 * 9 / 16)
        if tw <= w0: x0 = int((w0 - tw) * a.focus); im = im[:, x0:x0 + tw]
        else: th = int(w0 * 16 / 9); y0 = (h0 - th) // 2; im = im[y0:y0 + th]
        BW, BH = int(W * 1.06), int(H * 1.06); im = cv2.resize(im, (BW, BH), interpolation=cv2.INTER_AREA)
        im = np.clip(im * np.array([1.05, 1.0, 0.9]) , 0, 1); im = np.clip((im - .5) * 1.06 + .5, 0, 1)  # 暖かく・少しだけ締める
        yy, xx = np.mgrid[0:BH, 0:BW]; r = np.hypot((xx - BW / 2) / (BW * .62), (yy - BH * .5) / (BH * .62)); im *= np.clip(1.08 - .45 * r ** 2, .45, 1)[..., None]
        s.bg = im; s.BW, s.BH = BW, BH
        yy, xx = np.mgrid[0:s.S, 0:s.S]; s.mask = np.clip(1 - (np.hypot(xx - s.S / 2, yy - s.S / 2) / (s.S / 2)) ** 2.2, 0, 1).astype(np.float32)
        s.col = np.array([1.0, .93, .78], np.float32); s.rng2 = np.random.default_rng(5)
    def render(s, f):
        s.lit += ((min(1.0, s.rn[f]) if (s.rn[f] > .22 and s.conf[f] > 5) else 0.0) - s.lit) * .07
        t = f / FPS; z = 1.0 + .02 * (1 + math.sin(t * 2 * math.pi / a.sec)) / 2  # ループに合わせた、ごくゆっくりした息
        cw, ch = int(s.BW / z), int(s.BH / z); x0, y0 = (s.BW - cw) // 2, (s.BH - ch) // 2
        bg = cv2.resize(s.bg[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LINEAR)
        img = np.zeros((s.S, s.S), np.float32); ix = np.clip((s.p[:, 0] * (s.S - 1)).astype(np.int32), 0, s.S - 1); iy = np.clip((s.p[:, 1] * (s.S - 1)).astype(np.int32), 0, s.S - 1)
        np.add.at(img, (iy, ix), 1.0); img = cv2.GaussianBlur(img, (0, 0), 1.6); v = (1 - np.exp(-img * 1.4)) * s.mask
        v = v + cv2.GaussianBlur(v, (0, 0), 9) * .9  # にじみ
        D = int(W * 1.25); vv = cv2.resize(v, (D, D)); lay = np.zeros((H, W), np.float32); cy = int(H * .52)
        sx0 = (D - W) // 2; y_top = cy - D // 2; a0 = max(0, -y_top); a1 = min(D, H - y_top)
        lay[y_top + a0:y_top + a1] = vv[a0:a1, sx0:sx0 + W]
        al = (.10 + .62 * s.lit) * lay[..., None] * s.col
        out = 1 - (1 - bg) * (1 - np.clip(al, 0, 1))
        out += s.rng2.normal(0, .022, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)  # フィルムの粒
        return (np.clip(out, 0, 1) * 255).astype(np.uint8)

class Warp:
    """景色が歪む（2026-12-06、オーナー「画面がサイケに歪む感じ」）：1枚の景色を、声で動く流れ（二重のドメインワープ）で液体のように歪ませる。
    声の強さ＝歪みの大きさ、声の高さ＝うねりの細かさと色のずれ、声の立ち上がり＝中心から広がる波紋。色は場所ごとに色相がゆれ、RGB が少しずれる。
    ループの長さで周期が閉じるので、つなぎ目なく回る。写真は CC0、歪みは音から計算したもの"""
    def __init__(s, y, f0, conf, rn):
        s.f0, s.conf, s.rn = f0, conf, rn
        voiced = (rn > 0.22) & (conf > 5); lf = np.log(np.clip(f0, 50, 20000)); s.lo, s.hi = (np.percentile(lf[voiced], 5), np.percentile(lf[voiced], 95)) if voiced.sum() > 5 else (lf.min(), lf.max() + 1e-3)
        im = cv2.cvtColor(cv2.imread(a.photo), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        h0, w0 = im.shape[:2]; tw = int(h0 * 9 / 16)
        if tw <= w0: x0 = int((w0 - tw) * a.focus); im = im[:, x0:x0 + tw]
        else: th = int(w0 * 16 / 9); y0 = (h0 - th) // 2; im = im[y0:y0 + th]
        s.M = 1.12; BW, BH = int(W * s.M), int(H * s.M); s.bg = np.ascontiguousarray(cv2.resize(im, (BW, BH), interpolation=cv2.INTER_AREA)); s.BW, s.BH = BW, BH
        s.w, s.h = W // 4, H // 4; ys, xs = np.mgrid[0:s.h, 0:s.w].astype(np.float32); s.u = xs / s.w; s.v = ys / s.h * (H / W)
        s.amp = 0.0; s.p = 0.5; s.prev = None; s.rip = []; s.last = 0.0; s.om = 2 * math.pi / a.sec
    def frame(s, f, t):
        r = s.rn[f]; voiced = r > 0.22 and s.conf[f] > 5
        if voiced: s.p += (np.clip((np.log(max(50, s.f0[f])) - s.lo) / max(1e-3, s.hi - s.lo), 0, 1) - s.p) * .06
        tgt = min(1.2, r) if voiced else 0.0; s.amp += (tgt - s.amp) * (.18 if tgt > s.amp else .04)
        if voiced and r - s.last > .25 and (not s.rip or t - s.rip[-1][0] > .45): s.rip.append((t, min(1.0, r)))
        s.last = r; s.rip = [q for q in s.rip if t - q[0] < 3.0]
        om, u, v = s.om, s.u, s.v; k = .7 + 1.1 * s.p; st = .016 + .04 * s.amp
        # 二重のドメインワープ（周期は om の整数倍でループに閉じる）
        qx = np.sin(2 * math.pi * k * v + om * 2 * t) + .6 * np.sin(2 * math.pi * 1.7 * k * u - om * 3 * t + 1.3)
        qy = np.sin(2 * math.pi * k * u - om * 1 * t + .7) + .6 * np.sin(2 * math.pi * 1.3 * k * v + om * 4 * t)
        u2, v2 = u + .12 * qx, v + .12 * qy
        dx = np.sin(2 * math.pi * .9 * k * v2 + om * 3 * t) + .35 * np.sin(2 * math.pi * 1.6 * k * u2 + om * 5 * t)
        dy = np.sin(2 * math.pi * .9 * k * u2 - om * 2 * t + 2.1) + .35 * np.sin(2 * math.pi * 1.7 * k * v2 - om * 6 * t)
        dx *= st; dy *= st
        cx, cy = .5, .5 * H / W
        for t0, aa in s.rip:
            e = t - t0; rr = np.hypot(u - cx, v - cy) + 1e-4; w_ = aa * .03 * np.exp(-e * 1.4) * np.sin(2 * math.pi * (rr * 9 - e * 1.6)) * np.exp(-((rr - e * .32) / .18) ** 2)
            dx += w_ * (u - cx) / rr; dy += w_ * (v - cy) / rr
        z = 1.0 + .03 * (1 - math.cos(om * t)) / 2
        X0 = ((u + dx - .5) / z + .5) * s.BW; Y0 = (((v + dy) / (H / W)) - .5) / z * s.BH + s.BH / 2
        DX, DY = (dx / (H / W)) * 0 + dx * s.BW, dy / (H / W) * s.BH
        X0 = cv2.resize(X0.astype(np.float32), (W, H)); Y0 = cv2.resize(Y0.astype(np.float32), (W, H)); cs = .10 + .22 * s.amp
        DX = cv2.resize(DX.astype(np.float32), (W, H)) * cs; DY = cv2.resize(DY.astype(np.float32), (W, H)) * cs
        f32 = lambda q: np.ascontiguousarray(q, dtype=np.float32)
        R = cv2.remap(s.bg[..., 0], f32(X0 + DX), f32(Y0 + DY), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        G = cv2.remap(s.bg[..., 1], f32(X0), f32(Y0), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        B = cv2.remap(s.bg[..., 2], f32(X0 - DX), f32(Y0 - DY), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        out = np.stack([R, G, B], -1)
        # 色相のゆれ（場所と時間で変わる虹色のにじみ）
        hsv = cv2.cvtColor((np.clip(out, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
        hs = (np.sin(2 * math.pi * (1.1 * u + .7 * v) + om * 2 * t) * (5 + 16 * s.amp + 6 * s.p))
        hsv[..., 0] = (hsv[..., 0] + cv2.resize(hs.astype(np.float32), (W, H))) % 180
        hsv[..., 1] = np.clip(hsv[..., 1] * (1.12 + .2 * s.amp), 0, 255)
        out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32) / 255
        if s.prev is not None: out = out * .8 + s.prev * .2
        s.prev = out
        yy, xx = np.mgrid[0:H:4, 0:W:4]; vg = np.clip(1.1 - .5 * (((xx - W / 2) / (W * .6)) ** 2 + ((yy - H / 2) / (H * .6)) ** 2), .5, 1).astype(np.float32)
        out = out * cv2.resize(vg, (W, H))[..., None]
        return (np.clip(out, 0, 1) * 255).astype(np.uint8)

class Fractal:
    """フラクタル（2026-12-06、オーナー「フラクタル面白い」）：ジュリア集合 z→z²+c。c の向きを声の高さで、半径を声の強さで動かす。
    ゆっくり寄っていく。色は暖色から虹色へ。形は式と音から計算したもの（加工した写真ではない）"""
    def __init__(s, y, f0, conf, rn):
        s.f0, s.conf, s.rn = f0, conf, rn; s.w, s.h = W // 2, H // 2
        voiced = (rn > 0.25) & (conf > 6); lf = np.log(np.clip(f0, 50, 20000)); s.lo, s.hi = (np.percentile(lf[voiced], 5), np.percentile(lf[voiced], 95)) if voiced.sum() > 5 else (lf.min(), lf.max() + 1e-3)
        xs = np.linspace(-1, 1, s.w) * (s.w / s.h); ys = np.linspace(-1, 1, s.h); s.X, s.Y = np.meshgrid(xs, ys)
        s.th = 0.0; s.amp = 0.0; s.p = 0.0
    def frame(s, f, t):
        voiced = s.rn[f] > 0.22 and s.conf[f] > 5
        if voiced: s.p += ((np.log(max(50, s.f0[f])) - s.lo) / max(1e-3, s.hi - s.lo) - s.p) * .08
        s.amp += ((min(1.2, s.rn[f]) if voiced else 0) - s.amp) * .08
        ang = 2.1 + 1.1 * np.clip(s.p, 0, 1) + .25 * math.sin(2 * math.pi * t / a.sec); r = .7885 - .02 + .03 * s.amp
        c = r * complex(math.cos(ang), math.sin(ang))
        zoom = 1.45 * (0.82 ** (0.5 - 0.5 * math.cos(2 * math.pi * t / a.sec)))  # ループに合わせて寄って戻る
        rot = .15 * math.sin(2 * math.pi * t / a.sec)
        Z = (s.X + 1j * s.Y) * zoom * np.exp(1j * rot); N = 90; it = np.zeros(Z.shape, np.float32); alive = np.ones(Z.shape, bool)
        for k in range(N):
            Z[alive] = Z[alive] * Z[alive] + c; esc = alive & (np.abs(Z) > 4); it[esc] = k + 1 - np.log2(np.log(np.abs(Z[esc]) + 1e-9) + 1e-9); alive &= ~esc
        v = np.where(alive, 0, it / N).astype(np.float32)
        hue = (0.02 + 0.9 * v + 0.08 * t / a.sec + 0.15 * s.amp) % 1.0
        sat = np.clip(.5 + .45 * v, 0, 1); val = np.clip((v - .03) * 1.7, 0, 1) ** .85 * (~alive) + alive * .03
        hsv = np.stack([hue * 179, sat * 255, val * 255], -1).astype(np.uint8); rgb = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
        rgb = cv2.resize(rgb, (W, H), interpolation=cv2.INTER_CUBIC)
        return glow(rgb, .5)

class Water:
    """水面の模様（サイマティクス・ファラデー波）。丸い皿の水を声の高さで揺らすと、水面に S 回対称（4・6・8・10・12）の定在波ができる。
    12/19：前は 1 つのベッセル関数（同心円が主）をぼかして描いていて、暗くて CG っぽかった。いまは S 方向の波を重ねた定在波で、
    水面の等高線（明かりの映り込みの線）と波の頂を、くっきり描く。皿の縁の近くは縁に沿う輪の波。高さ → 波の細かさ（k ∝ f^(2/3)）。"""
    G = 720
    def __init__(s, y, f0, conf, rn):
        s.f0, s.conf, s.rn = f0, conf, rn
        # 皿の固有の形：J_n(j r/a)cos(nθ)、j は J_n' の零点（縁で水が出入りしない）。ka が 150 までの全部
        s.dm = []
        for n in range(0, 150):
            z = jnp_zeros(n, 60) if n > 0 else jnp_zeros(0, 60)
            z = [x for x in z if x < 150]
            if not z: break
            s.dm += [(float(x), n) for x in z]
        s.modes = [(q / 20,) for q in range(20 * 2, 20 * 150)]  # 選ぶのは「いまの ka」（0.05 刻み）
        voiced = (rn > 0.25) & (conf > 6); fm = float(np.median(f0[voiced])) if voiced.sum() > 5 else float(np.median(f0))
        c = np.linspace(-1, 1, s.G); s.X, s.Y = np.meshgrid(c, c); s.R = np.hypot(s.X, s.Y); s.mask = (s.R <= 1).astype(np.float32)
        s.win = np.clip(1 - (s.R / 0.92) ** 8, 0, 1)
        s.vis = (s.mask * s.win) > 0.5  # 12/24：光の強さは見えている所の傾きで決める（縁の傾きに合わせると J0 の輪が暗くなって何も見えなかった・お寺の鐘）
        s.cache = {}; s.cur = None; s.prev = None; s.mix = 1.0; s.ph = 0.0; s.amp = 0.0
        s.S = 880 if not a.square else 920; s.ox = (W - s.S) // 2; s.oy = (H - s.S) // 2 if a.square else 580
        s.pick = HzPick(s.modes, lambda q: q[0], lambda hz: water_ka(hz), 0.25)  # 皿は固定（半径 5 mm の水）。ka は波の式から
        s.fshow = fm; s.strip = SpecStrip(y, CUR_BAND, len(f0), s.S) if not a.square else None
        s.base = (np.array([9, 13, 20], np.float32)[None, None] * (0.55 + 0.8 * (1 - s.R[..., None]))) * s.mask[..., None]
    def mode_field(s, j, n):
        k = ('m', j, n)
        if k not in s.cache:
            F = (jv(n, j * s.R) * np.cos(n * np.arctan2(s.Y, s.X)) * s.mask).astype(np.float32); F /= np.abs(F).max() + 1e-9; s.cache[k] = F
        return s.cache[k]
    def field(s, md):
        """ファラデー波の模様の決まり方（実験で知られていること）：
        - 皿が波長に比べて小さい（ka < 15、直径が波長のおよそ 5 倍まで）：皿の固有の形が 1 つ立つ。ka にいちばん近い J_n' の零点の形。
        - それより細かい波：粘りの少ない水では、波長 2π/k の正方形の格子（2 方向の定在波の重なり）。縁では水面が縁に沿った輪の波になる。"""
        if md not in s.cache:
            ka = md[0]
            if ka < 15:
                j, n = min(s.dm, key=lambda q: abs(q[0] - ka)); h = s.mode_field(j, n)
            else:
                # 12/23：格子（点の並び）をやめ、丸い皿の固有の形のうち、いまの ka のごく近く（±0.6）にあるものを重ねる。
                # 皿の中の定在波は、その周波数で立てる固有の形の重ね合わせなので、物理の範囲を出ない。同じ位相で重ねるので左右対称の曼荼羅になる。
                near = [(j, n) for j, n in s.dm if abs(j - ka) < 0.6 and n % 2 == 0]
                if not near: near = [min(s.dm, key=lambda q: abs(q[0] - ka))]
                h = np.zeros_like(s.R, dtype=np.float32)
                for j, n in near: h += np.float32(np.exp(-((j - ka) / 0.35) ** 2)) * s.mode_field(j, n)
                h = (h / (np.abs(h).max() + 1e-9) * s.mask).astype(np.float32)
            s.cache[md] = h
        return s.cache[md]
    def frame(s, f, t):
        voiced = s.rn[f] > 0.22 and s.conf[f] > 5
        md, ch = s.pick.update(float(s.f0[f]), voiced, 1 / FPS)
        if s.cur is None and md is not None: s.cur = md
        elif ch: s.prev, s.cur, s.mix = s.cur, md, 0.0
        s.amp = s.amp * 0.85 + (min(1.2, s.rn[f]) if voiced else 0.0) * 0.15; s.ph += 2 * np.pi * 0.7 / FPS; s.mix = min(1.0, s.mix + 0.11)
        fr = np.zeros((H, W, 3), np.uint8)
        if s.cur is not None:
            # 替わる時は混ぜない：前の模様が暗くなって消え、次の模様が浮かぶ（混ぜると対称でない中途半端な形が映る）
            old = s.prev is not None and s.mix < 0.5; hgt = s.field(s.prev if old else s.cur); fade = abs(1 - 2 * s.mix) if s.prev is not None and s.mix < 1 else 1.0
            hgt = hgt * (0.8 + 0.2 * np.cos(s.ph))  # 水面がゆっくり上下する
            # 12/23（オーナー「質感を改善」）：等高線を線で描くのをやめ、水面に「輪の形の照明」が映り込む見え方にする（サイマスコープの撮り方）。
            # 水面の傾き |∇h| が、照明の輪の角度に合う所だけ光る。傾きの大きさだけで決まるので、波の頂・谷の両側に細い光の輪が 2 本ずつ出る。
            gy, gx = np.gradient(hgt * (0.35 + 0.65 * min(1.0, s.amp * 1.6))); sl = np.hypot(gx, gy); smax = float(np.percentile(sl[s.vis], 99.5)) + 1e-9; sl = sl / smax
            ring1 = np.exp(-((sl - 0.55) / 0.07) ** 2); ring2 = 0.55 * np.exp(-((sl - 0.25) / 0.05) ** 2); top = 0.35 * np.exp(-(sl / 0.03) ** 2) * np.clip(hgt / (np.abs(hgt).max() + 1e-9), 0, 1)
            L = (ring1 + ring2 + top) * s.mask * s.win * (0.15 + 0.85 * fade)
            warm = np.array([255, 236, 205], np.float32); cool = np.array([170, 205, 255], np.float32)
            col = s.base + (ring1 * s.mask * s.win * (0.15 + 0.85 * fade))[..., None] * warm + ((ring2 + top) * s.mask * s.win * (0.15 + 0.85 * fade))[..., None] * cool
            col = np.clip(col, 0, 255).astype(np.uint8)
        else:
            col = np.clip(s.base, 0, 255).astype(np.uint8)
        col = cv2.resize(col, (s.S, s.S), interpolation=cv2.INTER_AREA)
        fr[s.oy:s.oy + s.S, s.ox:s.ox + s.S] = col
        cv2.circle(fr, (W // 2, s.oy + s.S // 2), s.S // 2 + 3, (120, 130, 140), 3, cv2.LINE_AA)
        if voiced: s.fshow = float(s.f0[f])
        fr = glow(fr, 0.7)
        if s.strip is not None:
            y0 = s.oy - s.strip.h - 22; s.strip.draw(fr, f, s.fshow, voiced, s.ox, y0)
            if s.cur is not None: cv2.putText(fr, f'{int(round(s.fshow)):,} Hz', (s.ox + s.S - 150, y0 + s.strip.h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (230, 230, 230), 2, cv2.LINE_AA)
        return fr

class Print:
    """声紋：対数の高さ軸のスペクトログラム。鳴った所まで描かれ、いまの位置に光る線"""
    def __init__(s, y, f0, conf, rn, band):
        m = y.mean(1); s.n = len(f0); hop = SR // FPS; N = 4096; win = np.hanning(N); pad = np.concatenate([np.zeros(N), m, np.zeros(N)]); fq = np.fft.rfftfreq(N, 1 / SR)
        lo, hi = max(40, band[0] / 2), min(20000, band[1] * 1.3); s.rows = 820; edges = np.geomspace(lo, hi, s.rows + 1)
        ctr = np.sqrt(edges[1:] * edges[:-1]); S = np.zeros((s.rows, s.n * 2))
        for c in range(s.n * 2):
            ce = N + c * hop // 2; sp = np.abs(np.fft.rfft(pad[ce - N // 2:ce + N // 2] * win)); S[:, c] = np.interp(ctr, fq, sp)
        D = 20 * np.log10(S + 1e-8); lo_, hi_ = np.percentile(D, 70), np.percentile(D, 99.8); s.img = np.clip((D - lo_) / (hi_ - lo_), 0, 1)[::-1]
        s.cmap = cv2.applyColorMap((s.img * 255).astype(np.uint8), cv2.COLORMAP_INFERNO)[..., ::-1]
        s.top = 160 if a.square else 600; s.h = 760 if a.square else 840; s.cmap = cv2.resize(s.cmap, (s.n * 2, s.h)); s.cols = s.n * 2
        s.pxs = 6  # 1秒 = 2*FPS 列 → 1列 6px で 1 秒 360px
        s.lo, s.hi = lo, hi
    def frame(s, f, t):
        fr = np.zeros((H, W, 3), np.uint8); play = int(W * 0.72); c = f * 2
        x0c = c - play // s.pxs; seen = s.cmap[:, max(0, x0c):c + 1]
        if seen.shape[1]:
            img = cv2.resize(seen, (seen.shape[1] * s.pxs, s.h), interpolation=cv2.INTER_LINEAR); xs = play - img.shape[1] + s.pxs
            a0 = max(0, -xs); fr[s.top:s.top + s.h, max(0, xs):max(0, xs) + img.shape[1] - a0] = img[:, a0:a0 + W - max(0, xs)][:, :W - max(0, xs)]
        cv2.line(fr, (play + s.pxs, s.top - 10), (play + s.pxs, s.top + s.h + 10), (255, 240, 200), 2, cv2.LINE_AA)
        for hz in (100, 200, 500, 1000, 2000, 5000, 10000):
            if s.lo < hz < s.hi:
                yy = s.top + int(s.h * (1 - math.log(hz / s.lo) / math.log(s.hi / s.lo)))
                cv2.putText(fr, f'{hz // 1000}k' if hz >= 1000 else str(hz), (24, yy + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 150, 150), 1, cv2.LINE_AA)
        return glow(fr, 0.6)

def make(style, rid):
    r = recs[rid]; assert allowed(r), rid; nj, ne, pj, pe, band = SP[rid]; sec = a.sec
    od = os.path.join(a.out, f'{style}{a.tag}_{rid}{SUF}'); os.makedirs(od, exist_ok=True)
    x2 = decode(src(rid))
    if len(x2) / SR < sec + 0.5: sec = max(5.0, round(len(x2) / SR - 0.5, 1)); a.sec = sec  # 録音が短い時は、無音で埋めずに動画を短くする（12/23）
    st = pick_start(x2, band, sec); y = loudnorm(loopcut(x2, st, sec), os.path.join(od, 'audio.wav'))
    n = int(sec * FPS); f0, conf, rn = pitch_track(y.mean(1), band, n); global CUR_BAND; CUR_BAND = band
    V = {'phase': Phase, 'salt': Salt, 'water': Water, 'scene': Scene, 'fractal': Fractal, 'warp': Warp}.get(style)
    vis = V(y, f0, conf, rn) if V else Print(y, f0, conf, rn, band)
    vj, ve, how_j, how_e = VERB[style]; q = T(nj + vj, ne + ve); place = T(pj, pe)
    ans = T(f'{nj}' + (f'（{pj}）' if pj else ''), ne + (f' — {pe}' if pe else '')) + '\n' + T({'fractal': '形は、この声で式を動かして描いたもの', 'scene': '', 'warp': '', 'phase': '形は、この声の波から描いたもの', 'salt': '塩は「揺れない線」に集まります', 'water': '声が高いほど細かい模様に', 'print': '明るい線が、声の高さの動き'}[style],
                                                                                         {'fractal': 'Computed from this call', 'scene': '', 'warp': '', 'phase': 'Drawn from the sound wave itself', 'salt': 'Salt gathers where the plate stays still', 'water': 'Higher notes make finer patterns', 'print': 'The bright line traces the pitch'}[style])
    if style in ('scene', 'fractal', 'warp'):
        ans = ''
        def _fn(d):
            yy = 1640
            d.text((60, yy), T(f'音：{nj} — {r["author"]} · {r["license"]}', f'Sound: {ne} — {r["author"]} · {r["license"]}')[:70], font=font(0, 22), fill=(236, 230, 216, 200), stroke_width=2, stroke_fill=(0, 0, 0, 160))
            d.text((60, yy + 32), (T('景色：', 'Scene: ') + a.photo_credit + ' · ' if a.photo_credit else '') + (T('形は声の高さと強さで式を動かして計算', 'Shape computed from the pitch and loudness') if style == 'fractal' else T('歪みは音から計算', 'Warp computed from the sound') if style == 'warp' else T('模様は音から計算（シミュレーション）', 'Pattern computed from the sound (simulation)')), font=font(0, 20), fill=(220, 214, 200, 185), stroke_width=2, stroke_fill=(0, 0, 0, 160))
        _ov = rgba(_fn); ov = lambda t, f: _ov
    else:
        sim = T(*SIM[style]) if style in SIM else None; ov = overlays(q, ans, r, sim, None)
    if a.frames:
        want = sorted(int(x) for x in a.frames.split(','))
        for f in range(max(want) + 1):
            fr = vis.frame(f, f / FPS)
            if f in want: cv2.imwrite(os.path.join(od, f'f{f:04d}.jpg'), cv2.cvtColor(comp(fr, ov(f / FPS, f)), cv2.COLOR_RGB2BGR))
        print('frames', od, flush=True); return
    mp4 = os.path.join(od, f'saww_{style}{a.tag}_{rid}{SUF}.mp4')
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', os.path.join(od, 'audio.wav'), '-map', '0:v', '-map', '1:a', *ENC.V_FINAL, *ENC.A_FINAL, '-t', str(sec), mp4], stdin=subprocess.PIPE)
    # 最初のコマから模様が見えるように、塩は数秒ぶん先に動かしておく（音は流さない準備運動）
    if style == 'salt':
        for f in range(min(n, 90)): vis.frame(f % n, 0)
        vis.cur = vis.cur  # そのまま
    # 12/24：水面も最初のコマから模様を見せる（前は最初の声まで暗い皿だった）。最初に声のあるコマの高さの形を、静かに立てておく
    if style == 'water':
        vv = np.where((vis.rn > 0.22) & (vis.conf > 5))[0]
        if len(vv):
            md, _ = vis.pick.update(float(vis.f0[vv[0]]), True, 1.0); vis.cur = md; vis.amp = min(1.2, float(vis.rn[vv[0]])); vis.pick.changes = 0
    for f in range(n):
        t = f / FPS; fr = vis.frame(f, t); ff.stdin.write(np.ascontiguousarray(comp(fr, ov(t, f))).tobytes())
    ff.stdin.close(); ff.wait()
    cr = f"{r.get('title') or rid} — {r['author']} / {r['license']} {r.get('licenseURL') or ''}\nSource / 出典: {r.get('url') or ''}\nLocation / 録音地: {' · '.join(v for v in [(meta.get(rid) or {}).get('recordedArea'), (meta.get(rid) or {}).get('recordedCountry')] if v) or '記載なし'}"
    J = ' ' if LANG == 'en' else ''; hook = q.replace('\n', J)
    if style in ('scene', 'warp'): cr += f"\nScene / 景色: {a.photo_credit} (CC0){(' — ' + a.photo_place) if a.photo_place else ''}"
    if LANG == 'en':
        cap = f"[YouTube Shorts title]\n{hook} (real recording) #Shorts\n\n[Caption]\n{hook}\n{how_e}\n\n{ne}{(' — ' + pe) if pe else ''}. Real field recording — nothing added.\n\n▶ Play this sound in the free web app: https://{URL}/\n\n— Recording credit —\n{cr}\nChanges: excerpt (start {st:.1f} s), loudness adjusted, visual added\n\n#naturesounds #fieldrecording #fractal #cymatics #soundvisualization #shapeofsound #shorts #saww\n"
    else:
        cap = f"[YouTube Shorts title]\n{hook}【本物の録音】 #Shorts\n\n[Caption]\n{hook}\n{how_j}\n\n{ne}{(' — ' + pe) if pe else ''}. Real field recording.\n\n▶ この音をアプリで鳴らす（無料）: https://{URL}/\n\n— Recording credit / 録音クレジット —\n{cr}\nChanges / 加工: excerpt (start {st:.1f} s), loudness adjusted, visual added / 抜粋・音量の調整・映像の追加\n\n#音の形 #自然の音 #フィールドレコーディング #フラクタル #クラドニ図形 #サイマティクス #shorts #naturesounds #saww\n"
    if not a.square: open(os.path.join(od, 'caption.txt'), 'w', encoding='utf-8').write(cap)
    if hasattr(vis, 'pick'): print('mode_changes', vis.pick.changes, 'modes', len(vis.pick.modes), flush=True)
    print('made', mp4, flush=True); return mp4

for job in [x for x in a.make.split(',') if x]:
    st_, rid = job.split(':'); make(st_, rid)
