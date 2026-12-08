#!/usr/bin/env python3
"""v1.13（作業ブランチ）AXIOM LINK（映像アプリとの接続）のフックを index.html に入れる。

- 再生経路は変えない：master._limTrim（リミッター後・音量つまみの前）と各チャンネルの dry レーン出口から
  AudioWorklet へ並列に分岐するだけ。分岐の出口は Gain(0) → destination（既存の WAV 録音と同じ方式）。
- 送信機の本体 axiom-link-sender.js（AXIOM LINK リポジトリの dist）は、ボタンを押した時だけ読み込む。
- 接続先（映像アプリ）の URL とオリジンは AXIOM_VISION に固定で書く。URL のパラメーターでは変えられない
  （任意のサイトに音の情報を渡さないため）。未設定の間はボタンを出さない（公開版の見た目は変わらない）。
  localhost で開いた時だけ、開発用の受信機（http://127.0.0.1:8799）に接続できる。
- 生の音声（PCM）と、映像アプリでのリールの音声としての書き出し（audioExport）は、音声の書き出し権限（exportAllowedNow）がある時だけ許可する。特徴量は全プラン。

各置換は1回だけ一致すること（一致しなければ止まる）。
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
s = open(P, encoding='utf-8').read()


def rep(src, old, new, label):
    n = src.count(old)
    if n != 1:
        raise SystemExit(f'patch {label}: expected 1 match, got {n}')
    return src.replace(old, new)


if '<ae-axiom-link>' in s:
    print('already wired'); sys.exit(0)

# 1. ボタン（未設定の間は hidden）
s = rep(s, '<button id="tileAddUser" type="button">＋ 自分の音</button></div>',
        '<button id="tileAddUser" type="button">＋ 自分の音</button><button id="axiomVision" type="button" hidden aria-label="映像アプリ（AXIOM VISION）を開いて接続">◎ 映像</button></div>',
        'button')

# 1b. 英語表示の辞書（src_i18n の EXACT）。index.html の ae-i18n と build/src_i18n.js は一致している必要がある（test_integrate_v072）
I18N_OLD = "'自分の音':'My sounds',"
I18N_NEW = "'自分の音':'My sounds','◎ 映像':'◎ Visuals','映像アプリ（AXIOM VISION）を開いて接続':'Open and connect the visual app (AXIOM VISION)',"
s = rep(s, I18N_OLD, I18N_NEW, 'i18n')
PI = os.path.join(ROOT, 'build', 'src_i18n.js')
si = open(PI, encoding='utf-8').read()
if I18N_NEW not in si:
    open(PI, 'w', encoding='utf-8').write(rep(si, I18N_OLD, I18N_NEW, 'src_i18n'))

GLUE = r'''/*<ae-axiom-link>*/ /* v1.13 AXIOM LINK：映像アプリ（AXIOM VISION）へ音の特徴量を送る。再生の音には触れない（並列の分岐だけ）。 */
(()=>{
const DEV=location.hostname==='localhost'||location.hostname==='127.0.0.1';
// 公開版の接続先：AXIOM VISION（SAE と別オリジン。オーナー確認 2026-12-08）
const AXIOM_VISION={url:'https://sawwwvision.github.io/axiom-vision/',origins:['https://sawwwvision.github.io']};
// 開発時：AXIOM VISION のリポジトリを 127.0.0.1:8799 で配信（python3 -m http.server 8799 --bind 127.0.0.1）
const CFG=DEV?{url:'http://127.0.0.1:8799/index.html',origins:['http://127.0.0.1:8799']}:AXIOM_VISION;
const btn=document.getElementById('axiomVision');
if(!btn||!CFG.url)return;
btn.hidden=false;
let sender=null,job=null;
function load(src){return new Promise((ok,ng)=>{const e=document.createElement('script');e.src=src;e.onload=ok;e.onerror=()=>ng(Error('load '+src));document.head.appendChild(e)})}
async function ensure(){
 if(sender)return sender;
 if(!ctx)setup();
 if(ctx.state!=='running')await ctx.resume();
 if(!window.AxiomLink)await load('axiom-link-sender.js');
 const src=[{id:0xFFFF,node:master._limTrim,label:'master',position:'post-limiter, pre-volume',includesReverb:true}];
 for(const [ch,id] of [['bio',1],['field',2],['music',3],['sampler',4]]){const l=mixLanes[ch]&&mixLanes[ch].dry;if(l&&l.out)src.push({id,node:l.out,label:ch,position:'channel post-fader (dry lane)',includesReverb:false})}
 sender=await AxiomLink.AxiomLinkSender.create({ctx,sources:src,visionOrigins:CFG.origins,app:'saww-audio-ecosystem',
  getGrant:ids=>{const ok=!!(window.exportAllowedNow&&window.exportAllowedNow());return AxiomLink.makeGrant({pcm:ok,audioExport:ok,channels:ids})},
  getMetadata:()=>({masterGain:master&&master._output?master._output.gain.value:null,rightsMode:typeof RIGHTS!=='undefined'?RIGHTS.mode:null,playing:!!playing})});
 let lastPlaying=null,lastSet=new Set(),lastGain=null;
 setInterval(()=>{try{
  if(playing!==lastPlaying){lastPlaying=playing;sender.emit(playing?'transport.play':'transport.stop',{})}
  const now=new Set([...activeBio.keys(),...[...fieldVoices].map(v=>v.id)]);
  for(const id of now)if(!lastSet.has(id)){const r=recordings.find(x=>x.id===id)||{};sender.emit('source.add',{id,latin:r.latin||null,jp:r.jp||null,group:r.group||null,license:r.license||null,author:r.author||null})}
  for(const id of lastSet)if(!now.has(id))sender.emit('source.remove',{id});
  lastSet=now;const g=master._output.gain.value;if(lastGain===null||Math.abs(g-lastGain)>1e-3){lastGain=g;sender.emit('master.set',{gain:g})}
 }catch(e){}},500);
 return sender}
// 1回目の操作：映像アプリを開く（ポップアップを止められないよう、クリックの中ですぐ開く）。接続は自動。
btn.addEventListener('click',()=>{
 const w=window.open(CFG.url,'axiom-vision');
 if(!w){const m=document.getElementById('message');if(m)m.textContent=sawwL('映像アプリの窓を開けませんでした。ブラウザーのポップアップの許可を確かめてください。','Could not open the visual app window. Please allow pop-ups for this site.');return}
 job=job||ensure();job.then(s=>s.windows.add(w)).catch(e=>{job=null;const m=document.getElementById('message');if(m)m.textContent=sawwL('映像アプリとの接続を準備できませんでした（'+e.message+'）。','Could not prepare the visual app connection ('+e.message+').')});
});
window.sawwAxiomLink={get sender(){return sender},ensure,config:CFG};
})(); /*</ae-axiom-link>*/'''

# 2. 本体のスクリプト（IIFE）の中の最後に置く（ctx・master・mixLanes などは IIFE の中の変数のため）
s = rep(s, '/*</ae-media>*/\n})();\n', '/*</ae-media>*/\n' + GLUE + '\n})();\n', 'glue')
open(P, 'w', encoding='utf-8').write(s)
print('wired v1.13 axiom link')
