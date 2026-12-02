#!/usr/bin/env python3
"""v0.96：生音の楽器と低音を増やす（オーナー 2026-12-02「生音の楽器の種類も増やす / 生音の低音の種類も増やす」）。v0.55 の取り込みと同じ手順。

- 原本（どちらも CC0 1.0。LICENSE を取得して確認）
  - VSCO-2-CE（Versilian Studios Chamber Orchestra 2 Community Edition）https://github.com/sgossner/VSCO-2-CE 固定コミット 440300901dfe9275fd84e0b7763af1f8443ae62e
    録音 Sam Gossner・Simon Dalzell（README）。アップライトピアノは Simon Dalzell（Ivy Audio、Info.txt）。
  - VCSL https://github.com/sgossner/VCSL 固定コミット c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e（ハンドチャイム・オカリナ・バスリコーダー）
  - 取得は git の部分取得（必要なファイルだけ）。原本 WAV の SHA-256 を台帳に残す。
- 配信：instruments/pcm/<元の名前>.flac（原本 PCM とビット単位で同一＝無加工）と instruments/compat/<id>.mp3（モノラル 44.1kHz 128kbps）。
- 音高（midi）は実測。ファイル名の音名は、ヴァイオリン（arco）とアップライトピアノ（キー番号の対応表）以外は1オクターブ下の表記だったので、
  名前＋1オクターブの近く（±0.7 半音）で基音（なければ第2・第3倍音÷次数）を測り、その中央値を使う（build/measure_v096.json）。
- gain：持続音は鳴っている区間の RMS を −20 dBFS、撥弦・打楽器はピークを −6 dBFS にそろえる係数（再生時に掛ける。ファイルは無加工）。
使い方：python3 build/import_v096.py <VSCO-2-CE のフォルダ> <VCSL のフォルダ>
"""
import hashlib, json, os, re, subprocess, sys, csv, io, urllib.parse
import numpy as np, soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SRC = {'vsco': sys.argv[1], 'vcsl': sys.argv[2]}
COMMIT = {'vsco': '440300901dfe9275fd84e0b7763af1f8443ae62e', 'vcsl': 'c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e'}
REPO = {'vsco': 'https://github.com/sgossner/VSCO-2-CE', 'vcsl': 'https://github.com/sgossner/VCSL'}
RAW = {'vsco': 'https://raw.githubusercontent.com/sgossner/VSCO-2-CE/', 'vcsl': 'https://raw.githubusercontent.com/sgossner/VCSL/'}
sha = lambda b: hashlib.sha256(b).hexdigest()
M = json.load(open(P('build/measure_v096.json'), encoding='utf-8'))
HITS = {'violinPizz', 'contrabassPizz', 'celloPizz', 'handChimes', 'bassDrum', 'uprightPiano'}
NAME_JA = {'violin': 'ヴァイオリン（弓・実録音）', 'flute': 'フルート（実録音）', 'clarinet': 'クラリネット（実録音）', 'oboe': 'オーボエ（実録音）',
           'horn': 'ホルン（実録音）', 'uprightPiano': 'アップライトピアノ（実録音）', 'violinPizz': 'ヴァイオリンのピチカート（実録音）',
           'handChimes': 'ハンドチャイム（実録音）', 'ocarina': 'オカリナ（実録音）',
           'contrabass': 'コントラバス（弓・実録音）', 'contrabassPizz': 'コントラバスのピチカート（実録音）', 'cello': 'チェロ（弓・実録音）',
           'celloPizz': 'チェロのピチカート（実録音）', 'tuba': 'チューバ（実録音）', 'bassoon': 'ファゴット（実録音）',
           'bassRecorder': 'バスリコーダー（実録音）', 'bassDrum': '大太鼓（実録音）'}
ROLE = {k: ('bass' if k in ('contrabass', 'contrabassPizz', 'cello', 'celloPizz', 'tuba', 'bassoon', 'bassRecorder', 'bassDrum') else 'melody') for k in NAME_JA}


