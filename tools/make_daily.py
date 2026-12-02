#!/usr/bin/env python3
"""毎日の縦動画（Instagram リール・YouTube ショート共用：1080×1920・20秒・H.264/AAC）を作る。
1本＝実録音1件。映像は公開アプリと同じシェーダー（tools/render_visual.js）。画面に録音名・録音者・ライセンスを入れ、説明欄用のクレジット（caption.txt）も作る。
- 使うのは CC0・パブリックドメイン・CC BY の録音だけ（BY-SA・NC は使わない）。World Voices は使わない。
- 画面の文字と説明文は英語が既定（2026-11-13 オーナー指示）。説明文には日本語も添える。英語名のない録音は選ばない。
- 使った録音は tools/daily_history.json に記録し、同じ録音・同じ分類・同じ映像が続かないように回す。
使い方：python3 tools/make_daily.py --app ../audio-ecosystem-sounds-1/index.html --out <出力フォルダ> --start 2026-11-14 --days 7
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'reels')); import encode as ENC  # 書き出しの設定（tools/reels/encode.py）
import argparse, datetime, hashlib, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'; R = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
URL = 'sawwaudio.github.io/audio-ecosystem'   # 2026-11-18 アプリの正しい場所（sounds-1 は音の置き場）
CATS = ['ambience', 'birds', 'aquatic', 'insects', 'amphibians', 'mammals']
CAT_JA = {'ambience': '環境音', 'birds': '鳥', 'aquatic': '水の生き物', 'insects': '虫', 'amphibians': '両生類', 'mammals': '哺乳類'}
STYLES = ['contour', 'flow', 'geometry']
ap = argparse.ArgumentParser(); ap.add_argument('--app', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--start', required=True); ap.add_argument('--days', type=int, default=7); ap.add_argument('--sec', type=float, default=20); ap.add_argument('--mix', default='didge', choices=['didge', 'field'])
ap.add_argument('--look', default='auto', choices=['auto', 'specimen', 'full', 'v2'])  # v2＝新しいリールテンプレート（Visual Engine 2.0。2026-11-24 オーナー「新しいリールテンプレートを活かしてどれがウケる映像か研究する」）
ap.add_argument('--v2style', default='cycle', help='v2 のテンプレート：life-earth／life-organic／life-particle／life-math、cycle＝1本ごとに順に')
ap.add_argument('--v2app', default='', help='v2 の描き方を読む index.html（本体 main。latest52 にはまだ無い）'); ap.add_argument('--warm', type=float, default=4.0, help='v2：最初のコマより前に育てておく秒数（最初のフレームから完成した絵）')  # auto＝1本ごとに tools/perf/prefs.json の look の重みで選ぶ（2026-11-18 いろいろな映像を出して最適化）  # specimen＝黒地の中央に音で育つ形を一つ（2026-11-14 参考リール）
ap.add_argument('--hook', default='none', choices=['none', 'guess'], help='guess＝「これ、何の音？」クイズ型（自然音だけ・出だしから音・答えは後半・15秒）。2026-11-19 伸ばす施策')
ap.add_argument('--pattern', default=''); ap.add_argument('--version', type=int, default=1)  # 2026-11-14 パターン化（tools/make_reel.py から渡す）
a = ap.parse_args()
if a.hook == 'guess':
    a.mix = 'field'; a.look = 'full'
    if a.sec == 20: a.sec = 15
h = open(a.app, encoding='utf-8').read(); appdir = os.path.dirname(os.path.abspath(a.app))
blk = lambda i: json.loads(re.search(r'id="%s">(.*?)</script>' % i, h, re.S).group(1))
recs = {r['id']: r for r in blk('ae-recordings')}; cat = blk('ae-categories')['categories']; man = blk('ae-audio-manifest')['recordings']; meta = blk('ae-wildlife-meta')
HP = os.path.join(ROOT, 'tools', 'daily_history.json'); hist = json.load(open(HP, encoding='utf-8')) if os.path.exists(HP) else []
used = {x['id'] for x in hist}
CH = os.path.join(ROOT, 'tools', 'calm_history.json'); used |= {x['id'] for x in (json.load(open(CH, encoding='utf-8')) if os.path.exists(CH) else [])}   # 2026-11-24 CALM で使った録音も避ける（同じ週に同じ音が2回出ないように）
def allowed(r):
    L = r['license']; return (L.startswith('CC0') or L == 'Public domain' or L.startswith('CC BY ')) and 'SA' not in L and 'NC' not in L
def src(i):
    try: return os.path.normpath(os.path.join(appdir, man[i]['pcm']['parts'][0]['path']))
    except Exception: return None
pool = {c: sorted(i for i, r in recs.items() if cat.get(i, {}).get('cat') == c and allowed(r) and i not in used and (r.get('embeddedDuration') or 0) >= a.sec + 1 and src(i) and os.path.exists(src(i)) and (meta.get(i) or {}).get('en')) for c in CATS}
al = lambda s, e: f"if(lt(t,{s}),0,if(lt(t,{s+0.6}),(t-{s})/0.6,if(lt(t,{e-0.6}),1,if(lt(t,{e}),({e}-t)/0.6,0))))"
def run(cmd): subprocess.run(cmd, check=True)
day0 = datetime.date.fromisoformat(a.start); n0 = len(hist); made = []
PP = os.path.join(ROOT, 'tools', 'perf', 'prefs.json'); PREFS = json.load(open(PP, encoding='utf-8')) if os.path.exists(PP) else {}
LOOKS = ['specimen', 'full']
def look_for(k):
    if LOOK0 != 'auto': return LOOK0
    w = PREFS.get('look') or {}; ws = [float(w.get(v, 1)) for v in LOOKS]; prev = (hist[-1].get('pattern') if hist else '')
    if prev in LOOKS: ws[LOOKS.index(prev)] *= .35
    r = int(hashlib.sha1(f'look{k}'.encode()).hexdigest(), 16) % 10000 / 10000 * sum(ws)
    return LOOKS[0] if r < ws[0] else LOOKS[1]
LOOK0 = a.look
for d in range(a.days):
    k = n0 + d; c = next((CATS[(k + j) % len(CATS)] for j in range(len(CATS)) if pool[CATS[(k + j) % len(CATS)]]), None)
    if not c: print('使える録音がもうありません'); break
    if a.hook != 'guess': a.look = look_for(n0 + d)
    i = pool[c].pop(int(hashlib.sha1(f'{k}'.encode()).hexdigest(), 16) % len(pool[c])); r = recs[i]; style = STYLES[k % 3]
    hue = 150 + int(hashlib.sha1(i.encode()).hexdigest(), 16) % 150; date = (day0 + datetime.timedelta(days=d)).isoformat()
    od = os.path.join(a.out, f'{date}_{i}'); os.makedirs(od, exist_ok=True); en = (meta.get(i) or {}).get('en') or ''
    dur = float(r['embeddedDuration']); ss = max(0, min(2.0, dur - a.sec - .2)); wav = os.path.join(od, 'audio.wav')
    # 音：ディジュリドゥが中心（VCSL・CC0）。下にパイプオルガンのペダル（C1 を半音上げて C#1。ディジュリドゥの基音 約69Hz = C#2 の1オクターブ下）。
    # その上に、この回の実録音（自然の音）を少し小さく重ねる。2026-11-14 オーナー指示「リールはディジュリドゥの音中心に低音入れたほうがいい」。
    if a.mix == 'didge':
        P = lambda n: os.path.join(appdir, n)
        phr = ['vcsl_Didgeridoo1_Phrase1_Main.flac', 'vcsl_Didgeridoo1_Phrase3_Main.flac', 'vcsl_Didgeridoo1_Phrase5_Main.flac', 'vcsl_Didgeridoo1_Phrase8_Main.flac']
        sus = ['vcsl_Didgeridoo1_Sus2_Main.flac', 'vcsl_Didgeridoo1_Sus3_Main.flac', 'vcsl_Didgeridoo1_Sus8_Main.flac']
        d1 = P('instruments/pcm/' + phr[k % 4]); d2 = P('instruments/pcm/' + sus[k % 3]); d3 = P('instruments/pcm/' + phr[(k + 1) % 4]); org = P('instruments/pcm/vcsl_NT5_PedalQuiet_C1_rr1.flac')
        semi = 2 ** (1 / 12)
        fc = (f'[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];[2:a]aresample=48000,aformat=channel_layouts=stereo[a2];'
              f'[a0][a1]acrossfade=d=2:c1=tri:c2=tri[x01];[x01][a2]acrossfade=d=2:c1=tri:c2=tri,loudnorm=I=-17:TP=-2,apad,atrim=0:{a.sec}[didge];'
              f'[3:a]asetrate={44100*semi:.1f},aresample=48000,aformat=channel_layouts=stereo[o1];[4:a]asetrate={44100*semi:.1f},aresample=48000,aformat=channel_layouts=stereo[o2];'
              f'[o1][o2]acrossfade=d=3:c1=tri:c2=tri,lowpass=f=220,loudnorm=I=-24:TP=-6,apad,atrim=0:{a.sec}[bass];'
              f'[5:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=140,loudnorm=I=-25:TP=-4,apad,atrim=0:{a.sec}[field];'
              f'[didge][bass][field]amix=inputs=3:normalize=0:duration=longest,atrim=0:{a.sec},loudnorm=I=-15:TP=-1.5,afade=t=in:d=0.6,afade=t=out:st={a.sec-1.0}:d=1.0[out]')
        run(['ffmpeg', '-v', 'error', '-y', '-i', d1, '-i', d2, '-i', d3, '-i', org, '-i', org, '-ss', str(ss), '-t', str(a.sec + 1), '-i', src(i), '-filter_complex', fc, '-map', '[out]', '-ar', '48000', '-ac', '2', wav])
    else:
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(ss), '-t', str(a.sec), '-i', src(i), '-af', (f'loudnorm=I=-15:TP=-1.5,afade=t=in:d=0.04,afade=t=out:st={a.sec-0.8}:d=0.8' if a.hook == 'guess' else f'loudnorm=I=-18:TP=-1.5,afade=t=in:d=0.6,afade=t=out:st={a.sec-1.0}:d=1.0'), '-ar', '48000', '-ac', '2', wav])
    base = os.path.join(od, 'base.mp4'); V2S = ['life-earth', 'life-organic', 'life-particle', 'life-math']
    v2s = (V2S[sum(1 for x in hist if x.get('look') == 'v2') % 4] if a.v2style == 'cycle' else a.v2style) if a.look == 'v2' else None
    if a.look == 'v2' and not os.path.exists(base): run(['node', os.path.join(ROOT, 'tools', 'render_v2.js'), '--audio', wav, '--app', a.v2app or a.app, '--out', base, '--style', v2s, '--seed', str(int(hashlib.sha1(i.encode()).hexdigest(), 16) % 99991), '--warm', str(a.warm)])
    if not os.path.exists(base): run(['node', os.path.join(ROOT, 'tools', 'render_visual.js'), '--audio', wav, '--app', a.app, '--out', base, '--size', '1080x1920', '--plan', f'{style}:{a.sec}', '--hue', str(hue)] + (['--hook'] if a.hook == 'guess' else []))
    fs = [] if a.look == 'specimen' else ['drawbox=x=0:y=150:w=iw:h=460:color=black@0.28:t=fill', 'drawbox=x=0:y=1500:w=iw:h=420:color=black@0.45:t=fill']; tn = [0]
    mask = os.path.join(od, 'mask.mp4')
    if a.look == 'specimen' and not os.path.exists(mask):
        run([sys.executable, os.path.join(ROOT, 'tools', 'specimen_mask.py'), '--audio', wav, '--out', mask, '--sec', str(a.sec), '--seed', str(int(hashlib.sha1(i.encode()).hexdigest(), 16) % 9973), '--rim', os.path.join(od, 'rim.mp4')])
    def dt(txt, f, sz, x, y, alpha, col='0xf1ece0'):
        p = os.path.join(od, f't{tn[0]}.txt'); tn[0] += 1; open(p, 'w', encoding='utf-8').write(txt)
        fs.append(f"drawtext=fontfile={f}:textfile={p}:fontsize={sz}:fontcolor={col}:x={x}:y={y}:alpha='{alpha}':shadowcolor=black@0.7:shadowx=0:shadowy=2")
    cut = lambda s, n: s if len(s) <= n else s[:n - 1] + '…'
    E = a.sec - .3; jp = r['jp']; sz = 62 if len(jp) <= 14 else 48 if len(jp) <= 19 else 38
    import textwrap
    GQ = a.hook == 'guess'; RV = round(a.sec * .6, 1)   # 答えを出す時刻
    if GQ:   # 2026-11-19 クイズ型：最初の0秒から問い。答えは後半（最後まで見る理由）。名前は出さない
        dt('SOUND ON', R, 34, '(w-text_w)/2', 190, al(-0.6, RV - .3), '0xa9c1b6'); dt("What's making this sound?", B, 62, '(w-text_w)/2', 250, al(-0.6, RV - .3)); dt('これ、何の音？', B, 58, '(w-text_w)/2', 335, al(-0.6, RV - .3))
        dt('Answer in a few seconds', R, 30, '(w-text_w)/2', 420, al(1.5, RV - .3), '0xa9c1b6')
    else:
        dt('20 SECONDS IN NATURE', R, 34, '(w-text_w)/2', 200, al(.4, 5.2), '0xa9c1b6'); dt('Close your eyes.', B, 66, '(w-text_w)/2', 270, al(.4, 5.2))
    main, sub = (en.split(': ', 1) + [''])[:2] if len(en) > 30 and ': ' in en else (en, '')
    main = re.sub(r'\s*\([^)]*\)\s*$', '', main) if len(main) > 34 and main.endswith(')') else main  # 長い時は末尾の（地名）を落とす（説明欄に残る）
    lines = textwrap.wrap(main, 26)[:2]; ez = 56 if max(len(x) for x in lines) <= 20 else 46
    y = 215
    T0, T1 = (RV, a.sec - 3.6) if GQ else (5.6, 14.2)
    if GQ: dt("It's", R, 36, '(w-text_w)/2', y - 60, al(T0, T1), '0xa9c1b6')
    for ln in lines: dt(ln, B, ez, '(w-text_w)/2', y, al(T0, T1)); y += ez + 14
    if sub:
        for ln in textwrap.wrap(sub, 40)[:2]: dt(ln, R, 32, '(w-text_w)/2', y + 6, al(T0, T1)); y += 44
    dt(cut(re.sub(r'\s*（[^）]*）\s*$', '', jp) or jp, 30), R, 30, '(w-text_w)/2', y + 12, al(T0, T1), '0xa9c1b6')   # 画面では末尾の（場所・注記）を省く（説明欄に残る）
    loc = r.get('location') or ''
    TE = a.sec - 3.4 if GQ else 14.6
    dt('Play this sound yourself.', B, 58, '(w-text_w)/2', 220, al(TE, E)); dt('saww audio ecosystem', B, 50, '(w-text_w)/2', 315, al(TE, E)); dt(URL, R, 32, '(w-text_w)/2', 400, al(TE, E), '0xa9c1b6')
    dt(cut(f'Recording: {r["author"]} · {r["license"]}', 52), R, 30, 60, 1560, al(.4, E), '0xdfe9e3'); dt('Didgeridoo & organ pedal: VCSL (Versilian Studios) · CC0 1.0' if a.mix == 'didge' else 'Real field recording · full credits in caption', R, 24, 60, 1610, al(.4, E), '0xa9c1b6')
    vf = os.path.join(od, 'vf.txt'); out = os.path.join(od, f'saww_{date}_{i}.mp4')
    enc = [*ENC.V_FINAL, '-movflags', '+faststart', out]
    if a.look == 'specimen':
        open(vf, 'w').write(f'[0:v]eq=contrast=1.12:brightness=0.03,format=yuva420p[b];[1:v]scale=1080:1920:flags=lanczos,format=gray[m];[b][m]alphamerge[bm];'
                            f'[4:v]scale=1080:1920:flags=lanczos,gblur=sigma=1.1,format=gray[rm];[5:v]format=yuva420p[rc];[rc][rm]alphamerge[rg];'
                            f'[2:v][bm]overlay=shortest=1[x];[x][rg]overlay=shortest=1,' + ','.join(fs) + ',format=yuv420p[v]')
        run(['ffmpeg', '-v', 'error', '-y', '-i', base, '-i', mask, '-f', 'lavfi', '-i', f'color=black:s=1080x1920:r=30:d={a.sec}', '-i', wav,
             '-i', os.path.join(od, 'rim.mp4'), '-f', 'lavfi', '-i', f'color=0xf3e6d2:s=1080x1920:r=30:d={a.sec}',
             '-filter_complex_script', vf, '-map', '[v]', '-map', '3:a', *ENC.A_FINAL] + enc)
    else:
        open(vf, 'w').write(('eq=gamma=1.25:saturation=1.1,' if a.look == 'v2' else '') + ','.join(fs) + ',format=yuv420p')   # v2：暗い地に光を積む絵なので、全テンプレート共通で少し持ち上げる（最初の1秒の明るさ）
        run(['ffmpeg', '-v', 'error', '-y', '-i', base, '-filter_script:v', vf, '-c:a', 'copy'] + enc)
    name_en = en or r.get('latin') or r['jp']
    GN = sum(1 for x in hist if x.get('hook') == 'guess') + 1   # シリーズ番号
    if GQ:
        head = f"""[YouTube Shorts title]
