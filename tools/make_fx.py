#!/usr/bin/env python3
"""「〇〇の音をエフェクターに通すと…」— 意外な実録音を、アプリのペダルで変身させる縦動画（1080×1920・14秒・H.264/AAC）。
2026-12-02 オーナー「リールとショート動画もっと作るぞ。回ってるやつを参考にして映像作る。エフェクター使った面白い音の動画も出す」。
make_wow.py（聞いたことない自然の音：日本語の問いかけ・音が描くスペクトログラム・短いループ）と、make_pedal.py（アプリのペダル）を合わせた型。
- 台本（14秒）：0〜3秒 元の音（上に問いかけ）→ 3秒 エフェクター ON（一度に全部。変化がいちばん大きい瞬間）→ 9.5秒 OFF（聴き比べ）→ 10.5秒 ON。
- 映像：加工後の音のスペクトログラム。ON の瞬間に絵が変わる（残響で広がる、低い音が足される等）＝エフェクトが目で見える。下に使ったペダルの札（名前と主なつまみ）。
- 音：公開アプリのペダル（tools/render_pedal.js。OfflineAudioContext でアプリと同じ処理）。ON の区間は元の音の大きさにそろえる（うるさくしない）。最後に −14 LUFS・リミッター。
- 歪み系（ディストーション・ファズ・ビットクラッシャー・リングモジュレーター・グリッチ・スタッター）は使わない。言うのは「何を何にかけたか」だけ（効能や、録音にない事実は書かない）。
- 説明欄に、同じ録音・同じペダルをアプリで開く共有リンク（#p=…）。
使い方（アプリ本体のフォルダで python3 -m http.server 8765、直下に audio-ecosystem-sounds-1 のリンク）：
  python3 tools/make_fx.py --app ../audio-ecosystem/index.html --out <出力> --ids yellowstone-lake-sings,ricefield-frogs [--start 2026-12-04]
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'reels')); import encode as ENC  # 書き出しの設定（tools/reels/encode.py）
import argparse, datetime, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib import colormaps
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'; FR = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'; FM = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
URL = 'sawwaudio.github.io/audio-ecosystem'
W, H, FPS, SEC, SR, CX = 1080, 1920, 30, 14.0, 48000, 480
T_ON, T_OFF, T_ON2 = 3.0, 9.5, 10.5
HARSH = {'distortion', 'fuzz', 'bitcrush', 'ringmod', 'overdrive', 'dualdrive', 'glitch', 'stutter'}
COPY = {
    'yellowstone-lake-sings': {'q': '凍った湖の音を\nエフェクターに通すと…', 'name': '冬のイエローストーン湖の氷', 'en': 'Singing lake ice (Yellowstone) through shimmer reverb + pitch delay',
        'pedals': [{'id': 'reverb', 'v': {'type': 4, 'decay': 8, 'mix': 45}, 'show': ['type', 'decay']}, {'id': 'pitchdelay', 'v': {'interval': 12, 'time': 420, 'repeats': 40, 'mix': 35}, 'show': ['interval', 'time']}]},
    'ricefield-frogs': {'q': '田んぼのカエルの合唱を\nハーモナイザーで\n和音にすると', 'name': '夜の水田のカエルの合唱（和歌山）', 'en': 'Rice-paddy frog chorus (Wakayama) through a harmonizer + hall reverb',
        'pedals': [{'id': 'harmonizer', 'v': {'chord': 0, 'voices': 55, 'dry': 90}, 'show': ['chord', 'voices']}, {'id': 'reverb', 'v': {'type': 1, 'decay': 5, 'mix': 35}, 'show': ['type', 'decay']}]},
    'higurashi': {'q': 'ヒグラシの声に\nエフェクターを\n3つかけると', 'name': 'ヒグラシ', 'en': 'Evening cicada through phaser + memory delay + cloud reverb',
        'pedals': [{'id': 'phaser', 'v': {'rate': 0.3, 'depth': 70, 'feedback': 45, 'mix': 50}, 'show': ['rate', 'depth']}, {'id': 'memorydelay', 'v': {'mode': 2, 'mix': 40, 'repeats': 40}, 'show': ['mode', 'mix']}, {'id': 'reverb', 'v': {'type': 6, 'decay': 7, 'mix': 35}, 'show': ['type', 'decay']}]},
    'woodpecker-illinois': {'q': 'キツツキの連打に\nディレイをかけると', 'name': 'キツツキのドラミング（米国イリノイ・種名記載なし）', 'en': 'Woodpecker drumming (Illinois) through ping-pong delay + tape',
        'pedals': [{'id': 'pingpong', 'v': {'time': 250, 'repeats': 45, 'mix': 40}, 'show': ['time', 'repeats']}, {'id': 'tape', 'v': {'wow': 30, 'flutter': 20, 'age': 30, 'drop': 5}, 'show': ['wow', 'age']}]},
    'wolf': {'q': 'オオカミの遠吠えを\n和音にすると', 'name': 'オオカミの群れの遠吠え（フランス・ヴェルコール）', 'en': 'Wolf pack howling (Vercors) through a minor-chord harmonizer + dark reverb',
        'pedals': [{'id': 'harmonizer', 'v': {'chord': 1, 'voices': 60, 'dry': 90}, 'show': ['chord', 'voices']}, {'id': 'reverb', 'v': {'type': 7, 'decay': 7, 'mix': 40}, 'show': ['type', 'decay']}]},
    'howler-belize': {'q': 'ホエザルの声に\n1オクターブ下を\n重ねると', 'name': 'クロホエザルの夜の声（ベリーズ）', 'en': 'Black howler monkeys (Belize) with an octave below + dark reverb',
        'pedals': [{'id': 'octave', 'v': {'sub': 80, 'up': 0, 'dry': 70}, 'show': ['sub', 'dry']}, {'id': 'reverb', 'v': {'type': 7, 'decay': 5, 'mix': 30}, 'show': ['type', 'decay']}]},
    'humpback': {'q': 'クジラの歌に\nシマーリバーブを\nかけると', 'name': 'ザトウクジラの歌（米国モントレー湾）', 'en': 'Humpback whale song (Monterey Bay) through shimmer reverb + dimension chorus',
        'pedals': [{'id': 'reverb', 'v': {'type': 4, 'decay': 10, 'mix': 45}, 'show': ['type', 'decay']}, {'id': 'chorus', 'v': {'type': 3, 'mix': 35}, 'show': ['type', 'mix']}]},
}
ap = argparse.ArgumentParser(); ap.add_argument('--app', required=True); ap.add_argument('--out', required=True); ap.add_argument('--ids', required=True)
ap.add_argument('--start', default=datetime.date.today().isoformat()); ap.add_argument('--url', default='http://localhost:8765/index.html?lang=ja')
a = ap.parse_args()
h = open(a.app, encoding='utf-8').read(); appdir = os.path.dirname(os.path.abspath(a.app))
blk = lambda i: json.loads(re.search(r'id="%s">(.*?)</script>' % i, h, re.S).group(1))
recs = {r['id']: r for r in blk('ae-recordings')}; man = blk('ae-audio-manifest')['recordings']; meta = blk('ae-wildlife-meta')
DEF = json.load(open(os.path.join(appdir, 'build', 'pedals_def.json'), encoding='utf-8'))['pedals']
for c_ in COPY.values(): assert not ({p['id'] for p in c_['pedals']} & HARSH)
def allowed(r):
    L = r['license']; return (L.startswith('CC0') or L == 'Public domain' or L.startswith('CC BY ')) and 'SA' not in L and 'NC' not in L
def src(i): e = man[i]; return os.path.normpath(os.path.join(appdir, (e.get('pcm') or e['compat'])['parts'][0]['path']))
def decode(p, ch=1):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).mean(1)
F = {}
def font(path, n):
    if (path, n) not in F: F[(path, n)] = ImageFont.truetype(path, n)
    return F[(path, n)]
def text_block(d, cx, y, txt, path, size, fill, stroke=9, lh=1.18, maxw=820):
    f = font(path, size)
    while max(d.textlength(ln, font=f) for ln in txt.split('\n')) > maxw and size > 30: size -= 4; f = font(path, size)
    for ln in txt.split('\n'):
        d.text((cx, y), ln, font=f, fill=fill, anchor='ma', stroke_width=stroke, stroke_fill=(0, 0, 0, 230)); y += int(size * lh)
    return y
def fmt(pid, k, v):
    d = DEF[pid]
    if d.get('steps') and d['steps']['k'] == k:
        st = d['steps']; labs = st.get('labels')
        if labs: return labs[st['opts'].index(v)][0]
        return (f'+{v}' if v > 0 else str(v)) + '半音'
    kn = next(x for x in d['knobs'] if x['k'] == k); u = kn.get('u', '')
    val = (f'{v:.2f}'.rstrip('0').rstrip('.') if isinstance(v, float) else str(v)) + ('' if not u else (u if u in ('%',) else ' ' + u))
    return f"{kn['l'][0]} {val}"
def spec_rgb(x):
    n = 4096; hop = 512; win = np.hanning(n); fr = [np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]
    S = 20 * np.log10(np.array(fr) + 1e-7); fq = np.fft.rfftfreq(n, 1 / SR)
    prof = (10 ** (S / 20)).mean(0); cum = np.cumsum(prof) / prof.sum(); flo = max(30, fq[np.searchsorted(cum, 0.01)] * 0.7); fhi = min(20000, fq[np.searchsorted(cum, 0.995)] * 1.6)
    ys = np.geomspace(fhi, flo, H); img = np.array([np.interp(ys, fq, row) for row in S]).T
    lo, hi = np.percentile(img, 50), np.percentile(img, 99.8); v = np.clip((img - lo) / (hi - lo), 0, 1) ** 1.15
    return v, hop
def build(day, rid):
    r = recs[rid]; assert allowed(r), rid; cp = COPY[rid]; m = meta.get(rid) or {}; peds = cp['pedals']
    od = os.path.join(a.out, f'{day}_fx_{rid}'); os.makedirs(od, exist_ok=True)
    x = decode(src(rid)); dur = len(x) / SR
    env = np.sqrt(np.convolve(x ** 2, np.ones(SR // 50) / (SR // 50), 'same'))[::SR // 100]; flux = np.maximum(0, np.diff(env, prepend=env[0])); best, bs = 0.0, -1
    for s in np.arange(0, max(0.01, dur - SEC - 0.6), 0.1):
        i0 = int(s * 100)
        if i0 + int(SEC * 100) > len(env): break
        sc = flux[i0:i0 + 50].max() * 0.6 + env[i0:i0 + int(SEC * 100)].mean() * 0.4 + env[i0:i0 + 300].mean() * 0.6 + env[i0 + int(T_ON * 100):i0 + int(T_ON * 100) + 200].mean() * 0.4
        if sc > bs: bs, best = sc, float(s)
    st = best
    allp = list(range(len(peds)))
    job = {'url': a.url, 'rec': rid, 'start': st, 'sec': SEC, 'preroll': 3, 'looper': None, 'pedals': [{'id': p['id'], 'v': p['v']} for p in peds],
           'events': [{'t': 0, 'on': []}, {'t': T_ON, 'on': allp}, {'t': T_OFF, 'on': []}, {'t': T_ON2, 'on': allp}]}
    jp = os.path.join(od, 'job.json'); json.dump(job, open(jp, 'w'), ensure_ascii=False)
    env_ = dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())
    res = json.loads(subprocess.run(['node', os.path.join(ROOT, 'tools', 'render_pedal.js'), jp, os.path.join(od, 'raw.wav')], capture_output=True, text=True, check=True, env=env_).stdout.strip().splitlines()[-1])
    if res.get('errors'): raise SystemExit('page errors: ' + '; '.join(res['errors']))
    link = (res.get('link') or '').replace('http://localhost:8765/', f'https://{URL}/')
    if not link.startswith('https://'): link = ''
    raw = os.path.join(od, 'raw.wav'); wav = os.path.join(od, 'audio.wav')
    m1 = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(m1[m1.rindex('{'):m1.rindex('}') + 1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.6:attack=0.5:release=30:level=false", '-ar', '48000', wav], check=True)
    os.remove(raw)
    y = decode(wav)
    # 区間ごとの音量（元の音と ON の差。うるさくなっていないか）
    def db(a0, a1): w = y[int(a0 * SR):int(a1 * SR)]; return round(20 * math.log10(max(1e-6, float(np.sqrt((w ** 2).mean())))), 1)
    seg = {'raw': db(0.1, T_ON), 'on': db(T_ON + 0.4, T_OFF), 'off': db(T_OFF + 0.3, T_ON2), 'on2': db(T_ON2 + 0.3, SEC - 0.3)}
    # スペクトログラム：最初のコマの「過去」は、録音の開始位置の前（元の音）
    PPS = 300; VIS = 0.80 * W / PPS; play = int(W * 0.80)
    pre = x[max(0, int((st - VIS) * SR)):int(st * SR)]; pre = np.concatenate([np.zeros(int(VIS * SR) - len(pre)), pre]) if len(pre) < int(VIS * SR) else pre
    # 前の部分と加工後の音量の釣り合い：同じ物差しでそろえる
    pre = pre / max(1e-6, np.sqrt((pre ** 2).mean())) * max(1e-6, np.sqrt((y[:int(T_ON * SR)] ** 2).mean())) if np.any(pre) else pre
    xx = np.concatenate([pre, y]); v, hop = spec_rgb(xx)
    cols = int(len(xx) / SR * PPS); tf = np.linspace(0, v.shape[1] - 1, cols); i0 = np.floor(tf).astype(int); i1 = np.minimum(i0 + 1, v.shape[1] - 1); w_ = (tf - i0)[None, :]; v = v[:, i0] * (1 - w_) + v[:, i1] * w_
    rgb = (colormaps['magma'](v)[..., :3] * 255).astype(np.uint8); total = rgb.shape[1]
    # 文字・札
    base = Image.new('RGBA', (W, H)); bd = ImageDraw.Draw(base)
    bd.rounded_rectangle((CX - 170, 92, CX + 170, 148), 28, fill=(0, 0, 0, 150)); bd.text((CX, 120), '音を出して聴いてください', font=font(FR, 26), fill=(255, 255, 255, 235), anchor='mm')
    qy = text_block(bd, CX, 200, cp['q'], FB, 88, (255, 255, 255, 255))
    cred = f'Recording: {r["author"]} · {r["license"]}'
    bd.text((60, 1610), cred[:60], font=font(FR, 26), fill=(225, 225, 225, 230), stroke_width=2, stroke_fill=(0, 0, 0, 200))
    bd.text((60, 1648), f'Pedals: SAE app · {URL}', font=font(FR, 22), fill=(200, 200, 200, 220), stroke_width=2, stroke_fill=(0, 0, 0, 200))
    def chips(d, on, k):
        yy = 1395; xx_ = 50
        for p in peds:
            nm = DEF[p['id']]['name'][0]; sub = ' / '.join(fmt(p['id'], kk, p['v'][kk]) for kk in p['show'])
            w1 = max(d.textlength(nm, font=font(FM, 34)), d.textlength(sub, font=font(FR, 22))) + 64
            if xx_ + w1 > 900: xx_ = 50; yy -= 118
            col = (255, 214, 120) if on else (120, 120, 120)
            d.rounded_rectangle((xx_, yy, xx_ + w1, yy + 100), 22, fill=(0, 0, 0, 175), outline=(*col, 255), width=4 if on else 2)
            d.ellipse((xx_ + 18, yy + 22, xx_ + 36, yy + 40), fill=(255, 70, 50, 255) if on else (80, 50, 46, 255))
            d.text((xx_ + 46, yy + 12), nm, font=font(FM, 34), fill=(255, 255, 255, 255 if on else 150))
            d.text((xx_ + 24, yy + 60), sub, font=font(FR, 22), fill=(230, 230, 230, 240 if on else 130)); xx_ += w1 + 18
    ov = {}
    def overlay(state, k):
        key = (state, min(8, int(k / 0.04)))
        if key in ov: return ov[key]
        o = base.copy(); d = ImageDraw.Draw(o); al = min(1, k / 0.25)
        lab, sub = {'raw': ('元の音', cp['name']), 'on': ('エフェクター ON', None), 'off': ('OFF（元の音）', None)}[state]
        f = font(FB, 72 if state == 'on' else 60); tw = d.textlength(lab, font=f); py = qy + 40
        hgt = 100 if not sub else 160
        d.rounded_rectangle((CX - tw / 2 - 36, py - 16, CX + tw / 2 + 36, py + hgt), 28, fill=(0, 0, 0, int(160 * al)))
        d.text((CX, py), lab, font=f, fill=((255, 214, 120) if state == 'on' else (255, 255, 255)) + (int(255 * al),), anchor='ma')
        if sub: d.text((CX, py + 92), sub, font=font(FR, 30), fill=(235, 235, 235, int(255 * al)), anchor='ma')
        chips(d, state == 'on', k); ov[key] = o; return o
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a',
                           *ENC.V_FINAL, '-pix_fmt', 'yuv420p', *ENC.A_FINAL, '-ar', '48000', '-t', str(SEC), '-movflags', '+faststart', os.path.join(od, 'video.mp4')], stdin=subprocess.PIPE)
    fade = np.linspace(0.25, 1, 140)[None, :, None]
    for f_ in range(int(SEC * FPS)):
        t = f_ / FPS; c1 = int(VIS * PPS + t * PPS); c0 = c1 - play
        fr = np.zeros((H, W, 3), np.uint8); part = rgb[:, max(0, c0):min(total, c1)]; fr[:, play - part.shape[1]:play] = part
        fr[:, :140] = (fr[:, :140] * fade).astype(np.uint8); fr[700:1380, play - 2:play + 2] = np.maximum(fr[700:1380, play - 2:play + 2], 230)
        state, t0 = ('raw', 0) if t < T_ON else ('on', T_ON) if t < T_OFF else ('off', T_OFF) if t < T_ON2 else ('on', T_ON2)
        im = Image.fromarray(fr).convert('RGBA'); im.alpha_composite(overlay(state, t - t0)); ff.stdin.write(im.convert('RGB').tobytes())
    ff.stdin.close(); ff.wait()
    out = os.path.join(od, f'saww_fx_{day}_{rid}.mp4'); os.replace(os.path.join(od, 'video.mp4'), out)
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'reels', 'qa.py'), out], capture_output=True)
    qa = json.load(open(os.path.join(od, 'qa.json')))
    json.dump({'segments_db': seg, 'on_vs_raw_db': round(max(seg['on'], seg['on2']) - seg['raw'], 1), 'start': st, 'render': res}, open(os.path.join(od, 'fx_qa.json'), 'w'), ensure_ascii=False, indent=1)
    loc = ' · '.join(v_ for v_ in [m.get('recordedArea'), m.get('recordedCountry')] if v_) or r.get('location') or ''
    qline = cp['q'].replace('\n', '').replace('…', '')
    setting = '\n'.join('・' + DEF[p['id']]['name'][0] + ' / ' + DEF[p['id']]['name'][1] + '：' + '、'.join(fmt(p['id'], kk, vv) for kk, vv in p['v'].items() if kk in [x_['k'] for x_ in DEF[p['id']]['knobs']] or (DEF[p['id']].get('steps') or {}).get('k') == kk) for p in peds)
    cap = f"""[YouTube Shorts title]
{qline}…【本物の録音】 #Shorts

