#!/usr/bin/env python3
"""いろいろな映像の型（2026-12-03〜）。
オーナー（12/03）「動画の感じが一辺倒、まだ収束させるのは早い、もっと伸びてる動画の感じ参考にしていろんなパターン作る」。
伸びている短尺の型（opus.pro「11 Editing Aesthetics 2026」、AIR「13 types of Shorts」）から、SAE の実録音だけで正直に作れるものを選んだ：
  scope  … 音に反応するネオンの線（audio-reactive abstract loop）。音の波形そのものを「位相の図」として描く
  ripple … 音の1粒ごとに水面の波紋（hands-only ASMR／satisfying 系の見た目）
  list3  … 3連発のカウントダウン（○○な自然の音 3選。テンポの速い切り替え）
  slow   … 速さを変えると聞こえ方が変わる（「1/4倍速にすると」。加工したことを画面と説明欄に明記）
  pov    … POV の一言＋雨粒・ぼけの光（ながら見の雰囲気もの）
  radial … 円形の周波数バー（ミュージックビジュアライザー型）＋正体の札
音は録音そのもの（slow だけ速さを変える）。映像は音から作る。録音は CC0・PD・CC BY だけ。クレジットは画面と説明欄に。効能はうたわない。
使い方：python3 tools/make_variety.py --app ../audio-ecosystem/index.html --out <出力> --styles scope,ripple,list3,slow,pov,radial [--only <style>:<id>[+id2+id3]]
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'reels')); import encode as ENC  # 書き出しの設定（tools/reels/encode.py）
import argparse, json, math, os, re, subprocess, sys, colorsys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc' if os.path.exists('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc') else '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FR = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
URL = 'sawwaudio.github.io/audio-ecosystem'
W, H, FPS, SR = 1080, 1920, 30, 48000
CX = 480  # 右 120px は YouTube のボタンの帯なので文字は避ける

# 型ごとの既定の録音と言葉（台帳に書いてあることだけ）
DEFAULT = {
    'scope': {'ids': ['wolf'], 'sec': 12, 'q': 'オオカミの遠吠えを\n「線」で描くと', 'a': 'オオカミの群れ（フランス・ヴェルコール）\n線は、この音の波から描いたもの', 'en': 'Wolves howling, Vercors, France — the line is drawn from the sound wave'},
    'ripple': {'ids': ['forest-drips-after-storm'], 'sec': 12, 'q': '嵐のあと、\n森の木から落ちる\nしずくの音', 'a': '波紋は、音の1粒ごとに\n広がるようにしています', 'en': 'Water dripping from forest trees after a thunderstorm'},
    'list3': {'ids': ['european-nightjar', 'yellowstone-elk-bugle', 'loon-1'], 'sec': 15, 'title': '正体を当てたら\nすごい自然の音\n3連発',
              'names': ['ヨーロッパヨタカ\n（英国・ウェールズ）', 'エルク（ワピチ）の\n発情期の鳴き声\n（イエローストーン）', 'ハシグロアビ\n（米国ウィスコンシン州）'],
              'en': 'European nightjar · Elk bugle · Common loon'},
    'slow': {'ids': ['nightingale-vendee'], 'sec': 16, 'q': 'ナイチンゲールの歌を\n4分の1の速さにすると', 'a': '0.25倍速（音の高さも2オクターブ下がる）\nフランス・ヴァンデ県の録音', 'en': 'Nightingale song, then the same notes at 0.25× speed'},
    'pov': {'ids': ['kyoto-rain'], 'sec': 14, 'lines': ['POV：', '京都、雨の夜。', '録音機を置いて', 'ただ聴くだけ。'], 'en': 'Rainy night in Kyoto — real field recording'},
    'radial': {'ids': ['yellowstone-old-faithful'], 'sec': 14, 'q': '世界一有名な\n間欠泉の音', 'a': 'オールド・フェイスフル間欠泉\n（イエローストーン・人の少ない晩秋に録音）', 'en': 'Old Faithful geyser, Yellowstone'},
}

# 英語版（2026-12-03 オーナー「英語、外国語圏にも向けて動画作ってね」）。言うことは日本語版と同じ（台帳にあることだけ）
EN = {
    'scope': {'q': 'What a wolf howl\nlooks like\nas a line', 'a': 'Wolves howling — Vercors, France\nThe line is drawn from the sound wave'},
    'ripple': {'q': 'Water dripping\nfrom forest trees\nafter a storm', 'a': 'A ripple appears\nfor every drop you hear'},
    'list3': {'title': '3 nature sounds\nmost people\ncan\'t name', 'names': ['European nightjar\n(Wales, UK)', 'Elk bugle — rutting call\n(Yellowstone, USA)', 'Common loon\n(Wisconsin, USA)']},
    'slow': {'q': 'Nightingale song,\nslowed down 4×', 'a': '0.25× speed (pitch drops 2 octaves)\nRecorded in Vendée, France'},
    'pov': {'lines': ['POV:', 'A rainy night in Kyoto.', 'Just a recorder', 'and the rain.']},
    'radial': {'q': 'The sound of\nthe world\'s most\nfamous geyser', 'a': 'Old Faithful, Yellowstone\n(recorded in late fall, no crowds)'},
}
ap = argparse.ArgumentParser(); ap.add_argument('--lang', default='ja', choices=['ja', 'en']); ap.add_argument('--app', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--styles', default='scope,ripple,list3,slow,pov,radial'); ap.add_argument('--day', default=''); ap.add_argument('--shapes', default='')
a = ap.parse_args(); LANG = a.lang; T = lambda ja, en: en if LANG == 'en' else ja; SUF = '_en' if LANG == 'en' else ''
h = open(a.app, encoding='utf-8').read(); appdir = os.path.dirname(os.path.abspath(a.app))
blk = lambda i: json.loads(re.search(r'id="%s">(.*?)</script>' % i, h, re.S).group(1))
recs = {r['id']: r for r in blk('ae-recordings')}; man = blk('ae-audio-manifest')['recordings']; meta = blk('ae-wildlife-meta')
def allowed(r):
    L = r['license']; return (L.startswith('CC0') or L == 'Public domain' or L.startswith('CC BY ')) and 'SA' not in L and 'NC' not in L
def src(i): e = man[i]; return os.path.normpath(os.path.join(appdir, (e.get('pcm') or e['compat'])['parts'][0]['path']))
def decode(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)
F = {}
def font(b, n):
    if (b, n) not in F: F[(b, n)] = ImageFont.truetype(FB if b else FR, n)
    return F[(b, n)]

def pick(x2, sec):
    """最初の0.5秒に強い立ち上がりがあり、全体もよく鳴っている開始位置"""
    x = x2.mean(1); dur = len(x) / SR
    env = np.sqrt(np.convolve(x ** 2, np.ones(SR // 50) / (SR // 50), 'same'))[::SR // 100]
    flux = np.maximum(0, np.diff(env, prepend=env[0])); best, bs = 0.0, -1
    for s in np.arange(0, max(0.01, dur - sec - 0.6), 0.1):
        i0 = int(s * 100)
        if i0 + 50 > len(flux): break
        sc = flux[i0:i0 + 50].max() * 0.6 + env[i0:i0 + int(sec * 100)].mean() * 0.4 + env[i0:i0 + 30].mean() * 0.5
        if sc > bs: bs, best = sc, float(s)
    return best
def loopcut(x2, st, sec, xf=0.4):
    n = int(sec * SR); k = int(xf * SR); i0 = int(st * SR); seg = x2[i0:i0 + n + k].copy()
    if len(seg) < n + k: seg = np.concatenate([seg, np.zeros((n + k - len(seg), 2), np.float32)])
    r = np.linspace(0, 1, k)[:, None]; out = seg[:n].copy(); out[:k] = seg[:k] * r + seg[n:n + k] * (1 - r); return out
def write_wav(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(); hd = bytearray(b'RIFF')
    hd += (36 + len(pcm)).to_bytes(4, 'little') + b'WAVEfmt ' + (16).to_bytes(4, 'little') + (1).to_bytes(2, 'little') + (2).to_bytes(2, 'little') + SR.to_bytes(4, 'little') + (SR * 4).to_bytes(4, 'little') + (4).to_bytes(2, 'little') + (16).to_bytes(2, 'little') + b'data' + len(pcm).to_bytes(4, 'little')
    open(path, 'wb').write(bytes(hd) + pcm)
def loudnorm(x, wav, I=-14):
    raw = wav + '.raw.wav'; write_wav(raw, x)
    m1 = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', f'loudnorm=I={I}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(m1[m1.rindex('{'):m1.rindex('}') + 1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', f"loudnorm=I={I}:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.6:attack=0.5:release=30:level=false", '-ar', str(SR), wav], check=True)
    os.remove(raw)
    return decode(wav)  # 映像は、実際に流れる音から作る

class Feat:
    """1コマごとの音の特徴（音量・立ち上がり・64帯域・重心）"""
    def __init__(s, x2, sec):
        x = x2.mean(1); n = int(sec * FPS); hop = SR // FPS; N = 4096; win = np.hanning(N)
        pad = np.concatenate([np.zeros(N), x, np.zeros(N)]); fq = np.fft.rfftfreq(N, 1 / SR)
        edges = np.geomspace(40, 16000, 65); s.bands = np.zeros((n, 64)); s.rms = np.zeros(n); s.cent = np.zeros(n)
        for f in range(n):
            c = N + f * hop; fr = pad[c - N // 2:c + N // 2]; s.rms[f] = np.sqrt((fr[N // 4:3 * N // 4] ** 2).mean())
            sp = np.abs(np.fft.rfft(fr * win)); s.cent[f] = (sp * fq).sum() / (sp.sum() + 1e-9)
            s.bands[f] = [sp[(fq >= edges[i]) & (fq < edges[i + 1])].mean() if ((fq >= edges[i]) & (fq < edges[i + 1])).any() else 0 for i in range(64)]
        b = 20 * np.log10(s.bands + 1e-7); lo, hi = np.percentile(b, 30), np.percentile(b, 99.5); s.bn = np.clip((b - lo) / (hi - lo), 0, 1)
        s.rn = s.rms / (np.percentile(s.rms, 98) + 1e-9)
        # 立ち上がり（1コマ前より大きく増えた所）
        sub = np.sqrt(np.convolve(x ** 2, np.ones(SR // 200) / (SR // 200), 'same'))[::SR // 200]  # 5ms
        fl = np.maximum(0, np.diff(sub, prepend=sub[0])); s.on = np.zeros(n)
        for f in range(n): s.on[f] = fl[int(f / FPS * 200):int((f + 1) / FPS * 200)].max() if int((f + 1) / FPS * 200) <= len(fl) else 0
        s.on = s.on / (np.percentile(s.on, 99) + 1e-9)

def rgba(draw_fn):
    o = Image.new('RGBA', (W, H)); draw_fn(ImageDraw.Draw(o)); a_ = np.asarray(o).astype(np.float32) / 255.0
    return a_[..., :3] * 255 * a_[..., 3:4], a_[..., 3:4]  # premultiplied rgb, alpha
def comp(fr, ov):
    if ov is None: return fr
    pm, al = ov; return (fr.astype(np.float32) * (1 - al) + pm).astype(np.uint8)
def text_block(d, cx, y, txt, f, fill, stroke=8, lh=1.18, maxw=820):
    while max(d.textlength(ln, font=f) for ln in txt.split('\n')) > maxw and f.size > 30: f = font(f.path == FB, f.size - 4)
    for ln in txt.split('\n'):
        d.text((cx, y), ln, font=f, fill=fill, anchor='ma', stroke_width=stroke, stroke_fill=(0, 0, 0, 230)); y += int(f.size * lh)
    return y
def credit(d, rs, y=1610):
    for r in rs:
        d.text((60, y), f'Recording: {r["author"]} · {r["license"]}'[:62], font=font(0, 24), fill=(225, 225, 225, 220), stroke_width=2, stroke_fill=(0, 0, 0, 200)); y += 34
    d.text((60, y), f'Real field recording · {URL}', font=font(0, 22), fill=(200, 200, 200, 210), stroke_width=2, stroke_fill=(0, 0, 0, 200))
def badge(d):
    d.rounded_rectangle((W // 2 - 190, 92, W // 2 + 190, 148), 28, fill=(0, 0, 0, 150)); d.text((W // 2, 120), T('音を出して聴いてください', 'Turn the sound on'), font=font(0, 26), fill=(255, 255, 255, 235), anchor='mm')
def qa_overlays(cp, rs, t_ans=6.5):
    """問いかけ→答え の文字（wow と同じ作法）。答えは 0.3 秒でふわっと"""
    def mk(phase, al=255):
        def fn(d):
            badge(d)
            if phase == 'q': text_block(d, CX, 210, cp['q'], font(1, 96), (255, 255, 255, 255), stroke=10)
            else:
                y = text_block(d, CX, 210, cp['q'], font(1, 64), (255, 255, 255, 200), stroke=8)
                d.rounded_rectangle((40, y + 20, 920, y + 40 + 66 * len(cp['a'].split('\n')) + 20), 26, fill=(0, 0, 0, int(al * .62)))
                text_block(d, CX, y + 40, cp['a'], font(1, 50), (255, 228, 150, al), stroke=6, lh=1.22)
            d.text((W // 2, 1550), T(cp['en'], ''), font=font(0, 28), fill=(235, 235, 235, 220), anchor='ma', stroke_width=3, stroke_fill=(0, 0, 0, 200))
            credit(d, rs)
        return rgba(fn)
    q = mk('q'); A = {k: mk('a', int(255 * min(1, k / 10))) for k in range(11)}
    return lambda t: q if t < t_ans else A[min(10, int((t - t_ans) / 0.03))]
def glow(img, k=0.9, small=4):
    s = cv2.resize(img, (W // small, H // small), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(s, (0, 0), 6)
    b = cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR); return cv2.add(img, (b * k).astype(np.uint8))
def hsv(hh, s, v): r, g, b = colorsys.hsv_to_rgb(hh % 1, s, v); return (int(r * 255), int(g * 255), int(b * 255))

class Out:
    def __init__(s, od, name, wav, sec):
        s.path = os.path.join(od, name)
        s.ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a',
                                 *ENC.V_FINAL, *ENC.A_FINAL, '-t', str(sec), '-movflags', '+faststart', s.path], stdin=subprocess.PIPE)
    def put(s, fr): s.ff.stdin.write(np.ascontiguousarray(fr).tobytes())
    def close(s): s.ff.stdin.close(); s.ff.wait()

def prep(style, cfg, I=-14):
    rid = cfg['ids'][0]; r = recs[rid]; assert allowed(r), rid
    od = os.path.join(a.out, f'{style}_{rid}{SUF}'); os.makedirs(od, exist_ok=True)
    x2 = decode(src(rid)); st = pick(x2, cfg['sec']); y = loudnorm(loopcut(x2, st, cfg['sec']), os.path.join(od, 'audio.wav'), I)
    return od, r, st, y

# ───────── scope：音の波形を「位相の図」（x＝いま、y＝少し前）で描くネオンの線 ─────────
def s_scope(cfg):
    od, r, st, y = prep('scope', cfg); sec = cfg['sec']; fe = Feat(y, sec); m = y.mean(1)
    sp = np.abs(np.fft.rfft(m * np.hanning(len(m)))); fq = np.fft.rfftfreq(len(m), 1 / SR); band = (fq > 80) & (fq < 3000)
    f0 = fq[band][np.argmax(sp[band])]; tau = max(4, int(SR / (4 * f0)))  # 主な音の 1/4 周期だけずらすと輪になる
    Z = np.fft.rfft(m); Z[(fq < f0 * 0.6) | (fq > f0 * 5)] = 0  # 倍音は残す（形の個性）; m = np.fft.irfft(Z, len(m)).astype(np.float32)  # 絵だけ、主な高さの成分で描く（音はそのまま）
    ov = qa_overlays(cfg, [r]); o = Out(od, f'saww_scope_{rid_of(cfg)}{SUF}.mp4', os.path.join(od, 'audio.wav'), sec)
    buf = np.zeros((H, W, 3), np.float32); hop = SR // FPS; cx, cy = W // 2, 1000; PK = np.percentile(np.abs(m), 99.7) + 1e-9; env_ = PK * 0.3
    for f in range(int(sec * FPS)):
        t = f / FPS; i = f * hop; L = int(min(hop, max(400, 3 * SR / f0))) + tau; seg = m[max(0, i - L // 2):i + L // 2]
        if len(seg) <= tau: seg = np.zeros(tau + 10)
        pk = np.abs(seg).max(); env_ = pk if pk > env_ else env_ * 0.93 + pk * 0.07  # 速く上がり、ゆっくり下がる
        g = 0.9 / max(env_, PK * 0.12)  # 声がある所は画面いっぱい、雑音だけの所は小さいまま
        xs, ys = seg[tau:] * g, seg[:-tau] * g
        R = 400; sq = lambda v: v / (1 + 0.35 * np.abs(v))
        px = (cx + sq(xs) * R).astype(np.int32); py = (cy - sq(ys) * R).astype(np.int32)
        pts = np.ascontiguousarray(np.stack([px, py], 1)).reshape(-1, 1, 2).astype(np.int32)
        buf *= 0.62  # 残像
        col = hsv(0.52 + 0.25 * min(1, fe.cent[f] / 4000) + 0.03 * t, 0.85, 1.0)
        lay = np.zeros((H, W, 3), np.uint8); cv2.polylines(lay, [pts], False, col, 2, cv2.LINE_AA)
        buf = np.maximum(buf, lay.astype(np.float32) * (0.55 + 0.45 * min(1.2, fe.rn[f])))
        fr = glow(np.clip(buf, 0, 255).astype(np.uint8), 1.3)
        o.put(comp(fr, ov(t)))
    o.close(); return finish('scope', od, o.path, cfg, [r], st, '映像は、この音の主な高さの成分を「いま」と「少し前」の2軸で描いたもの（位相の図）。音は加工していません。')

# ───────── ripple：音の立ち上がりごとに水面の波紋 ─────────
def s_ripple(cfg):
    od, r, st, y = prep('ripple', cfg); sec = cfg['sec']; fe = Feat(y, sec)
    ov = qa_overlays(cfg, [r]); o = Out(od, f'saww_ripple_{rid_of(cfg)}{SUF}.mp4', os.path.join(od, 'audio.wav'), sec)
    yy, xx = np.mgrid[0:H, 0:W]; bg = np.zeros((H, W, 3), np.float32)
    g = (1 - yy / H)[..., None]; bg[:] = np.array([6, 22, 30]) * (0.6 + 0.6 * g) + np.array([0, 10, 14]) * (xx / W)[..., None]
    rng = np.random.default_rng(7); rings = []; last = -1
    # 最初のコマから水面が動いているように、前の数秒ぶんの波紋を置いておく
    for k in range(6): rings.append([rng.uniform(140, 940), rng.uniform(700, 1500), -k * 0.35, 0.5 + 0.4 * rng.random(), rng.uniform(0.45, 0.6)])
    for f in range(int(sec * FPS)):
        t = f / FPS
        if fe.on[f] > 0.35 and f - last > 2:
            rings.append([rng.uniform(140, 940), rng.uniform(640, 1500), t, min(1.0, fe.on[f]), rng.uniform(0.45, 0.6)]); last = f
        fr = bg.copy(); lay = np.zeros((H, W, 3), np.uint8)
        for rx, ry, t0, s_, hue in rings:
            age = t - t0
            if age < 0 or age > 2.6: continue
            for j in range(3):
                rad = int(30 + age * 260 * s_ ** 0.3 - j * 34)
                if rad < 4: continue
                al = (1 - age / 2.6) ** 1.6 * s_ * (1 - j * 0.3); col = tuple(int(c * al) for c in hsv(hue, 0.35, 1.0))
                cv2.ellipse(lay, (int(rx), int(ry)), (rad, int(rad * 0.42)), 0, 0, 360, col, 3, cv2.LINE_AA)
        rings = [q for q in rings if t - q[2] < 2.7]
        fr = glow(cv2.add(fr.astype(np.uint8), lay), 1.1)
        o.put(comp(fr, ov(t)))
    o.close(); return finish('ripple', od, o.path, cfg, [r], st, '映像は、音の立ち上がり（しずくの1粒など）ごとに波紋を描いたもの。音は加工していません。')

# ───────── list3：3連発のカウントダウン ─────────
def s_list3(cfg):
    ids = cfg['ids']; rs = [recs[i] for i in ids]; assert all(allowed(r) for r in rs)
    od = os.path.join(a.out, f'list3_{ids[0]}{SUF}'); os.makedirs(od, exist_ok=True); seg = cfg['sec'] / 3; parts = []; sts = []
    for i in ids:
        x2 = decode(src(i)); st = pick(x2, seg); sts.append(st); p = x2[int(st * SR):int((st + seg) * SR)].copy()
        p = p / (np.sqrt((p ** 2).mean()) + 1e-9) * 0.1; k = int(0.03 * SR); p[:k] *= np.linspace(0, 1, k)[:, None]; p[-k:] *= np.linspace(1, 0, k)[:, None]; parts.append(p)
    y = loudnorm(np.concatenate(parts), os.path.join(od, 'audio.wav')); sec = cfg['sec']; fe = Feat(y, sec)
    hues = [0.58, 0.08, 0.80]
    def mk(k, reveal, al=255):
        def fn(d):
            badge(d); text_block(d, CX, 180, cfg['title'], font(1, 66), (255, 255, 255, 255), stroke=8)
            d.text((CX, 440), f'No.{3 - k}', font=font(1, 110), fill=hsv(hues[k], .55, 1) + (255,), anchor='ma', stroke_width=10, stroke_fill=(0, 0, 0, 230))
            if reveal:
                yb = 1300; n = len(cfg['names'][k].split('\n')); d.rounded_rectangle((60, yb - 20, 900, yb + 68 * n + 10), 26, fill=(0, 0, 0, int(al * .6)))
                text_block(d, CX, yb, cfg['names'][k], font(1, 54), (255, 228, 150, al), stroke=6)
            else: d.text((CX, 1320), T('正体は？', 'What is it?'), font=font(1, 72), fill=(255, 255, 255, 240), anchor='ma', stroke_width=8, stroke_fill=(0, 0, 0, 230))
            d.text((W // 2, 1560), T(cfg['en'], ''), font=font(0, 28), fill=(235, 235, 235, 220), anchor='ma', stroke_width=3, stroke_fill=(0, 0, 0, 200))
            credit(d, rs, 1600)
        return rgba(fn)
    OV = [[mk(k, False)] + [mk(k, True, int(255 * j / 8)) for j in range(1, 9)] for k in range(3)]
    o = Out(od, f'saww_list3_{ids[0]}{SUF}.mp4', os.path.join(od, 'audio.wav'), sec); hop = SR // FPS; m = y.mean(1)
    for f in range(int(sec * FPS)):
        t = f / FPS; k = min(2, int(t / seg)); tl = t - k * seg; cx, cy = W // 2, 1000
        fr = np.zeros((H, W, 3), np.uint8); fr[:] = np.array(hsv(hues[k], .6, .10))
        # 円形の波形（いまの 0.1 秒）＋外側に帯域のバー
        w_ = m[max(0, f * hop - 4800):f * hop]; w_ = w_ if len(w_) == 4800 else np.zeros(4800)
        th = np.linspace(0, 2 * np.pi, 480, endpoint=False); amp = w_[::10] / (np.abs(w_).max() + 1e-6)
        R = 170 + 40 * min(1.2, fe.rn[f]); pts = np.stack([cx + (R + amp * 70) * np.cos(th), cy + (R + amp * 70) * np.sin(th)], 1).astype(np.int32)
        cv2.polylines(fr, [np.ascontiguousarray(pts).reshape(-1, 1, 2)], True, hsv(hues[k], .5, 1), 4, cv2.LINE_AA)
        for b in range(64):
            for sgn in (1, -1):
                ang = np.pi / 2 - sgn * (b + 0.5) / 64 * np.pi; L = 14 + 150 * fe.bn[f, b]
                p0 = (int(cx + (R + 80) * np.cos(ang)), int(cy + (R + 80) * np.sin(ang))); p1 = (int(cx + (R + 80 + L) * np.cos(ang)), int(cy + (R + 80 + L) * np.sin(ang)))
                cv2.line(fr, p0, p1, hsv(hues[k] + b / 300, .6, .9), 6, cv2.LINE_AA)
        fr = glow(fr, 0.9)
        if tl < 0.12: fr = cv2.addWeighted(fr, 1, np.full_like(fr, 255), 0.15 * (1 - tl / 0.12), 0)  # 切り替えの一瞬の光（強いと点滅の判定）
        rv = 2.8; ovx = OV[k][0] if tl < rv else OV[k][min(8, 1 + int((tl - rv) / 0.035))]
        o.put(comp(fr, ovx))
    o.close(); return finish('list3', od, o.path, cfg, rs, sts, '3つの録音の抜粋をつなぎ、音量をそろえたもの。映像は、その音の波形と周波数から描いたもの。')

# ───────── slow：ふつうの速さ → 0.25倍速 ─────────
def s_slow(cfg):
    rid = cfg['ids'][0]; r = recs[rid]; assert allowed(r); od = os.path.join(a.out, f'slow_{rid}{SUF}'); os.makedirs(od, exist_ok=True)
    x2 = decode(src(rid)); n1 = 4.0; n2 = (cfg['sec'] - n1) / 4; st = pick(x2, n1 + 0.1)
    a1 = x2[int(st * SR):int((st + n1) * SR)].copy(); src2 = x2[int(st * SR):int((st + n2) * SR)]
    a2 = np.stack([np.interp(np.arange(len(src2) * 4) / 4, np.arange(len(src2)), src2[:, c]) for c in (0, 1)], 1).astype(np.float32)  # 0.25倍速（高さも下がる）
    k = int(0.05 * SR); a1[-k:] *= np.linspace(1, 0, k)[:, None]; a2[:k] *= np.linspace(0, 1, k)[:, None]; a2[-k:] *= np.linspace(1, 0, k)[:, None]
    a2 = a2 / (np.sqrt((a2 ** 2).mean()) + 1e-9) * np.sqrt((a1 ** 2).mean())
    y = loudnorm(np.concatenate([a1, a2]), os.path.join(od, 'audio.wav')); sec = cfg['sec']; fe = Feat(y, sec); m = y.mean(1)
    # 波形の帯：時間ごとの包絡（上下対称）を右から左へ流す
    PPS = 260; env = np.abs(m); blkn = SR // PPS; ev = np.array([env[i:i + blkn].max() for i in range(0, len(env) - blkn, blkn)]); ev = ev / (np.percentile(ev, 99.5) + 1e-9)
    ev = np.concatenate([np.zeros(int(0.8 * W)), ev])
    def mk(phase, al=255):
        def fn(d):
            badge(d)
            y0 = text_block(d, CX, 210, cfg['q'], font(1, 80 if phase == 'n' else 60), (255, 255, 255, 255 if phase == 'n' else 210), stroke=9)
            sp = T('1×  ふつうの速さ', '1×  normal speed') if phase == 'n' else T('0.25×  4分の1の速さ', '0.25×  slowed 4×')
            d.rounded_rectangle((CX - 300, 1330, CX + 300, 1430), 50, fill=(255, 228, 150, 235) if phase == 's' else (255, 255, 255, 225)); d.text((CX, 1380), sp, font=font(1, 50), fill=(10, 10, 10, 255), anchor='mm')
            if phase == 's': text_block(d, CX, y0 + 30, cfg['a'], font(1, 42), (255, 228, 150, al), stroke=6)
            d.text((W // 2, 1550), T(cfg['en'], ''), font=font(0, 28), fill=(235, 235, 235, 220), anchor='ma', stroke_width=3, stroke_fill=(0, 0, 0, 200)); credit(d, [r])
        return rgba(fn)
    on, os_ = mk('n'), mk('s'); o = Out(od, f'saww_slow_{rid}{SUF}.mp4', os.path.join(od, 'audio.wav'), sec); play = int(W * 0.8)
    for f in range(int(sec * FPS)):
        t = f / FPS; slow = t >= n1; base = np.array([8, 30, 22]) if not slow else np.array([30, 16, 40])
        fr = np.zeros((H, W, 3), np.uint8); fr[:] = base; c1 = int(0.8 * W + t * PPS); cols = ev[max(0, c1 - play):c1]
        col = (120, 255, 200) if not slow else (255, 210, 120); cy = 960
        for xpix, v in enumerate(cols):
            xx = play - len(cols) + xpix; hgt = int(v * 300)
            if hgt > 1: cv2.line(fr, (xx, cy - hgt), (xx, cy + hgt), tuple(int(c * (0.35 + 0.65 * xpix / max(1, len(cols)))) for c in col), 1)
        cv2.line(fr, (play, 640), (play, 1280), (255, 255, 255), 3, cv2.LINE_AA)
        fr = glow(fr, 0.8)
        if abs(t - n1) < 0.15: fr = cv2.addWeighted(fr, 1, np.full_like(fr, 255), 0.45 * (1 - abs(t - n1) / 0.15), 0)
        o.put(comp(fr, on if not slow else os_))
    o.close(); return finish('slow', od, o.path, cfg, [r], st, f'はじめの{n1:.0f}秒はふつうの速さ、そのあと同じ所を 0.25 倍速に（音の高さも下がる）。速さの変更と音量の調整のほかは加工していません。')

# ───────── pov：一言ずつ出る POV と、雨粒・ぼけの光 ─────────
def s_pov(cfg):
    od, r, st, y = prep('pov', cfg, I=-16); sec = cfg['sec']; fe = Feat(y, sec); rng = np.random.default_rng(3)
    yy = np.mgrid[0:H, 0:W][0]; bg = np.zeros((H, W, 3), np.float32); g = (yy / H)[..., None]; bg[:] = np.array([10, 14, 32]) * (1 - g) + np.array([24, 18, 30]) * g; bg = bg.astype(np.uint8)
    bok = [[rng.uniform(0, W), rng.uniform(300, 1700), rng.uniform(40, 130), rng.choice([0.08, 0.12, 0.55, 0.6]), rng.uniform(-8, 8)] for _ in range(26)]
    drops = [[rng.uniform(0, W), rng.uniform(0, H), rng.uniform(900, 1500)] for _ in range(240)]
    lines = cfg['lines']
    def mk(nshow):
        def fn(d):
            badge(d); yv = 360
            for i, ln in enumerate(lines[:nshow]): d.text((CX, yv), ln, font=font(1, 78 if i else 64), fill=(255, 255, 255, 250), anchor='ma', stroke_width=7, stroke_fill=(0, 0, 0, 210)); yv += 118
            d.text((W // 2, 1550), T(cfg['en'], ''), font=font(0, 28), fill=(235, 235, 235, 220), anchor='ma', stroke_width=3, stroke_fill=(0, 0, 0, 200)); credit(d, [r])
        return rgba(fn)
    OV = [mk(i) for i in range(len(lines) + 1)]; o = Out(od, f'saww_pov_{rid_of(cfg)}{SUF}.mp4', os.path.join(od, 'audio.wav'), sec)
    hi = fe.bn[:, 40:].mean(1)
    for f in range(int(sec * FPS)):
        t = f / FPS; lay = np.zeros((H // 4, W // 4, 3), np.uint8)
        for b in bok:
            x_ = (b[0] + b[4] * t) % W; pul = 0.55 + 0.45 * min(1.2, fe.rn[f])
            cv2.circle(lay, (int(x_ / 4), int(b[1] / 4)), int(b[2] / 4), tuple(int(c * 0.55 * pul) for c in hsv(b[3], .6, 1)), -1, cv2.LINE_AA)
        lay = cv2.GaussianBlur(lay, (0, 0), 5); fr = cv2.add(bg, cv2.resize(lay, (W, H)))
        dens = int(60 + 180 * min(1, hi[f] * 1.4))
        for d_ in drops[:dens]:
            yv = (d_[1] + d_[2] * t) % H; cv2.line(fr, (int(d_[0]), int(yv)), (int(d_[0] - 6), int(yv + 38)), (150, 170, 200), 1, cv2.LINE_AA)
        nshow = min(len(lines), 2 + int(t / 1.2))
        o.put(comp(fr, OV[nshow]))
    o.close(); return finish('pov', od, o.path, cfg, [r], st, '映像は、雨粒の量を音の高い帯域の強さに、光の明るさを音量に合わせて描いたもの。音は加工していません。')

# ───────── radial：円形の周波数バー ─────────
def s_radial(cfg):
    od, r, st, y = prep('radial', cfg); sec = cfg['sec']; fe = Feat(y, sec)
    ov = qa_overlays(cfg, [r]); o = Out(od, f'saww_radial_{rid_of(cfg)}{SUF}.mp4', os.path.join(od, 'audio.wav'), sec)
    yy, xx = np.mgrid[0:H, 0:W]; cx, cy = W // 2, 1000; dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    vign = np.clip(1 - dist / 1300, 0, 1)[..., None]; sm = np.zeros(64); rng = np.random.default_rng(5); parts = []
    for f in range(int(sec * FPS)):
        t = f / FPS; sm = np.maximum(fe.bn[f], sm * 0.82); R = 230 + 50 * min(1.3, fe.rn[f])
        fr = (np.array([40, 12, 4], np.float32) * vign * (0.6 + 0.5 * min(1.2, fe.rn[f]))).astype(np.uint8)
        for b in range(128):
            v = sm[b % 64 if b < 64 else 127 - b]; ang = b / 128 * 2 * np.pi - np.pi / 2 + t * 0.15; L = 14 + 300 * v ** 1.3
            p0 = (int(cx + R * np.cos(ang)), int(cy + R * np.sin(ang))); p1 = (int(cx + (R + L) * np.cos(ang)), int(cy + (R + L) * np.sin(ang)))
            cv2.line(fr, p0, p1, hsv(0.06 + 0.1 * v, 0.75 - 0.4 * v, 1), 7, cv2.LINE_AA)
        if fe.on[f] > 0.4:
            for _ in range(int(8 * min(2, fe.on[f]))): ang = rng.uniform(0, 2 * np.pi); parts.append([ang, R, rng.uniform(250, 600), t])
        parts = [p for p in parts if t - p[3] < 1.6]
        for ang, r0, sp, t0 in parts:
            rr = r0 + (t - t0) * sp; cv2.circle(fr, (int(cx + rr * np.cos(ang)), int(cy + rr * np.sin(ang))), 3, hsv(0.1, .3, 1 - (t - t0) / 1.6), -1, cv2.LINE_AA)
        cv2.circle(fr, (cx, cy), int(R - 12), (255, 236, 210), 2, cv2.LINE_AA)
        fr = glow(fr, 1.0); o.put(comp(fr, ov(t)))
    o.close(); return finish('radial', od, o.path, cfg, [r], st, '映像は、音の周波数ごとの強さを円形のバーで描いたもの。音は加工していません。')

def rid_of(cfg): return cfg['ids'][0]
def finish(style, od, mp4, cfg, rs, sts, how):
    q = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'reels', 'qa.py'), mp4], capture_output=True, text=True); open(os.path.join(od, 'qa.txt'), 'w').write(q.stdout + q.stderr)
    sts = sts if isinstance(sts, list) else [sts]
    J = ' ' if LANG == 'en' else ''
    hook = (cfg.get('q') or cfg.get('title') or J.join(cfg.get('lines', []))).replace('\n', J)
    ans = (cfg.get('a') or ' / '.join(n.replace('\n', J) for n in cfg.get('names', []))).replace('\n', ' ')
    cr = '\n'.join(f"{r.get('title') or r['id']} — {r['author']} / {r['license']} {r.get('licenseURL') or ''}\nSource / 出典: {r.get('url') or ''}\nLocation / 録音地: {' · '.join(v for v in [(meta.get(r['id']) or {}).get('recordedArea'), (meta.get(r['id']) or {}).get('recordedCountry')] if v) or '記載なし'}" for r in rs)
    HOW_EN = {'scope': 'The picture is drawn from the main pitch of this sound (a phase portrait: "now" vs "a moment ago"). The audio is not processed.',
              'ripple': 'A ripple is drawn at every onset in the sound (each drop). The audio is not processed.',
              'list3': 'Three excerpts, levels matched. The picture is drawn from each sound\'s waveform and spectrum.',
              'slow': 'First 4 s at normal speed, then the same notes at 0.25× speed (pitch drops too). Nothing else is changed except loudness.',
              'pov': 'Rain density follows the high-frequency energy of the sound; the lights follow its loudness. The audio is not processed.',
              'radial': 'Circular bars show the strength of each frequency band. The audio is not processed.'}
    if LANG == 'en':
        cap = f"""[YouTube Shorts title]
{hook} (real recording) #Shorts

