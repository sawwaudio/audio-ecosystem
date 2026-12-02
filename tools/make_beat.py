#!/usr/bin/env python3
"""「○○の音だけでビートを作ると」— 1つの実録音を8つに切ってパッドに並べ、1小節ずつ重ねていく縦動画（2026-12-03〜）。
オーナー（12/03）「SAEの形態でバズる動画模索する、まず調査、改善、また動画作る」。
調べたこと：
  - 鳥の声からビートを作る So Wylie（TikTok）。最初に元の声→作っている所→ビートが落ちる、の流れ（Audubon 2023）。
  - 「Sounds Like Music」：音楽ではない音が音楽になる動画は、昔から数百万回再生の型（Know Your Meme）。
  - SAE のアプリにはサンプラー（録音を切って8パッド・スライス・ループ）とルーパーがある。「聴く人」と「曲を作る人」をつなぐ型。
作り方（うそをつかない）：
  - 音は、その録音を切ったものだけ。合成音・ドラムの音源・音程の変更は足さない。切る・並べる・音量をそろえる、だけ。
  - 切り方：立ち上がりの強い所を8つ（120ms 以上離す）。立ち上がりが一番多い8秒の中から選ぶ。音の明るさ（重心）が低い順に 1〜7、一番長いものを 8 へ。1・2＝キック役、3・4＝スネア役、5〜7＝ハイハット役、8＝上もの（役の名前で、音色を変えてはいない）。
  - 構成（96 BPM・16 ステップ／小節）：元の録音 1.6 秒（問いかけ）→ 1小節目 キック → 2 ＋スネア → 3 ＋ハイハット → 4〜6 全部＋上もの。
  - 画面：上に問いかけ、中に元の録音の波形と8つの切れ目（色つき）、下に 2×4 のパッド（鳴ると光る）と16ステップの列。
使い方：python3 tools/make_beat.py --app ../audio-ecosystem/index.html --out <出力> --ids woodpecker-illinois,snapping-shrimp [--lang en]
"""
import argparse, json, os, re, subprocess, sys, colorsys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'reels')); import encode as ENC
FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc' if os.path.exists('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc') else '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FR = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
URL = 'sawwaudio.github.io/audio-ecosystem'
W, H, FPS, SR = 1080, 1920, 30, 48000
BPM = 96; STEP = 60 / BPM / 4; BAR = STEP * 16; INTRO = 1.6; BARS = 6
CX = 480
# 問いかけ（台帳にあることだけ）
COPY = {
    'woodpecker-illinois': {'ja': 'キツツキの音だけで\nビートを作ると', 'en': 'A beat made\nonly from\na woodpecker', 'who': ('キツツキのドラミング（米国イリノイ州）', 'Woodpecker drumming, Illinois, USA')},
    'snapping-shrimp': {'ja': 'テッポウエビの音だけで\nビートを作ると', 'en': 'A beat made\nonly from\nsnapping shrimp', 'who': ('テッポウエビの仲間・水中（米国フロリダ州）', 'Snapping shrimp underwater, Florida, USA')},
    'yellowstone-black-sand-pool': {'ja': '温泉の泡の音だけで\nビートを作ると', 'en': 'A beat made\nonly from\nhot-spring bubbles', 'who': ('ブラックサンド・プールの泡（イエローストーン）', 'Black Sand Pool bubbles, Yellowstone')},
    'forest-drips-after-storm': {'ja': '森のしずくの音だけで\nビートを作ると', 'en': 'A beat made\nonly from\nforest drips', 'who': ('嵐のあと、森の木から落ちるしずく', 'Water dripping from trees after a storm')},
    'bullfrogs-hk': {'ja': 'ウシガエルの声だけで\nビートを作ると', 'en': 'A beat made\nonly from\nbullfrogs', 'who': ('ウシガエルの合唱（香港）', 'Bullfrog chorus, Hong Kong')},
    'fire-field': {'ja': '焚き火の音だけで\nビートを作ると', 'en': 'A beat made\nonly from\na crackling fire', 'who': ('枯れ草が燃える音（野外の炉）', 'Dry grass burning in an open fireplace')},
}
# 16 ステップのパターン（パッド番号 0〜7 → ステップ）
PAT = {
    'kick': {0: [0, 10], 1: [7]},                    # 低い2つ
    'snare': {2: [4, 12], 3: [15]},                   # 中くらい
    'hat': {4: [2, 6, 10, 14], 5: [0, 4, 8, 12], 6: [3, 11]},  # 高い
    'top': {7: [0, 8]},                               # 長いもの
}
LAYERS = [['kick'], ['kick', 'snare'], ['kick', 'snare', 'hat'], ['kick', 'snare', 'hat', 'top'], ['kick', 'snare', 'hat', 'top'], ['kick', 'snare', 'hat', 'top']]