[Caption — Instagram and YouTube]
{qline}…
最初の3秒が元の録音、そのあと SAE アプリのエフェクターを ON。途中で一度 OFF にして聴き比べています。音量は元の音にそろえています。
映像は、この音そのものを描いたもの（スペクトログラム：縦が音の高さ、明るさが音の強さ）。

使ったエフェクター：
{setting}

▶ 同じ録音・同じエフェクターをアプリで鳴らす（無料）:
{link or 'https://' + URL + '/'}

{cp['en']}. A real field recording, then the SAE app's pedals switched on at 0:03 (off again at 0:09 for comparison).

— Recording credit / 録音クレジット —
{r.get('title') or rid} — {r['author']} / {r['license']} {r.get('licenseURL') or ''}
Source / 出典: {r.get('url') or ''}
Location / 録音地: {loc or '記載なし'}
Changes / 加工: excerpt ({st:.1f}–{st + SEC:.1f} s), processed with the SAE app's pedals from 0:03 (settings above), loudness matched, spectrogram visual added / 抜粋・3秒目からペダルで加工（上の設定）・音量の調整・映像の追加

#エフェクター #自然の音 #フィールドレコーディング #音で遊ぶ #shorts #effectspedal #naturesounds #saww
"""
    open(os.path.join(od, 'caption.txt'), 'w', encoding='utf-8').write(cap)
    print('made', out, 'qa', qa['ok'], qa['problems'], 'seg', seg, 'link', len(link), flush=True)
d0 = datetime.date.fromisoformat(a.start)
for k, rid in enumerate(a.ids.split(',')): build((d0 + datetime.timedelta(days=k)).isoformat(), rid)