[Caption — Instagram and YouTube]
{hook}
{('Answer: ' + ans) if ans else ''}
{HOW_EN[style]}

{cfg['en']}. Real field recording{'s' if len(rs) > 1 else ''} — nothing added.

▶ Play, layer and run this sound through pedals in the free web app: https://{URL}/

— Recording credit —
{cr}
Changes: excerpt (start {', '.join(f'{s:.1f}' for s in sts)} s), loudness adjusted, visual added{'; speed changed to 0.25×' if style == 'slow' else ''}

#naturesounds #fieldrecording #nature #wildlife #soundsofnature #shorts #saww
"""
        open(os.path.join(od, 'caption.txt'), 'w', encoding='utf-8').write(cap); print('made', mp4, flush=True); return mp4
    cap = f"""[YouTube Shorts title]
{hook}【本物の録音】 #Shorts

[Caption — Instagram and YouTube]
{hook}
{('答え：' + ans) if ans else ''}
{how}

{cfg['en']}. Real field recording{'s' if len(rs) > 1 else ''}.

▶ この音をアプリで鳴らす・重ねる・ペダルで遊ぶ（無料）: https://{URL}/

— Recording credit / 録音クレジット —
{cr}
Changes / 加工: excerpt (start {', '.join(f'{s:.1f}' for s in sts)} s), loudness adjusted, visual added{'; speed changed to 0.25×' if style == 'slow' else ''} / 抜粋・音量の調整・映像の追加{'・速さの変更' if style == 'slow' else ''}