What's making this sound? #{GN} 🔊 Answer at the end | これ、何の音？ #Shorts

[Caption — Instagram and YouTube]
What's making this sound? Guess before the answer appears — then tell us if you got it right.
A real field recording, nothing added. The visual is drawn from the sound itself.
"""
    else:
        head = f"""[YouTube Shorts title]
{cut(en, 60)} | 20 seconds in nature #Shorts

[Caption — Instagram and YouTube]
Close your eyes. {'Didgeridoo and deep organ bass over a real field recording' if a.mix == 'didge' else 'A real field recording, nothing added'}: {en}.
The visual is drawn from the sound itself — its low end, its highs, its onsets.
"""
    cap = head + f"""
Play this sound yourself, layer it, and turn it into video. All features are free until Dec 31, 2026 (JST):
https://{URL}/

{('これ、何の音？ 答えが出る前に当ててみてください（答えは動画の後半と、この下のクレジットに）。実際の録音だけで、何も足していません。映像は、この音そのものから描いています。' if GQ else (f'目を閉じて、{int(a.sec)}秒。ディジュリドゥと低いオルガンの音に、{jp}の実録音を重ねました。映像は、この音そのものから描いています。' if a.mix == 'didge' else f'目を閉じて、{int(a.sec)}秒。{jp}の実録音だけで、何も足していません。映像は、この音そのものから描いています。'))}
自分で鳴らして、重ねて、映像にできます（2026年12月31日まで全機能を無料開放中）。