def level_gain(x, sr, hit):
    m = x.mean(1)
    if hit:
        return float(10 ** (-6 / 20) / max(1e-9, np.abs(x).max()))
    w = int(sr * .1); n = len(m) // w
    rms = np.sqrt((m[:n * w].reshape(n, w) ** 2).mean(1))
    act = rms[rms > rms.max() * 10 ** (-30 / 20)]
    return float(10 ** (-20 / 20) / max(1e-9, np.sqrt((act ** 2).mean())))


def ffmpeg(*a):
    return subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], capture_output=True, check=True).stdout


def main():
    insts = json.load(open(P('data/instrument_samples.json'), encoding='utf-8'))
    man = json.load(open(P('data/audio_manifest.json'), encoding='utf-8'))
    audit = json.load(open(P('data/source_audit.json'), encoding='utf-8'))
    ids = [i['id'] for i in insts]
    count = {}
    for r in M:
        kind, s, path = r['kind'], r['src'], r['path']
        count[kind] = count.get(kind, 0) + 1
        iid = f'{kind}-{count[kind]}'
        src = os.path.join(SRC[s], path)
        raw = open(src, 'rb').read()
        info = sf.info(src)
        x, sr = sf.read(src, always_2d=True)
        bits = {'PCM_16': 16, 'PCM_24': 24}[info.subtype]
        base = re.sub(r'[^A-Za-z0-9_.-]', '', os.path.basename(path).replace('#', 's'))
        flac_rel = f'instruments/pcm/{s}_{base[:-4]}.flac'
        ffmpeg('-i', src, '-map_metadata', '-1', '-c:a', 'flac', '-compression_level', '8', '-bits_per_raw_sample', str(bits),
               '-sample_fmt', 's16' if bits == 16 else 's32', P(flac_rel))
        fmt = 's16le' if bits == 16 else 's24le'
        a = ffmpeg('-i', src, '-f', fmt, '-acodec', 'pcm_' + fmt, '-')
        b = ffmpeg('-i', P(flac_rel), '-f', fmt, '-acodec', 'pcm_' + fmt, '-')
        assert sha(a) == sha(b), ('FLAC がビット完全でない', iid)
        mp3_rel = f'instruments/compat/{iid}.mp3'
        ffmpeg('-i', src, '-map_metadata', '-1', '-ac', '1', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k', P(mp3_rel))
        xc, src_c = sf.read(P(mp3_rel), always_2d=True)
        hit = kind in HITS
        fb, mb = open(P(flac_rel), 'rb').read(), open(P(mp3_rel), 'rb').read()
        url = RAW[s] + COMMIT[s] + '/' + urllib.parse.quote(path)
        dur = round(len(x) / sr, 6)
        midi = r.get('midiFinal')
        rec = 'Simon Dalzell（Ivy Audio）' if kind == 'uprightPiano' else ('Sam Gossner・Simon Dalzell（VSCO-2-CE の README）' if s == 'vsco' else '個別録音者は配布資料で未確認')
        entry = {'id': iid, 'kind': kind, 'midi': midi if midi is not None else 60, 'role': ROLE[kind], 'pitched': midi is not None, 'file': f'{iid}.mp3',
                 'original': os.path.basename(path), 'url': url, 'sourceURL': REPO[s], 'license': 'CC0 1.0',
                 'licenseURL': 'https://creativecommons.org/publicdomain/zero/1.0/', 'author': 'Versilian Studios LLC / ' + ('VSCO-2-CE contributors' if s == 'vsco' else 'VCSL contributors'),
                 'recordist': rec, 'date': '未確認', 'location': '未確認', 'duration': dur, 'sha256': sha(raw), 'embeddedSha256': sha(mb), 'nameJa': NAME_JA[kind], 'added': 'v0.96',
                 'changes': '無加工（FLAC は原本 PCM とビット単位で同一）。互換版はモノラル 44.1kHz/128kbps MP3。再生時に音量をそろえ、音高のある楽器は和音の音へ速度変換。'}
        if kind == 'uprightPiano':
            entry['note'] = 'VSCO-2-CE の Upright Piano（Info.txt：Simon Dalzell / Ivy Audio が 2015-16 年に収録、Versilian Studios による再配布許諾）。全体は CC0 1.0。'
        man['instruments'][iid] = {
            'pcm': {'path': flac_rel, 'bytes': len(fb), 'sha256': sha(fb), 'format': 'flac', 'codec': f'FLAC {bits}-bit（可逆圧縮）', 'bitDepth': bits,
                    'sampleRate': sr, 'channels': x.shape[1], 'duration': dur, 'parts': [{'path': flac_rel, 'bytes': len(fb), 'sha256': sha(fb), 'frames': len(x)}],
                    'gain': level_gain(x, sr, hit), 'lossless': True, 'provenance': '原本WAV（固定コミット取得・SHA-256記録・無加工） 配信はFLAC（可逆圧縮。復号すると原本PCMとビット単位で同一）。',
                    'pcmDataSha256': sha(a)},
            'compat': {'path': mp3_rel, 'bytes': len(mb), 'sha256': sha(mb), 'format': 'mp3', 'codec': 'MP3 128kbps', 'sampleRate': src_c, 'channels': 1,
                       'gain': level_gain(xc, src_c, hit), 'lossless': False}}
        if iid in ids:
            insts[ids.index(iid)] = entry
        else:
            insts.append(entry); ids.append(iid)
        audit = [q for q in audit if not (q['kind'] == 'instrument' and q['id'] == iid)]
        audit.append(dict(kind='instrument', id=iid, name=os.path.basename(path), sourceFormat='WAV PCM', sourceRate=sr, sourceChannels=x.shape[1],
                          sourceDuration=dur, sourceBytes=len(raw), sourceSha256=sha(raw), compat=f'MP3 128k / {src_c}Hz / 1ch',
                          embeddedOriginal='v0.96 で原本 WAV を取得', embeddedOriginalBytes=0, pcmPath=f'FLAC {bits}-bit {sr}Hz {x.shape[1]}ch',
                          pcmBytes=len(fb), masterStatus='A1', note='非圧縮マスター入手済み（原本）。', license='CC0 1.0', url=url))
        print(iid, flac_rel, len(fb) // 1024, 'KB', 'midi', midi, 'gain %.2f' % man['instruments'][iid]['pcm']['gain'])
    json.dump(insts, open(P('data/instrument_samples.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(man, open(P('data/audio_manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(audit, open(P('data/source_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    old = open(P('data/source_audit.csv'), encoding='utf-8-sig').read(); cols = next(csv.reader(io.StringIO(old)))
    buf = io.StringIO(); w = csv.writer(buf, lineterminator='\r\n'); w.writerow(cols)
    for q in audit: w.writerow([q.get(c, '') for c in cols])
    open(P('data/source_audit.csv'), 'w', encoding='utf-8-sig', newline='').write(buf.getvalue())
    html = open(P('index.html'), encoding='utf-8').read()
    for i, obj in (('ae-instruments', insts), ('ae-audio-manifest', man), ('ae-source-audit', audit)):
        m = re.search(r'(<script type="application/json" id="' + i + r'">)(.*?)(</script>)', html, re.S)
        html = html[:m.start(2)] + json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + html[m.end(2):]
    open(P('index.html'), 'w', encoding='utf-8').write(html)
    cr = open(P('CREDITS.md'), encoding='utf-8').read()
    head = '\n## v0.96 で追加した生音の楽器と低音（VSCO-2-CE・VCSL、CC0 1.0）\n'
    if head in cr:
        cr = cr[:cr.index(head)]
    rows = [head, f'VS Chamber Orchestra: Community Edition (VSCO-2-CE), CC0 1.0 — {REPO["vsco"]} (commit {COMMIT["vsco"]})。録音 Sam Gossner・Simon Dalzell。'
                  f'Versilian Community Sample Library (VCSL), CC0 1.0 — {REPO["vcsl"]} (commit {COMMIT["vcsl"]})。表記は不要だが、Versilian Studios と各録音者への謝意として記載する。\n',
            '| ID | 楽器 | 原本 |', '|---|---|---|']
    for e in insts:
        if e.get('added') == 'v0.96':
            rows.append(f"| {e['id']} | {e['nameJa']} | [{e['original']}]({e['url']}) |")
    open(P('CREDITS.md'), 'w', encoding='utf-8').write(cr.rstrip('\n') + '\n' + '\n'.join(rows) + '\n')


main()