#自然の音 #フィールドレコーディング #不思議な音 #音 #shorts #naturesounds #fieldrecording #saww
"""
    open(os.path.join(od, 'caption.txt'), 'w', encoding='utf-8').write(cap); print('made', mp4, flush=True); return mp4

FN = {'scope': s_scope, 'ripple': s_ripple, 'list3': s_list3, 'slow': s_slow, 'pov': s_pov, 'radial': s_radial}
for s in [x for x in a.styles.split(',') if x]:
    c = dict(DEFAULT[s])
    if LANG == 'en': c.update(EN[s])
    FN[s](c)

# 「音の形」シリーズ（2026-12-03 オーナー「音の形ってコンテンツ、面白い」）：scope の型で、声の高さがはっきりした録音を1本ずつ
SHAPE = {
    'loon-1': ('ハシグロアビの声を\n形にすると', 'ハシグロアビ（米国ウィスコンシン州）', "What a loon's call\nlooks like", 'Common loon, Wisconsin, USA'),
    'humpback': ('クジラの歌を\n形にすると', 'ザトウクジラの歌（米国モントレー湾）', 'What whale song\nlooks like', 'Humpback whale song, Monterey Bay, USA'),
    'yellowstone-elk-bugle': ('エルクの鳴き声を\n形にすると', 'エルク（ワピチ）の発情期の鳴き声\n（イエローストーン）', 'What an elk bugle\nlooks like', 'Elk bugle, Yellowstone'),
    'tawny-owl': ('フクロウの声を\n形にすると', 'フクロウの仲間（英国ウェールズ）', 'What an owl call\nlooks like', 'Owls, Wales, UK'),
    'nightingale-vendee': ('ナイチンゲールの歌を\n形にすると', 'ナイチンゲール（フランス・ヴァンデ県）', 'What a nightingale song\nlooks like', 'Nightingale, Vendée, France'),
    'wolf': ('オオカミの遠吠えを\n形にすると', 'オオカミの群れ（フランス・ヴェルコール）', 'What a wolf howl\nlooks like', 'Wolves howling, Vercors, France'),
}
for rid in [x for x in a.shapes.split(',') if x]:
    qj, aj, qe, ae = SHAPE[rid]
    c = {'ids': [rid], 'sec': 12, 'q': T(qj, qe), 'a': T(aj + '\n形は、この声の波から描いたもの', ae + '\nThe shape is drawn from the sound wave'), 'en': ae}
    s_scope(c)