— Recording credit / 録音クレジット —
{r.get('title') or en} — {r['author']} / {r['license']} {r.get('licenseURL') or ''}
Source / 出典: {r.get('url') or ''}
Location / 録音地: {loc or '記載なし'}
Changes / 加工: excerpt ({ss:.1f}–{ss+a.sec:.1f} s), {('loudness adjusted, fades, mixed with didgeridoo and organ pedal, visual added / 抜粋・音量の調整・両端のフェード・ディジュリドゥとオルガンのペダルとのミックス・映像の追加' + chr(10) + chr(10) + 'Didgeridoo & organ pedal / ディジュリドゥ・オルガンのペダル: Versilian Community Sample Library (VCSL) — Versilian Studios LLC / VCSL contributors / CC0 1.0 https://github.com/sgossner/VCSL (pitch-shifted, crossfaded / 音程の調整・つなぎ)') if a.mix == 'didge' else 'loudness adjusted, fades, visual added / 抜粋・音量の調整・フェード・映像の追加'}
All credits / 全クレジット: https://sawwaudio.github.io/audio-ecosystem/credits.html

#saww #sawwaudioecosystem #natureasaninstrument #fieldrecording #soundscape #naturesounds #audiovisual #自然音 #フィールドレコーディング
"""
    open(os.path.join(od, 'caption.txt'), 'w', encoding='utf-8').write(cap)
    for f in os.listdir(od):
        if re.match(r't\d+\.txt|vf\.txt', f): os.remove(os.path.join(od, f))
    hist.append({'date': date, 'id': i, 'pattern': a.pattern or ('guess' if a.hook == 'guess' else 'specimen' if a.look == 'specimen' else f'v2-{v2s}' if a.look == 'v2' else 'full'), 'v2style': v2s, 'warm': a.warm if v2s else None, 'hook': a.hook, 'look': a.look, 'sec': a.sec, 'version': a.version, 'mix': a.mix, 'cat': c, 'style': style, 'hue': hue, 'license': r['license'], 'author': r['author'], 'file': os.path.basename(out)})
    json.dump(hist, open(HP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); made.append(out); print('made', out, flush=True)
print(len(made), '本')
