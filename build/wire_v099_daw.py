#!/usr/bin/env python3
"""v0.99（2）：DAW（build/src_daw.js・src_daw.css）を index.html に入れる（idempotent。embed_pedals.py の後に実行）。
- 置き場所：ルーパー（/*</ae-looper>*/）の直後＝ ctx・master・setup・bufferOf・instrumentBuffer・exportGate と同じ範囲。
- 一時停止の時、DAW が鳴っている（録っている）間は、音の出口と ctx を止めない（ルーパーと同じ）。
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
JS=open(os.path.join(ROOT,'build/src_daw.js'),encoding='utf-8').read().rstrip()+'\n'
if '/*<ae-daw>*/' in h:
    a=h.index('/*<ae-daw>*/\n')+len('/*<ae-daw>*/\n');b=h.index('/*</ae-daw>*/');h=h[:a]+JS+h[b:]
else:
    mk='/*</ae-looper>*/\n';assert h.count(mk)==1;h=h.replace(mk,mk+'/*<ae-daw>*/\n'+JS+'/*</ae-daw>*/\n')
CSS=open(os.path.join(ROOT,'build/src_daw.css'),encoding='utf-8').read()
if '<style id="ae-daw-css">' in h:
    a=h.index('<style id="ae-daw-css">');b=h.index('</style>',a)+len('</style>');h=h[:a]+'<style id="ae-daw-css">'+CSS+'</style>'+h[b:]
else:h=h.replace('</head>','<style id="ae-daw-css">'+CSS+'</style>\n</head>',1)
bo="async function bufferOf(id){const u=userSounds.get(id);if(u)return u.buffer;return loadOne(id)}"
if bo in h and 'window.__bufOf=bufferOf' not in h:h=h.replace(bo,bo+"\nwindow.__bufOf=bufferOf;window.__nameOf=nameOf;",1)
o="const keepLoops=!!(window.__looper&&__looper.active());"
if o in h:h=h.replace(o,"const keepLoops=!!((window.__looper&&__looper.active())||(window.__daw&&__daw.active()));")
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'DAWW — 並べて、重ねて、曲にする':'DAWW — arrange, layer and turn it into a track','自然の録音・楽器・ルーパー・いま鳴っている音を録ったものを、トラックに並べて編集し、WAV で書き出します。':'Arrange nature recordings, instruments, looper takes and live recordings of SAE on tracks, edit them and export a WAV.',
 'DAWW を開く':'Open DAWW','プロジェクト':'Project','プロジェクトの操作':'Project actions','トランスポート':'Transport','先頭へ':'Go to start','再生':'Play','停止':'Stop','録音':'Record','ループ':'Loop','メトロノーム':'Metronome','グリッド':'Grid','オフ':'Off','1小節':'1 bar',
 '拡大・縮小':'Zoom','縮小':'Zoom out','拡大':'Zoom in','元に戻す':'Undo','やり直す':'Redo','書き出す':'Export','閉じる':'Close','音を選ぶ':'Choose sounds','自然の音':'Nature','楽器':'Instruments','ルーパー':'Looper','録音・読み込み':'Takes & imports','探す':'Search','音':'Sounds',
 '＋ 音声ファイルを読み込む':'+ Import audio files','音をタイムラインへドラッグ。スマホは音を押してから、置きたい場所を押す。':'Drag a sound onto the timeline. On a phone, tap a sound, then tap where to place it.','タイムライン':'Timeline','＋ トラック':'+ Track',
 'トラックの名前':'Track name','ミュート':'Mute','ソロ':'Solo','録音待機':'Arm for recording','トラックを消す':'Delete track','音量':'Volume','定位':'Pan','ピッチ':'Pitch','フェードイン':'Fade in','フェードアウト':'Fade out','⟲ ループ':'⟲ Loop','⇄ 逆再生':'⇄ Reverse','✂ 分割':'✂ Split','⧉ 複製':'⧉ Duplicate','削除':'Delete',
 'クリップを押すと、ここで音量・フェード・ピッチなどを変えられます。':'Select a clip to change its volume, fades, pitch and more here.','左の一覧から音をタイムラインへ。● で、いま鳴っている SAE の音を録れます。':'Bring sounds from the list onto the timeline. Press ● to record what SAE is playing now.',
 'ルーパーに録った音がここに出ます。':'Looper recordings appear here.','録音した音・読み込んだ音がここに出ます。':'Your recordings and imported audio appear here.','新しいプロジェクト':'New project','名前を変える':'Rename','複製する':'Duplicate','このプロジェクトを消す':'Delete this project'}
# v1.21 画面の文（LL('日本語','English')）も英語表示で訳されるように、ここから辞書に足す
import re
for ja,en in re.findall(r"LL\('((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)'\)",JS):
    if re.search(r'[\u3040-\u30ff\u4e00-\u9fff]',ja):E.setdefault(ja,en)
E.update({k:v for k,v in {'エフェクト':'Effects','オートメーション':'Automation','⏱ テンポに合わせる':'⏱ Warp to tempo'}.items() if k not in E})
add=[k for k in E if "'"+k.replace("'","\\'")+"':" not in seg]
q=lambda x:x.replace('\\','\\\\').replace("'","\\'")
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v0.99 DAWW\n'+','.join("'"+q(k)+"':'"+q(E[k])+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('daw ok',len(add))