ap = argparse.ArgumentParser(); ap.add_argument('--app', required=True); ap.add_argument('--out', required=True); ap.add_argument('--ids', required=True); ap.add_argument('--lang', default='ja', choices=['ja', 'en'])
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
def hsv(hh, s, v): r, g, b = colorsys.hsv_to_rgb(hh % 1, s, v); return (int(r * 255), int(g * 255), int(b * 255))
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

def slices(x2):
    """立ち上がりの強い所を8つ。低い音から順にパッド 0〜7"""
    x = x2.mean(1); hop = SR // 200  # 5ms
    env = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, 'same'))[::hop]
    fl = np.maximum(0, np.diff(env, prepend=env[0]))
    # 立ち上がりが一番多い 8 秒の窓の中だけから選ぶ（画面の波形に切れ目が散らばって見える）
    Wn = 8 * 200; cs = np.concatenate([[0], np.cumsum(fl)]); best = int(np.argmax(cs[Wn:] - cs[:-Wn])) if len(fl) > Wn else 0
    win = (best * hop, min(len(x), (best + Wn) * hop)); fl = fl.copy(); fl[:best] = 0; fl[best + Wn:] = 0
    order = np.argsort(fl)[::-1]; pick = []
    for i in order:
        if fl[i] <= 0: break
        t = i * hop
        if t < SR * 0.05 or t > len(x) - SR * 0.6: continue
        if all(abs(t - p) > SR * 0.12 for p in pick): pick.append(t)
        if len(pick) >= 24: break
    if len(pick) < 8: raise ValueError('few onsets')
    pick = sorted(pick)[:]
    cand = []
    for k, t0 in enumerate(pick):
        t0 = max(0, t0 - int(0.004 * SR)); nxt = min([p for p in pick if p > t0 + SR * 0.05] + [len(x)])
        L = int(min(max(nxt - t0, 0.12 * SR), 0.45 * SR)); s = x2[t0:t0 + L].copy()
        fo = int(min(0.06 * SR, L // 3)); s[-fo:] *= np.linspace(1, 0, fo)[:, None]; s[:64] *= np.linspace(0, 1, 64)[:, None]
        sp = np.abs(np.fft.rfft(s.mean(1) * np.hanning(len(s)))); fq = np.fft.rfftfreq(len(s), 1 / SR)
        cand.append({'t0': t0, 'len': L, 'aud': s, 'cent': float((sp * fq).sum() / (sp.sum() + 1e-9)), 'peak': float(np.abs(s).max())})
    cand = sorted(cand, key=lambda c: -c['peak'])[:8]  # 強い8つ
    longest = max(cand, key=lambda c: c['len']); rest = sorted([c for c in cand if c is not longest], key=lambda c: c['cent'])
    pads = rest + [longest]  # 0〜6 は低い順、7 は一番長いもの（上もの）
    for p in pads: p['aud'] = p['aud'] / (p['peak'] + 1e-9) * 0.5
    return pads, win

def build(rid):
    r = recs[rid]; assert allowed(r), rid; cp = COPY[rid]
    od = os.path.join(a.out, f'beat_{rid}{SUF}'); os.makedirs(od, exist_ok=True)
    x2 = decode(src(rid)); pads, win = slices(x2)
    # 元の録音の見せる範囲：8つの切れ目を含む所（長すぎる時は、最初の切れ目のまわり）
    lo, hi = win
    view = x2[lo:hi].mean(1)
    # 音：イントロ（元の録音 1.6 秒。最初の切れ目から）→ 6 小節
    sec = INTRO + BAR * BARS; n = int(sec * SR); out = np.zeros((n + SR, 2), np.float32); hits = []
    i0 = pads[0]['t0']; intro = x2[i0:i0 + int(INTRO * SR)].copy(); k = int(0.08 * SR); intro[-k:] *= np.linspace(1, 0, k)[:, None]
    intro = intro / (np.abs(intro).max() + 1e-9) * 0.5; out[:len(intro)] += intro
    for b, lay in enumerate(LAYERS):
        for role in lay:
            for pi, steps in PAT[role].items():
                for st in steps:
                    t = INTRO + b * BAR + st * STEP; s = int(t * SR); au = pads[pi]['aud']; g = 0.8 if role == 'hat' else 1.0
                    out[s:s + len(au)] += au * g; hits.append((t, pi))
    out = out[:n]; wav = os.path.join(od, 'audio.wav'); loudnorm(out, wav)
    # 映像
    def base(phase):
        o = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(o)
        d.rounded_rectangle((W // 2 - 190, 92, W // 2 + 190, 148), 28, fill=(0, 0, 0, 150)); d.text((W // 2, 120), T('音を出して聴いてください', 'Turn the sound on'), font=font(0, 26), fill=(255, 255, 255, 235), anchor='mm')
        y = 190; f = font(1, 86 if LANG == 'ja' else 92); txt = cp[LANG]
        while max(d.textlength(ln, font=f) for ln in txt.split('\n')) > 860: f = font(1, f.size - 4)
        for ln in txt.split('\n'): d.text((CX, y), ln, font=f, fill=(255, 255, 255, 255), anchor='ma', stroke_width=9, stroke_fill=(0, 0, 0, 230)); y += int(f.size * 1.15)
        who = cp['who'][1 if LANG == 'en' else 0]; d.text((CX, y + 14), who, font=font(1, 36), fill=(255, 228, 150, 255), anchor='ma', stroke_width=5, stroke_fill=(0, 0, 0, 220))
        d.text((60, 1640), f'Recording: {r["author"]} · {r["license"]}'[:62], font=font(0, 24), fill=(225, 225, 225, 220), stroke_width=2, stroke_fill=(0, 0, 0, 200))
        d.text((60, 1676), T('音は、この録音を切って並べたものだけ', 'Every sound is a slice of this one recording') + f' · {URL}', font=font(0, 22), fill=(200, 200, 200, 210), stroke_width=2, stroke_fill=(0, 0, 0, 200))
        a_ = np.asarray(o).astype(np.float32) / 255; return a_[..., :3] * 255 * a_[..., 3:4], a_[..., 3:4]
    ov = base(0)
    # 波形（元の録音）と切れ目
    WY0, WY1 = 640, 860; wv = np.zeros((WY1 - WY0, W - 120, 3), np.uint8); cols = W - 120; blk_ = max(1, len(view) // cols)
    env = np.array([np.abs(view[i * blk_:(i + 1) * blk_]).max() if (i + 1) * blk_ <= len(view) else 0 for i in range(cols)]); env = env / (env.max() + 1e-9)
    hues = [i / 8 * 0.85 for i in range(8)]
    for c in range(cols):
        hh = int(env[c] * (WY1 - WY0) / 2 * 0.95); cv2.line(wv, (c, (WY1 - WY0) // 2 - hh), (c, (WY1 - WY0) // 2 + hh), (90, 90, 100), 1)
    sl_x = []
    for pi, p in enumerate(pads):
        x0 = int((p['t0'] - lo) / len(view) * cols); x1 = max(x0 + 3, int((p['t0'] + p['len'] - lo) / len(view) * cols)); sl_x.append((x0, x1))
        for c in range(max(0, x0), min(cols, x1)):
            hh = int(env[c] * (WY1 - WY0) / 2 * 0.95); cv2.line(wv, (c, (WY1 - WY0) // 2 - hh), (c, (WY1 - WY0) // 2 + hh), hsv(hues[pi], .6, .95), 1)
        cv2.putText(wv, str(pi + 1), (max(0, min(cols - 20, x0)), 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, hsv(hues[pi], .5, 1), 2, cv2.LINE_AA)
    # パッド
    PX0, PY0, PS, PG = 90, 1000, 205, 20
    def pad_rect(pi): c = pi % 4; rr = pi // 4; x = PX0 + c * (PS + PG); y = PY0 + rr * (PS + PG); return x, y, x + PS, y + PS
    labels = T(['キック役', 'キック役', 'スネア役', 'スネア役', 'ハット役', 'ハット役', 'ハット役', '上もの'], ['kick', 'kick', 'snare', 'snare', 'hat', 'hat', 'hat', 'top'])
    padimg = Image.new('RGBA', (W, H)); dp = ImageDraw.Draw(padimg)
    for pi in range(8):
        x0, y0, x1, y1 = pad_rect(pi); dp.rounded_rectangle((x0, y0, x1, y1), 26, outline=hsv(hues[pi], .5, .9) + (255,), width=4)
        dp.text((x0 + 20, y0 + 14), str(pi + 1), font=font(1, 40), fill=(255, 255, 255, 230)); dp.text((x1 - 20, y1 - 14), labels[pi], font=font(0, 26), fill=(230, 230, 230, 200), anchor='rd')
    pa = np.asarray(padimg).astype(np.float32) / 255; padov = (pa[..., :3] * 255 * pa[..., 3:4], pa[..., 3:4])
    hit_t = np.array([t for t, _ in hits]); hit_p = np.array([p for _, p in hits])
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', *ENC.V_FINAL, *ENC.A_FINAL, '-t', f'{sec:.3f}', os.path.join(od, 'v.mp4')], stdin=subprocess.PIPE)
    for f in range(int(sec * FPS)):
        t = f / FPS; fr = np.zeros((H, W, 3), np.float32); fr[:] = (14, 12, 22)
        fr[WY0:WY1, 60:60 + cols] = wv
        if t < INTRO:  # イントロ：波形の上を再生位置が進む
            px = 60 + int(sl_x[0][0] + (t / INTRO) * (INTRO * SR / len(view)) * cols); cv2.line(fr, (px, WY0), (px, WY1), (255, 255, 255), 3)
        # パッドの光（鳴ってから 0.25 秒で消える）
        recent = (hit_t <= t) & (hit_t > t - 0.25)
        lit = {}
        for tt, pi in zip(hit_t[recent], hit_p[recent]): lit[pi] = max(lit.get(pi, 0), 1 - (t - tt) / 0.25)
        lay = np.zeros((H, W, 3), np.uint8)
        for pi, v in lit.items():
            x0, y0, x1, y1 = pad_rect(pi); cv2.rectangle(lay, (x0 + 8, y0 + 8), (x1 - 8, y1 - 8), tuple(int(c * v) for c in hsv(hues[pi], .7, 1)), -1)
            s0, s1 = sl_x[pi]; cv2.rectangle(lay, (60 + s0, WY0 - 6), (60 + s1, WY1 + 6), tuple(int(c * v * 0.6) for c in hsv(hues[pi], .7, 1)), 3)
        # 16 ステップの列
        if t >= INTRO:
            b = int((t - INTRO) / BAR); stp = int(((t - INTRO) % BAR) / STEP); SY = 1490
            for s_ in range(16):
                x = 90 + s_ * 56; cv2.rectangle(lay, (x, SY), (x + 44, SY + 28), (255, 255, 255) if s_ == stp else (60, 60, 70), -1)
            lab = T(['キック役', '＋スネア役', '＋ハイハット役', '＋上もの', '', ''], ['kick', '+ snare', '+ hi-hat', '+ top', '', ''])[min(b, 5)]
            if lab: cv2.putText(lay, '', (0, 0), 0, 1, (0, 0, 0))
        fr = cv2.add(fr.astype(np.uint8), lay)
        s_ = cv2.GaussianBlur(cv2.resize(lay, (W // 4, H // 4)), (0, 0), 5); fr = cv2.add(fr, cv2.resize(s_, (W, H)))
        fr = fr.astype(np.float32); fr = fr * (1 - padov[1]) + padov[0]; fr = fr * (1 - ov[1]) + ov[0]
        im = fr.astype(np.uint8)
        if t >= INTRO:  # いま重なった層の名前
            b = min(5, int((t - INTRO) / BAR)); lab = T(['キック役', '＋スネア役', '＋ハイハット役', '＋上もの', '', ''], ['kick', '+ snare', '+ hi-hat', '+ top', '', ''])[b]
            if lab and (t - INTRO) % BAR < 1.2:
                pil = Image.fromarray(im); dd = ImageDraw.Draw(pil); dd.text((CX, 1545), lab, font=font(1, 44), fill=(255, 228, 150), anchor='ma', stroke_width=5, stroke_fill=(0, 0, 0)); im = np.asarray(pil)
        ff.stdin.write(np.ascontiguousarray(im).tobytes())
    ff.stdin.close(); ff.wait()
    mp4 = os.path.join(od, f'saww_beat_{rid}{SUF}.mp4'); os.replace(os.path.join(od, 'v.mp4'), mp4)
    q = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'reels', 'qa.py'), mp4], capture_output=True, text=True); open(os.path.join(od, 'qa.txt'), 'w').write(q.stdout + q.stderr)
    m = meta.get(rid) or {}; loc = ' · '.join(v for v in [m.get('recordedArea'), m.get('recordedCountry')] if v) or 'n/a'
    hook = cp[LANG].replace('\n', ' ' if LANG == 'en' else '')
    secs = ', '.join(f"{(p['t0']) / SR:.2f}" for p in pads)
    if LANG == 'en':
        cap = f"""[YouTube Shorts title]
{hook} (real recording) #Shorts

[Caption — Instagram and YouTube]
{hook}. {cp['who'][1]}.
Every sound in this beat is a slice of one real field recording — 8 slices on 8 pads, sequenced at {BPM} BPM. No drum samples, no synths, no pitch changes.
You can do the same in the free web app (Sampler: slice · 8 pads · loop): https://{URL}/

— Recording credit —
{r.get('title') or rid} — {r['author']} / {r['license']} {r.get('licenseURL') or ''}
Source: {r.get('url') or ''}
Changes: 8 short slices (at {secs} s) arranged into a beat, loudness adjusted, visual added

#naturesounds #beatmaking #fieldrecording #sampling #producer #shorts #saww
"""
    else:
        cap = f"""[YouTube Shorts title]
{hook}【本物の録音】 #Shorts

[Caption — Instagram and YouTube]
{hook}。{cp['who'][0]}。
このビートの音は全部、1つの実録音を8つに切ったものだけ（8パッド・{BPM} BPM）。ドラムの音源・シンセ・音程の変更は使っていません。
アプリのサンプラー（切る・8パッド・ループ）でも同じことができます（無料）：https://{URL}/

— Recording credit / 録音クレジット —
{r.get('title') or rid} — {r['author']} / {r['license']} {r.get('licenseURL') or ''}
Source / 出典: {r.get('url') or ''}
Location / 録音地: {loc}
Changes / 加工: 8 short slices (at {secs} s) arranged into a beat, loudness adjusted, visual added / 8つの短い切り出しを並べてビートに・音量の調整・映像の追加

#自然の音 #ビートメイク #サンプリング #フィールドレコーディング #shorts #naturesounds #beatmaking #saww
"""
    open(os.path.join(od, 'caption.txt'), 'w', encoding='utf-8').write(cap)
    print('made', mp4, 'pads', [round(p['cent']) for p in pads], flush=True)

for rid in a.ids.split(','):
    try: build(rid)
    except ValueError as e: print('skip', rid, e, flush=True)
