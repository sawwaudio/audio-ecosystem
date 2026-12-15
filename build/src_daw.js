/* v0.99 DAWW（オーナー 2026-12-03「DAWW機能を追加する。エイブルトンを超えるUIクオリティのDAWW機能」）
   ・アレンジ：トラック（最大16）× 時間（小節・拍）。クリップは自然の録音・実録音の楽器・ルーパー・録った音・読み込んだ音。
   ・クリップ：ドラッグで移動（トラックをまたぐ）・端で長さ・上の角でフェード・ループ（右へ伸ばすと繰り返す）・分割・複製・削除・音量・ピッチ（半音）・逆再生。
   ・トランスポート：再生・停止・録音（いま鳴っている SAE の音＝自然と楽器とペダル、を録る。DAWW 自身の音は入らない）・ループ範囲・メトロノーム（実録音のシロフォン）・BPM・拍子 4/4。
   ・トラック：名前・色・音量・定位・ミュート・ソロ・録音待機・メーター。
   ・保存：この端末の IndexedDB（'saww-daw'）に自動保存。プロジェクトは複数（新規・名前・複製・削除は2回押し）。元に戻す／やり直し（100手）。
   ・書き出し：WAV（24bit）＋使った録音のクレジット（.txt）。書き出しの権限（exportGate 'audio'）と、いまの商用モードで使えない録音の除外に従う。
   ・操作：スペース 再生／停止、R 録音、L ループ、Shift+L 選択区間をループ、M ミュート、S 分割、⌘D 複製、Delete、⌘Z／⇧⌘Z、+／− 拡大縮小、矢印で移動、ピンチ・⌘＋ホイールで拡大。
   ・音の通り道：DAWW → 安全のためのコンプ → master._output（リミッターの後。ルーパーと同じ）。録音は master._limTrim から（DAWW の音は入らない）。
   v1.17 DAWW と統合（オーナー 2026-12-11「SAE の DAWW と DAWW は一緒。良いところだけ強化して融合・統合」）：この DAWW が DAWW 本体。
   ・DAWW のエンジン（daww/sdk/saww-core.js、正本は sawwaudio/daww の next/src）を必要な時だけ読む：
     WAV を自前で正確に読む（ブラウザの黙った変換をしない）→ レートが違えば測った高品質変換（20 kHz まで平坦・折り返し −150 dB）し、変換したことを記録。
     「受け取り」タブ：SSA・他のアプリから届いた素材（saww material v1）を SHA-256 で確かめ、権利と出どころ付きで使う。
     書き出し：BS.1770 の音量・true peak を表示し、WAV に出どころ（sawm チャンク：使った録音の権利・処理）を付ける。
   ・/daww/ はこの DAWW を全画面で開く入口（?daw=1）。 */
(()=>{'use strict';
const $=id=>document.getElementById(id);
const E=(t,a,...k)=>{const n=document.createElement(t);if(a)for(const [x,v] of Object.entries(a)){if(v==null||v===false)continue;if(x==='class')n.className=v;else if(x==='text')n.textContent=v;else if(x.startsWith('on'))n.addEventListener(x.slice(2),v);else n.setAttribute(x,v===true?'':v)}for(const c of k)if(c!=null)n.append(c);return n};
const LL=(j,e)=>typeof L==='function'?L(j,e):j;
const LX=(j,e)=>{try{return window.__i18n&&__i18n.get()!=='ja'?e:j}catch(er){return j}};/* つないだ文（辞書で訳せない）用 */
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const COLORS=['#e8b45a','#7cc4a4','#78a8e8','#d98aa8','#b49ae6','#e8946a','#9cc46a','#6ac4d0','#e6d26a','#c4a080','#8ab0c4','#d0a0e0','#a0d0a0','#e0b0a0','#a0b8e8','#d8c0a0'];
const SNAPS=[[0,'オフ'],[4,'1小節'],[2,'1/2'],[1,'1/4'],[.5,'1/8'],[.25,'1/16']];
const MAXT=16,TRACK_H=64,RULER_H=30,HEAD_W=176,MIN_PX=6,MAX_PX=480;
// ───────── 状態 ─────────
const newId=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,7);
function blank(name){return {v:1,id:newId(),name:name||LL('新しいプロジェクト','New project'),bpm:100,sig:4,loop:{on:false,a:0,b:16},metro:false,snap:1,tracks:[0,1,2,3].map(i=>trackNew(i)),clips:[],playhead:0,pps:60,created:Date.now()}}
function trackNew(i){return {id:newId(),name:LL('トラック ','Track ')+(i+1),color:COLORS[i%COLORS.length],vol:.8,pan:0,mute:false,solo:false,arm:i===0}}
let P=blank(),sel=new Set(),hist=[],fut=[],dirty=false,saveT=0,open=false,placing=null,msgT=0;
const spb=()=>60/P.bpm,b2s=b=>b*spb(),s2b=s=>s/spb();
// ───────── 音源 ─────────
const bufs=new Map(),peaks=new Map(),jobs=new Map(),names=new Map();
const keyOf=s=>s.t+':'+s.id;
function srcName(s){const k=keyOf(s);if(names.has(k))return names.get(k);let n=s.id;
 try{if(s.t==='rec'&&window.__nameOf)n=__nameOf(s.id);else if(s.t==='notes')n=kindName(s.id)+' ♪';else if(s.t==='inst'){const m=instrumentSamples.find(x=>x.id===s.id);if(m)n=(m.nameJa||m.kind).replace('（実録音）','').replace('・実録音','')+' '+noteName(m.midi)}else if(s.t==='loop')n=LL('ルーパー ','Looper ')+s.name;else if(s.name)n=s.name}catch(e){}names.set(k,n);return n}
// ───────── v1.22 打ち込み（ピアノロール）。音符 [拍, 長さ(拍), MIDI, 強さ] を、SAE の実録音の楽器のいちばん近い音から鳴らす ─────────
const KN={harp:['ハープ','Harp'],vibes:['ヴィブラフォン','Vibraphone']};
function kindName(k){const m=instrumentSamples.find(x=>x.kind===k&&x.nameJa);return m?m.nameJa.replace('（実録音）','').replace('・実録音',''):(KN[k]?LL(KN[k][0],KN[k][1]):k)}
const kindSamples=k=>instrumentSamples.filter(x=>x.kind===k).sort((a,b)=>a.midi-b.midi),nBuf=new Map();
function nearestSample(k,midi){let best=null,d=1e9;for(const m of kindSamples(k)){const x=Math.abs(m.midi-midi);if(x<d){d=x;best=m}}return best}
function kindRange(k){const ms=kindSamples(k);if(!ms.length)return [48,72];return [Math.max(0,Math.floor(ms[0].midi)-12),Math.min(127,Math.ceil(ms[ms.length-1].midi)+12)]}
// 鳴らす：u 秒目から d 秒ぶん（途中から再生した時、鳴り始めが過ぎた音符は鳴らさない）。戻り値は止める時に使う形（playClip と同じ）
function playNotes(c,when,u,d,dest,cx){const X=cx||ctx,g=X.createGain();g.gain.value=c.gain==null?1:c.gain;g.connect(dest);const off=c.off||0,end=u+d;
 for(const n of c.notes||[]){const t0=b2s(n[0])-off;if(t0<u-1e-6||t0>=end-1e-6)continue;const midi=n[2]+(c.st||0),m=nearestSample(c.src.id,midi),b=m&&nBuf.get(m.id);if(!b)continue;
  const s=X.createBufferSource(),e=X.createGain(),at=when+(t0-u),dur=Math.max(.02,Math.min(b2s(n[1]),end-t0)),v=n[3]==null?.8:n[3];s.buffer=b;s.playbackRate.value=Math.pow(2,(midi-m.midi)/12);
  e.gain.setValueAtTime(0,at);e.gain.linearRampToValueAtTime(v,at+.004);e.gain.setValueAtTime(v,at+dur);e.gain.setTargetAtTime(0,at+dur,.06);s.connect(e);e.connect(g);s.start(at);s.stop(at+dur+.5)}
 return {src:{stop:()=>{}},g}}
function previewNote(k,midi,tr){try{ensureAudio();wake();const m=nearestSample(k,midi),b=m&&nBuf.get(m.id);if(!b)return;const s=ctx.createBufferSource(),e=ctx.createGain(),t=ctx.currentTime;s.buffer=b;s.playbackRate.value=Math.pow(2,(midi-m.midi)/12);e.gain.setValueAtTime(.8,t);e.gain.setTargetAtTime(0,t+.35,.08);s.connect(e);e.connect(tr?trackNode(tr).g:bus);s.start(t);s.stop(t+1)}catch(er){}}
const noteName=m=>['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][Math.round(m)%12]+(Math.floor(Math.round(m)/12)-1);
function srcRights(s){try{return s.t!=='rec'||typeof rightsAllowed!=='function'||rightsAllowed(s.id)}catch(e){return true}}
async function loadSrc(s){const k=keyOf(s);if(bufs.has(k))return bufs.get(k);if(jobs.has(k))return jobs.get(k);
 const job=(async()=>{if(!ctx)setup();let b=null;
  if(s.t==='rec')b=await window.__bufOf(s.id);
  else if(s.t==='inst'){const m=instrumentSamples.find(x=>x.id===s.id);if(m)b=await instrumentBuffer(m)}
  else if(s.t==='notes'){if(!ctx)setup();await Promise.all(kindSamples(s.id).map(async m=>nBuf.set(m.id,await instrumentBuffer(m))));b=ctx.createBuffer(1,ctx.sampleRate,ctx.sampleRate)}/* 打ち込み：その楽器の録音を全部読み込む（クリップ自体は無音の目印） */
  else{const a=await idb('audio','get',s.id);if(a){b=ctx.createBuffer(a.ch.length,a.ch[0].length,a.sr);a.ch.forEach((d,i)=>b.copyToChannel(d,i))}}
  if(!b)throw Error('source');bufs.set(k,b);peaks.set(k,makePeaks(b));jobs.delete(k);draw();return b})();
 jobs.set(k,job);job.catch(()=>jobs.delete(k));return job}
function makePeaks(b){const N=Math.max(1,Math.ceil(b.length/256)),mn=new Float32Array(N),mx=new Float32Array(N),chs=[...Array(b.numberOfChannels)].map((_,i)=>b.getChannelData(i));
 for(let i=0;i<N;i++){let lo=1,hi=-1;const s=i*256,e=Math.min(b.length,s+256);for(const d of chs)for(let j=s;j<e;j+=2){const v=d[j];if(v<lo)lo=v;if(v>hi)hi=v}mn[i]=lo;mx[i]=hi}return {mn,mx,sr:b.sampleRate}}
// ───────── v1.21 ワープ（音の高さを変えずに、素材のテンポをプロジェクトの BPM に合わせる）─────────
// c.warp={bpm:素材のテンポ}。素材 1 秒が タイムラインの 素材bpm/BPM 秒になる。ピッチ（st）はテンポを変えずに上げ下げ。
// 伸び縮みは WSOLA（46 ms の窓・50% 重ね・つなぎ目は波形の形が一番そろう位置を探す）で前もって計算してキャッシュする。
const clipRate=c=>c.src.t==='notes'?1:c.warp?P.bpm/c.warp.bpm:Math.pow(2,(c.st||0)/12);/* タイムライン 1 秒で素材が何秒進むか */
const warpF=c=>c.warp.bpm/P.bpm*Math.pow(2,(c.st||0)/12);/* 前計算する伸び率（再生時に st の速さで鳴らすので、その分も含める） */
const wCache=new Map(),wJobs=new Map();
async function wsola(chs,F,sr){const len=chs[0].length,N=Math.max(256,2*Math.round(sr*.023)),Hs=N/2,Ha=Hs/F,D=4,Dl=Math.round(N/4),Nd=Math.floor(N/D),Rd=Math.floor(Dl/D);
 const pad=x=>{const y=new Float32Array(len+2*N);y.set(x,0);return y},X=chs.map(pad),m=new Float32Array(len+3*N);for(const x of X)for(let i=0;i<len;i++)m[i]+=x[i];
 const md=new Float32Array(Math.ceil(m.length/D));for(let i=0;i<md.length;i++){let a=0;for(let j=0;j<D;j++)a+=m[i*D+j]||0;md[i]=a}
 const win=new Float32Array(N);for(let i=0;i<N;i++)win[i]=.5-.5*Math.cos(2*Math.PI*i/N);
 const outLen=Math.max(1,Math.round(len*F)),O=chs.map(()=>new Float32Array(outLen+N));let prev=0,t0=performance.now();
 for(let k=0;k*Hs<outLen;k++){const nom=Math.round(k*Ha);let pos=nom;
  if(k>0){const nat=prev+Hs,lo=Math.max(0,nom-Dl),hi=Math.min(len+N,nom+Dl);let best=-Infinity,bd=nom;const nd=Math.floor(nat/D);
   for(let q=Math.floor(lo/D);q<=Math.floor(hi/D);q++){let xy=0,yy=1e-12;for(let i=0;i<Nd;i++){const y=md[q+i]||0;xy+=y*(md[nd+i]||0);yy+=y*y}const sc=xy/Math.sqrt(yy);if(sc>best){best=sc;bd=q*D}}
   best=-Infinity;pos=bd;for(let q=Math.max(lo,bd-D);q<=Math.min(hi,bd+D);q++){let xy=0,yy=1e-12;for(let i=0;i<N;i+=2){const y=m[q+i];xy+=y*m[nat+i];yy+=y*y}const sc=xy/Math.sqrt(yy);if(sc>best){best=sc;pos=q}}}
  const o=k*Hs;for(let c=0;c<X.length;c++){const x=X[c],y=O[c];for(let i=0;i<N;i++)y[o+i]+=x[pos+i]*(k===0&&i<Hs?1:win[i])}prev=pos;
  if(performance.now()-t0>30){await new Promise(r=>setTimeout(r,0));t0=performance.now()}}
 return O.map(y=>y.subarray(0,outLen))}
function warpKey(c){return keyOf(c.src)+(c.rev?'~r':'')+'|'+warpF(c).toFixed(5)}
function warpGet(c){return wCache.get(warpKey(c))||null}
async function warpPrep(c){const key=warpKey(c);if(wCache.has(key))return wCache.get(key);if(wJobs.has(key))return wJobs.get(key);
 const job=(async()=>{const k=keyOf(c.src),b0=await loadSrc(c.src),b=c.rev?revBuf(k,b0):b0,F=warpF(c);let out=b;
  if(Math.abs(F-1)>1e-4){const chs=[...Array(b.numberOfChannels)].map((_,i)=>b.getChannelData(i));const o=await wsola(chs,F,b.sampleRate);out=new AudioBuffer({numberOfChannels:o.length,length:o[0].length,sampleRate:b.sampleRate});o.forEach((d,i)=>out.copyToChannel(d,i))}
  wCache.set(key,out);wJobs.delete(key);while(wCache.size>24)wCache.delete(wCache.keys().next().value);draw();return out})();
 wJobs.set(key,job);job.catch(()=>wJobs.delete(key));return job}
function warpAll(){for(const c of P.clips)if(c.warp)warpPrep(c).catch(()=>{})}
const revCache=new Map();function revBuf(k,b){if(revCache.has(k))return revCache.get(k);const r=ctx.createBuffer(b.numberOfChannels,b.length,b.sampleRate);for(let c=0;c<b.numberOfChannels;c++){const d=b.getChannelData(c).slice();d.reverse();r.copyToChannel(d,c)}revCache.set(k,r);return r}
// ───────── IndexedDB ─────────
let dbp=null;function db(){if(dbp)return dbp;dbp=new Promise((res,rej)=>{const o=indexedDB.open('saww-daw',1);o.onupgradeneeded=()=>{o.result.createObjectStore('projects');o.result.createObjectStore('audio')};o.onsuccess=()=>res(o.result);o.onerror=()=>rej(o.error)});return dbp}
async function idb(store,op,key,val){const d=await db();return new Promise((res,rej)=>{const tx=d.transaction(store,op==='get'||op==='all'?'readonly':'readwrite'),st=tx.objectStore(store);let r;
 if(op==='get')r=st.get(key);else if(op==='put')r=st.put(val,key);else if(op==='del')r=st.delete(key);else if(op==='all'){const out=[];const c=st.openCursor();c.onsuccess=()=>{const cur=c.result;if(cur){out.push(cur.value);cur.continue()}else res(out)};c.onerror=()=>rej(c.error);return}
 r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}
async function storeAudio(buf,name,prov){const id='a'+newId();const ch=[...Array(buf.numberOfChannels)].map((_,i)=>buf.getChannelData(i).slice());await idb('audio','put',id,Object.assign({sr:buf.sampleRate,ch,name},prov?{prov}:{}));bufs.set('take:'+id,buf);peaks.set('take:'+id,makePeaks(buf));return id}
function touch(push=true){if(push){hist.push(snap());if(hist.length>100)hist.shift();fut=[]}dirty=true;clearTimeout(saveT);saveT=setTimeout(save,700);updateUndo()}
const snap=()=>JSON.stringify({...P,playhead:undefined});
async function save(){if(!dirty)return;dirty=false;try{P.saved=Date.now();await idb('projects','put',P.id,JSON.parse(JSON.stringify(P)));localStorage.setItem('saww.daw.last',P.id);setStatus(LL('保存しました','Saved'))}catch(e){setStatus(LL('保存できませんでした','Could not save'))}}
function restoreEdit(snapshot){
 const b=posB();P=JSON.parse(snapshot);
 P.playhead=P.loop.on&&b>=P.loop.b?P.loop.a:b;
 after(P.playhead)
}
function undo(){if(!hist.length)return;fut.push(snap());restoreEdit(hist.pop())}
function redo(){if(!fut.length)return;hist.push(snap());restoreEdit(fut.pop())}
function after(fromB){warpAll();sel=new Set([...sel].filter(id=>P.clips.some(c=>c.id===id)));dirty=true;clearTimeout(saveT);saveT=setTimeout(save,700);updateUndo();renderAll();if(playingNow())resched(fromB)}
// ───────── 音の仕組み ─────────
let bus=null,comp=null,tn=new Map(),playingNow=()=>!!run,run=null,metroBuf=null;
function ensureAudio(){if(!ctx)setup();try{if(ctx.state!=='running')ctx.resume()}catch(e){}if(bus)return;
 comp=ctx.createDynamicsCompressor();comp.threshold.value=0;comp.knee.value=0;comp.ratio.value=20;comp.attack.value=.001;comp.release.value=.12;/* v1.16 耳を守るためだけ：0 dBFS を超えた時だけ働く（knee 0・しきい値 0 で、0 dBFS 以下には自動のメイクアップゲインも掛からない） */bus=ctx.createGain();bus.connect(comp);comp.connect(master._output)}
function wake(){try{if(ctx.state!=='running')ctx.resume()}catch(e){}const g=master._output.gain;if(g.value<.5){g.cancelScheduledValues(ctx.currentTime);g.setTargetAtTime(1,ctx.currentTime,.02)}}
// v1.20 g（入口）→ エフェクト → p（パン）→ av（音量。オートメーションもここ）→ m（ミュート・ソロ）→ a（メーター）。音量はエフェクトの後（フェーダーでエフェクトの効き方が変わらない）
function trackNode(t){let n=tn.get(t.id);if(!n){n={g:ctx.createGain(),p:ctx.createStereoPanner(),av:ctx.createGain(),m:ctx.createGain(),a:ctx.createAnalyser()};n.a.fftSize=512;n.g.connect(n.p);n.p.connect(n.av);n.av.connect(n.m);n.m.connect(n.a);n.a.connect(bus);tn.set(t.id,n)}return n}
// ───────── v1.20 オートメーション（音量・パンを時間で動かす線。点は [拍, 値]。再生も書き出しも同じ線を AudioParam に予約する）─────────
const AP={vol:{map:v=>v*v*1.25,lo:0,hi:1,ja:'音量',en:'Volume'},pan:{map:v=>v,lo:-1,hi:1,ja:'パン',en:'Pan'}};let autoTrack=null,autoParam='vol';
const autoPts=(t,k)=>t.auto&&t.auto[k]&&t.auto[k].length?t.auto[k]:null;
function autoAt(pts,b){if(b<=pts[0][0])return pts[0][1];for(let i=1;i<pts.length;i++){const q=pts[i];if(b<=q[0]){const o=pts[i-1];return q[0]>o[0]?o[1]+(q[1]-o[1])*(b-o[0])/(q[0]-o[0]):q[1]}}return pts[pts.length-1][1]}
// 拍 xa..xb の線を、時刻 ta..tb に直線でつないで予約する
// 音量は線の値の 2 乗が音の大きさ（フェーダーと同じ曲がり方）なので、傾いている所は 20 ms ごとに刻んで曲線にする
function autoSeg(prm,pts,map,ta,tb,xa,xb){prm.setValueAtTime(map(autoAt(pts,xa)),ta);const st=map===AP.pan.map?Infinity:s2b(.02),qs=pts.filter(q=>q[0]>xa&&q[0]<xb).map(q=>q[0]);qs.push(xb);let b=xa;
 for(const q of qs){if(autoAt(pts,b)!==autoAt(pts,q))while(b+st<q-1e-9){b+=st;prm.linearRampToValueAtTime(map(autoAt(pts,b)),ta+b2s(b-xa))}b=q;prm.linearRampToValueAtTime(map(autoAt(pts,q)),q>=xb?tb:ta+b2s(q-xa))}}
const autoPrm=n=>[['vol',n.av.gain],['pan',n.p.pan]];
function autoSched(ta,tb,xa,xb){for(const t of P.tracks){const n=tn.get(t.id);if(!n)continue;for(const [k,prm] of autoPrm(n)){const pts=autoPts(t,k);if(pts)autoSeg(prm,pts,AP[k].map,ta,tb,xa,xb)}}}
function autoCancel(now){for(const n of tn.values())for(const [,prm] of autoPrm(n))try{prm.cancelAndHoldAtTime?prm.cancelAndHoldAtTime(now):prm.cancelScheduledValues(now)}catch(e){}}
// 再生中に線を動かした時：先に予約した分を取り消して、いまから予約済みの所まで引き直す
function autoResync(){if(!run)return;const now=ctx.currentTime;autoCancel(now);const L0=P.loop,looping=L0.on&&L0.b>L0.a&&run.b0<L0.b;let ta=Math.max(now,run.t0);
 while(ta<run.until-1e-6){const xa=mapB(ta),segEnd=looping&&xa<L0.b?L0.b:Infinity,tb=Math.min(run.until,ta+b2s(segEnd-xa));autoSched(ta,tb,xa,xa+s2b(tb-ta));if(tb<=ta)break;ta=tb}mixUpdate()}
// ───────── v1.19 トラックのエフェクト（SAE のペダル 112 種を、トラックごとに好きな順でつなぐ）─────────
// 再生も書き出しも同じ部品（__pedals.makePedal）を同じ順でつなぐので、聴いた音がそのまま書き出される。つまみの値はプロジェクトに保存。
// 除くもの：「ループ・保持」の台（演奏中に押して使うもの）と、時計（setInterval）で動く台（オフラインの書き出しで同じ音にならない）。
const FXMAX=6,PD=()=>window.__pedals&&__pedals.makePedal?__pedals:null;let fxTrack=null,fxCat=null;
function fxDefaults(id){const d=PD().def[id],v={};for(const k of d.knobs)v[k.k]=k.def;if(d.steps)v[d.steps.k]=d.steps.def;return v}
function fxCatalog(){const pd=PD();if(!pd)return [];if(fxCat)return fxCat;const live=new Set();let oc=null;try{oc=new OfflineAudioContext(2,128,ctx?ctx.sampleRate:48000)}catch(e){}
 for(const id of pd.ids){const d=pd.def[id];if(!d||d.cat==='hold'||!['insert','blend','trails'].includes(d.mode)){live.add(id);continue}if(oc)try{const p=pd.makePedal(oc,id,fxDefaults(id));p.setOn(true);if(p.timer)live.add(id);p.stop()}catch(e){live.add(id)}}
 return fxCat=pd.ids.filter(id=>!live.has(id))}
function fxUsable(e){const pd=PD();return !!(pd&&pd.def[e.id]&&fxCatalog().includes(e.id))}
// 鳴らすもの＝使える＋オン。オフは回路から外す（本当のバイパス。書き出しも元の音のまま）
const fxLive=e=>fxUsable(e)&&e.on!==false&&PD().allowed(e.id);
// g → ペダル… → next。返り値は作ったペダル（つまみを動かす時に使う）
function fxChain(t,c,g,next){const pd=PD(),ps=[];let tail=g;for(const e of (t.fx||[])){if(!fxLive(e))continue;const p=pd.makePedal(c,e.id,Object.assign(fxDefaults(e.id),e.v||{}));tail.connect(p.input);tail=p.output;p.setOn(true);ps.push(p)}tail.connect(next);return ps}
const fxSig=t=>(t.fx||[]).filter(fxLive).map(e=>e.id).join('>');
async function fxSync(t,n){const pd=PD();if(!pd)return;const sig=fxSig(t);
 if(sig!==n.sig){n.sig=sig;if(sig)try{await pd.ready(ctx)}catch(e){}if(n.sig!==sig)return;for(const p of n.ps||[])try{p.stop();p.output.disconnect()}catch(e){}try{n.g.disconnect()}catch(e){}n.ps=fxChain(t,ctx,n.g,n.p);n.vals=JSON.stringify(t.fx||[]);return}
 const vs=JSON.stringify(t.fx||[]);if(vs===n.vals)return;n.vals=vs;const list=(t.fx||[]).filter(fxLive);list.forEach((e,i)=>{const p=n.ps[i];if(!p)return;const v=Object.assign(fxDefaults(e.id),e.v||{});for(const k in v)if(p.v[k]!==v[k])try{p.set(k,v[k])}catch(er){}})}
function mixUpdate(){if(!bus)return;const solo=P.tracks.some(t=>t.solo);for(const t of P.tracks){const n=trackNode(t),on=!t.mute&&(!solo||t.solo);fxSync(t,n);const T=ctx.currentTime,pv=autoPts(t,'vol'),pp=autoPts(t,'pan');n.m.gain.setTargetAtTime(on?1:0,T,.02);
  if(!(run&&pv))n.av.gain.setTargetAtTime(AP.vol.map(pv?autoAt(pv,P.playhead):t.vol),T,.02);if(!(run&&pp))n.p.pan.setTargetAtTime(pp?autoAt(pp,P.playhead):t.pan,T,.02)}}
const clipEndB=c=>c.start+s2b(c.len);
// Loop the arrangement interval, independent of each clip's own sample-repeat flag.
let multiPick=false;
function selectedRange(cs){
 let a=Infinity,b=0;for(const c of cs){a=Math.min(a,c.start);b=Math.max(b,clipEndB(c))}
 return {a,b}
}
function sameRange({a,b}){return P.loop.on&&Math.abs(P.loop.a-a)<1e-7&&Math.abs(P.loop.b-b)<1e-7}
function loopStamp(b){
 const n=Math.round(b2s(b)*100);
 return Math.floor(n/6000)+':'+String(Math.floor(n/100)%60).padStart(2,'0')+'.'+String(n%100).padStart(2,'0')
}
function loopLabel({a,b}){return loopStamp(a)+' – '+loopStamp(b)}
function changeLoop(range,play=false){
 // Read the running position BEFORE changing the mapping. Disabling a loop after
 // several passes must continue from the audible position, not the elapsed time.
 const b=posB(),position=play||(range.on&&b>=range.b)?range.a:b;
 touch();P.loop=range;P.playhead=position;after(position);
 if(play){if(!run)start();scrollToPlayhead(false)}
}
function toggleLoop(){changeLoop({...P.loop,on:!P.loop.on})}
function loopSelection(){
 if(sessOn||rec||!sel.size)return;
 const range=selectedRange(P.clips.filter(c=>sel.has(c.id)));
 if(!Number.isFinite(range.a)||!Number.isFinite(range.b)||range.b<=range.a)return;
 const focused=document.activeElement===$('dawLoopSelection');
 multiPick=false;
 if(sameRange(range))toggleLoop();
 else changeLoop({...range,on:true},true);
 if(focused)$('dawLoopSelection')?.focus({preventScroll:true})
}
function seekBeat(b){P.playhead=Math.max(0,b);if(run)resched(P.playhead);draw()}
function songEndB(){let e=0;for(const c of P.clips)e=Math.max(e,clipEndB(c));return e}
// 1つのクリップを、タイムラインの u 秒目から d 秒ぶん、ctx の時刻 when に鳴らす
function playClip(c,when,u,d,dest,cx){const s=c.src,k=keyOf(s),b0=bufs.get(k);if(!b0||d<=0.005)return null;if(!srcRights(s))return null;if(s.t==='notes')return playNotes(c,when,u,d,dest,cx);const X=cx||ctx;
 let b=c.rev?(cx?revOff(b0):revBuf(k,b0)):b0;const r=Math.pow(2,(c.st||0)/12),F=c.warp?warpF(c):1;if(c.warp){b=warpGet(c);if(!b)return null}const src=X.createBufferSource(),g=X.createGain();src.buffer=b;src.playbackRate.value=r;
 const sd=b.duration,off=clamp((c.off||0)*F,0,sd-.01);const gain=c.gain==null?1:c.gain;
 if(c.loop){src.loop=true;src.loopStart=off;src.loopEnd=sd;const span=sd-off;src.start(when,off+((u*r)%span),undefined);src.stop(when+d)}
 else{const avail=(sd-off)/r-u;if(avail<=0)return null;d=Math.min(d,avail);src.start(when,off+u*r,d*r)}
 const fi=Math.min(c.fi||.005,c.len/2),fo=Math.min(c.fo||.005,c.len/2),G0=g.gain;G0.setValueAtTime(0,when);
 const env=x=>gain*Math.min(1,x<fi?x/fi:1,(c.len-x)<fo?(c.len-x)/fo:1);
 G0.linearRampToValueAtTime(env(u+.004),when+.004);if(u<fi)G0.linearRampToValueAtTime(env(fi),when+(fi-u));const foS=c.len-fo;if(u+d>foS){const a=Math.max(u,foS);G0.setValueAtTime(env(a),when+(a-u));G0.linearRampToValueAtTime(0,when+d)}else G0.setValueAtTime(env(u+d-.004),when+d-.004),G0.linearRampToValueAtTime(0,when+d);
 src.connect(g);g.connect(dest);return {src,g}}
function revOff(b){const r=new AudioBuffer({numberOfChannels:b.numberOfChannels,length:b.length,sampleRate:b.sampleRate});for(let c=0;c<b.numberOfChannels;c++){const d=b.getChannelData(c).slice();d.reverse();r.copyToChannel(d,c)}return r}
// 先読みの予約：25ms ごとに 0.3 秒先まで。ループの境目では、次の周回として予約する
function start(fromB){sHalt();ensureAudio();wake();mixUpdate();for(const c of P.clips)loadSrc(c.src).catch(()=>{});
 const t0=ctx.currentTime+.08;run={t0,b0:fromB==null?P.playhead:fromB,done:new Set(),live:[],until:t0,timer:0,iter:0};tick();run.timer=setInterval(tick,25);draw();transportUI()}
function stop(){if(!run)return;clearInterval(run.timer);const t=ctx.currentTime;for(const v of run.live){try{v.g.gain.cancelScheduledValues(t);v.g.gain.setTargetAtTime(0,t,.012);v.src.stop(t+.08)}catch(e){}}P.playhead=posB();run=null;autoCancel(t);mixUpdate();if(rec)recStop();transportUI();draw()}
function resched(b=posB()){if(!run)return;const t=ctx.currentTime;for(const v of run.live){try{v.g.gain.cancelScheduledValues(t);v.g.gain.setTargetAtTime(0,t,.01);v.src.stop(t+.06)}catch(e){}}autoCancel(t);run.live=[];run.done.clear();run.t0=t+.05;run.b0=b;run.until=run.t0;run.iter=0;mixUpdate()}
function mapB(t){if(!run)return P.playhead;let b=run.b0+s2b(t-run.t0);const L0=P.loop;
 // Rounding at fractional clip ends can otherwise leave tick() on the same boundary.
 if(L0.on&&L0.b>L0.a&&run.b0<L0.b&&b>=L0.b-1e-8){
  const span=L0.b-L0.a,rem=(b-L0.b)%span;b=L0.a+(rem<1e-8||span-rem<1e-8?0:rem)
 }
 return b}
const posB=()=>run?mapB(Math.max(run.t0,ctx.currentTime)):P.playhead;
function tick(){if(!run)return;const now=ctx.currentTime,hor=now+.3;if(run.until>=hor)return;const L0=P.loop,looping=L0.on&&L0.b>L0.a&&run.b0<L0.b;
 let ta=run.until;while(ta<hor-1e-6){const xa=mapB(ta),segEnd=looping&&xa<L0.b?L0.b:Infinity,reach=ta+b2s(segEnd-xa),tb=Math.min(hor,reach),xb=xa+s2b(tb-ta),iter=run.iter;
  for(const c of P.clips){const tr=P.tracks.find(t=>t.id===c.tr);if(!tr)continue;const cs=c.start,ce=clipEndB(c);if(ce<=xa||cs>=xb)continue;const key=c.id+'#'+iter;if(run.done.has(key))continue;
   if(!bufs.has(keyOf(c.src))){loadSrc(c.src).catch(()=>{});continue}if(c.warp&&!warpGet(c)){warpPrep(c).catch(()=>{});continue}run.done.add(key);const from=Math.max(cs,xa),to=Math.min(ce,segEnd),when=ta+b2s(from-xa);
   const v=playClip(c,when,b2s(from-cs),b2s(to-from),trackNode(tr).g);if(v)run.live.push(v)}
  if(P.metro){for(let bt=Math.ceil(xa-1e-9);bt<xb-1e-9;bt++)metroClick(ta+b2s(bt-xa),bt%P.sig===0)}
  autoSched(ta,tb,xa,xb);if(segEnd!==Infinity&&reach<=hor+1e-9){run.iter++;run.done.clear()}ta=tb}
 run.until=hor;if(run.live.length>400)run.live.splice(0,run.live.length-400)}
async function metroLoad(){if(metroBuf)return;try{const m=instrumentSamples.filter(x=>x.kind==='xylophone').sort((a,b)=>b.midi-a.midi)[0]||instrumentSamples.find(x=>x.kind==='glockenspiel');if(m)metroBuf=await instrumentBuffer(m)}catch(e){}}
function metroClick(when,down){if(!metroBuf){metroLoad();return}const s=ctx.createBufferSource(),g=ctx.createGain();s.buffer=metroBuf;s.playbackRate.value=down?1:.75;g.gain.setValueAtTime(down?.32:.2,when);g.gain.setTargetAtTime(0,when+.05,.03);s.connect(g);g.connect(bus);s.start(when,0,.25)}
// ───────── 録音（いま鳴っている SAE の音を録る） ─────────
let rec=null,cap=null;
async function recStart(){ensureAudio();await window.__pedals.ready(ctx);const tr=P.tracks.find(t=>t.arm);if(!tr){setStatus(LL('録音するトラックの ● を押してください','Arm a track (●) to record'));return}
 if(!cap){cap=new AudioWorkletNode(ctx,'saww-cap',{numberOfInputs:1,numberOfOutputs:1,outputChannelCount:[2]});const mute=ctx.createGain();mute.gain.value=0;master._limTrim.connect(cap);cap.connect(mute);mute.connect(ctx.destination);cap.port.onmessage=e=>{const d=e.data||{};if(d.l&&rec)rec.parts.push(d);if(d.done&&rec&&rec.wait){const w=rec.wait;rec.wait=null;w()}}}
 if(!run)start();rec={tr:tr.id,b:posB(),parts:[],wait:null,t:ctx.currentTime};cap.port.postMessage({on:true});transportUI();setStatus(LL('録音中…（いま鳴っている自然と楽器の音を録っています）','Recording… (capturing what SAE is playing now)'))}
async function recStop(){if(!rec)return;const r=rec;await new Promise(res=>{r.wait=res;cap.port.postMessage({on:false});setTimeout(res,600)});rec=null;
 const n=r.parts.reduce((a,p)=>a+p.l.length,0);if(n<ctx.sampleRate*.1){setStatus(LL('録音が短すぎました','Recording was too short'));transportUI();return}
 const b=ctx.createBuffer(2,n,ctx.sampleRate);let o=0;const L0=b.getChannelData(0),R0=b.getChannelData(1);for(const p of r.parts){L0.set(p.l,o);R0.set(p.r||p.l,o);o+=p.l.length}
 const name=LL('録音 ','Take ')+new Date().toLocaleTimeString().slice(0,5);const id=await storeAudio(b,name);names.set('take:'+id,name);
 const c={id:newId(),tr:r.tr,start:r.b,src:{t:'take',id,name},off:0,len:b.duration,gain:1,fi:.01,fo:.02,loop:false,rev:false,st:0};touch();P.clips.push(c);sel=new Set([c.id]);after();setStatus(LL('録音をクリップにしました','Recording added as a clip'))}
// ───────── 書き出し ─────────
async function exportMix(){const say=m=>setStatus(m);if(!P.clips.length){say(LL('クリップがありません','No clips'));return}
 if(typeof exportGate==='function'&&!(await exportGate('audio',say)))return;
 const L0=P.loop,useLoop=L0.on&&L0.b>L0.a,a=useLoop?L0.a:0,bEnd=useLoop?L0.b:songEndB();const sec=b2s(bEnd-a)+(useLoop?0:1.5),anyFx=P.tracks.some(t=>(t.fx||[]).some(fxLive)),pre=anyFx?.25:0;/* v1.19 エフェクトがある時は 0.25 秒前から回して、つまみの立ち上がりを書き出しに入れない */if(sec<.2){say(LL('書き出す範囲がありません','Nothing to export'));return}
 say(LL('書き出しています…','Rendering…'));const sr=ctx&&ctx.sampleRate||48000;/* v1.16 いま聴いているのと同じレートで書き出す（48 kHz 固定の再変換をしない） */await Promise.all(P.clips.map(c=>loadSrc(c.src).catch(()=>{})));await Promise.all(P.clips.filter(c=>c.warp).map(c=>warpPrep(c).catch(()=>{})));
 const oc=new OfflineAudioContext(2,Math.ceil((sec+pre)*sr),sr),ob=oc.createGain();ob.connect(oc.destination);if(anyFx)try{await PD().ready(oc)}catch(e){}/* v1.16 書き出しにはコンプを入れない（画面に出ない処理をしない） */
 const solo=P.tracks.some(t=>t.solo),skipped=new Set(),used=new Map();
 for(const t of P.tracks){const on=!t.mute&&(!solo||t.solo);if(!on)continue;const g=oc.createGain(),pn=oc.createStereoPanner(),av=oc.createGain(),pv=autoPts(t,'vol'),pp=autoPts(t,'pan'),T1=pre+b2s(bEnd-a);av.gain.value=AP.vol.map(pv?autoAt(pv,a):t.vol);pn.pan.value=pp?autoAt(pp,a):t.pan;
  if(pv)autoSeg(av.gain,pv,AP.vol.map,pre,T1,a,bEnd);if(pp)autoSeg(pn.pan,pp,AP.pan.map,pre,T1,a,bEnd);fxChain(t,oc,g,pn);pn.connect(av);av.connect(ob);
  for(const c of P.clips.filter(c=>c.tr===t.id)){if(!srcRights(c.src)){skipped.add(srcName(c.src));continue}const cs=c.start,ce=clipEndB(c);if(ce<=a||cs>=bEnd)continue;const from=Math.max(cs,a),to=Math.min(ce,bEnd);
   if(playClip(c,pre+b2s(from-a),b2s(from-cs),b2s(to-from),g,oc)&&c.src.t==='rec')used.set(c.src.id,true)}}
 let out=await oc.startRendering();if(pre){const k=Math.round(pre*sr),o2=new AudioBuffer({numberOfChannels:2,length:out.length-k,sampleRate:sr});for(let ch=0;ch<2;ch++)o2.copyToChannel(out.getChannelData(ch).subarray(k),ch);out=o2}
 /* v1.23 音量の目標（LUFS）：測って、全体の音量を 1 つの値だけ動かす。リミッター・コンプは使わない。ピークが −1 dBTP を超える時は、超えない所で止めて正直に伝える */
 let ltNote='',ltProc=null;if(P.lt!=null){try{const C=await loadCore(),chs=[...Array(out.numberOfChannels)].map((_,i)=>out.getChannelData(i)),m0=C.createMeter(out.sampleRate,out.numberOfChannels);m0.push(chs,out.length);const r0=m0.finish();
  if(isFinite(r0.integrated)){const want=P.lt-r0.integrated,room=LT_CEIL-r0.truePeakDb,gdb=Math.min(want,room),g=Math.pow(10,gdb/20);for(const d of chs)for(let i=0;i<d.length;i++)d[i]*=g;
   ltProc={op:'gain',db:+gdb.toFixed(2),reason:'loudness-target',targetLufs:P.lt,ceilingDbtp:LT_CEIL,measuredLufs:+r0.integrated.toFixed(2)};
   ltNote=gdb<want-.05?LL('目標 '+P.lt+' LUFS には届きません（ピークを '+LT_CEIL+' dBTP 以下に保つため。リミッターは使っていません）','Short of '+P.lt+' LUFS (kept true peak at or below '+LT_CEIL+' dBTP; no limiter used)'):LL('目標 '+P.lt+' LUFS に合わせました','Matched '+P.lt+' LUFS')}
  else ltNote=LL('音が小さすぎて音量を測れません（そのまま書き出しました）','Too quiet to measure (exported as is)')}catch(e){ltNote=LL('音量を測れなかったので、そのまま書き出しました','Could not measure loudness; exported as is')}}
 let peak=0;for(let c=0;c<out.numberOfChannels;c++){const d=out.getChannelData(c);for(let i=0;i<d.length;i++){const x=d[i]<0?-d[i]:d[i];if(x>peak)peak=x}}const over=peak>=1;const wav=over?wavFloat(out):wav24(out);const dt=new Date(),pad=n=>String(n).padStart(2,'0'),base='saww_daw_'+dt.getFullYear()+pad(dt.getMonth()+1)+pad(dt.getDate())+'_'+pad(dt.getHours())+pad(dt.getMinutes());let blob=new Blob([wav],{type:'audio/wav'}),lufs='';
 /* v1.17 DAWW のエンジンで BS.1770 の音量・true peak を測り、WAV に出どころ（sawm）を付ける。エンジンが読めない時は付けずに書き出す */
 try{const C=await loadCore();const m=C.createMeter(out.sampleRate,out.numberOfChannels);m.push([...Array(out.numberOfChannels)].map((_,i)=>out.getChannelData(i)),out.length);const r=m.finish();
  lufs=(isFinite(r.integrated)?r.integrated.toFixed(1)+' LUFS':'— LUFS')+' · TP '+r.truePeakDb.toFixed(1)+' dBTP';
  blob=await C.packMaterial(blob,await provenanceFor(out,{used,skipped,useLoop,peak,ltProc}))}catch(e){}if(ltNote)lufs=(lufs?lufs+' · ':'')+ltNote;
 dl(blob,base+'.wav');
 const lines=['saww audio ecosystem — '+P.name,'','使った録音 / Recordings used:'];for(const id of used.keys()){try{const r=recordings.find(x=>x.id===id);if(r){lines.push('- '+(r.title||r.jp)+' — '+r.author+' — '+r.license+' — '+r.url);if(typeof provenanceLines==='function')lines.push(...provenanceLines(r,'  '))}}catch(e){}}
 if(used.size&&typeof PROVENANCE_HEAD!=='undefined')lines.push('',...PROVENANCE_HEAD);
 const insts=new Set(P.clips.filter(c=>c.src.t==='inst'||c.src.t==='notes').map(c=>(c.src.t==='notes'?kindSamples(c.src.id)[0]:instrumentSamples.find(x=>x.id===c.src.id)||{})).map(m=>m&&m.sourceURL).filter(Boolean));if(insts.size)lines.push('','楽器 / Instruments (CC0 1.0): '+[...insts].join(' · '));
 if(used.size||insts.size)dl(new Blob([lines.join('\n')+'\n'],{type:'text/plain'}),base+'_credits.txt');
 say((lufs?lufs+' · ':'')+(skipped.size?LL('書き出しました（いまの商用モードで使えない録音を除きました：','Exported (excluded recordings not allowed in the current commercial mode: ')+[...skipped].join('、')+'）':LL('書き出しました','Exported'))+(over?LL('。音が 0 dBFS を超えたので（最大 +'+(20*Math.log10(peak)).toFixed(1)+' dB）、切れないように 32-bit float の WAV にしました。24-bit にするには、トラックの音量を下げてください','. Peaks went above 0 dBFS (max +'+(20*Math.log10(peak)).toFixed(1)+' dB), so the WAV is 32-bit float to avoid clipping. Lower track volumes for 24-bit'):''))}
// v1.17 DAWW のエンジン（saww-core.js）。読めない時（古いブラウザ・オフラインで未保存）は、これまでどおりブラウザの復号に戻る
let coreP=null;function loadCore(){if(window.sawwCore)return Promise.resolve(window.sawwCore);return coreP||(coreP=new Promise((ok,ng)=>{const s=document.createElement('script');s.src=(window.SAWW_DAWW_BASE||'daww/')+'sdk/saww-core.js';s.onload=()=>window.sawwCore?ok(window.sawwCore):ng(Error('core'));s.onerror=()=>{coreP=null;ng(Error('core'))};document.head.appendChild(s)}))}
const pct=(name,f)=>{setStatus(name+LL('：変換中 ',': converting ')+Math.round(f*100)+'%');return new Promise(r=>setTimeout(r))};
// 読み込み：WAV は自前で1サンプルずつ読む。レートが違えば測った変換をして、その事実を記録する。WAV 以外はブラウザが復号（変換の質は測れないので、そう記録する）
async function importBlob(blob,name){ensureAudio();const to=ctx.sampleRate,prov={};let C=null,meta=null,b=null;try{C=await loadCore()}catch(e){}
 if(C){try{meta=await C.inspectWav(blob)}catch(e){meta=null}}
 if(meta){if(meta.frames/meta.rate>600)throw Error('long');
  let mat=null;try{mat=await C.openMaterial(blob)}catch(e){}if(mat){prov.sha256=mat.audioSha256;if(mat.tagged)prov.material={from:mat.manifest&&mat.manifest.from,verified:!!mat.verified,sources:mat.manifest?mat.manifest.sources:[],processing:mat.manifest?mat.manifest.processing:[]}}
  prov.src={rate:meta.rate,bits:meta.bits,format:meta.format,channels:meta.channels};
  let ch=[...Array(meta.channels)].map(()=>new Float64Array(meta.frames));for await(const x of C.readFrames(blob,meta))for(let c=0;c<meta.channels;c++)ch[c].set(x.channels[c],x.start);
  if(meta.rate!==to){const r=await C.resamplePlanar(ch,meta.rate,to,{yieldFn:f=>pct(name,f)});ch=r.channels;prov.converted=C.resampleRecord(r.spec,prov.sha256||null)}
  b=ctx.createBuffer(ch.length,Math.max(1,ch[0].length),to);ch.forEach((d,i)=>b.copyToChannel(Float32Array.from(d),i))}
 else{b=await ctx.decodeAudioData(await blob.arrayBuffer());if(b.duration>600)throw Error('long');prov.decoded='browser'}
 const id=await storeAudio(b,name,prov);names.set('take:'+id,name);return {id,prov}}
function provText(p){if(!p)return '';const o=[];if(p.material)o.push((p.material.from&&p.material.from.app||'?')+(p.material.verified?' ✓':' ✕'));if(p.converted)o.push(p.converted.from/1000+'→'+p.converted.to/1000+' kHz');else if(p.decoded)o.push(LX('ブラウザ復号','browser-decoded'));else if(p.src)o.push(LX('無変換','bit-exact'));return o.join(' · ')}
// 受け取り：同じサイトの IndexedDB 'saww-materials'（SSA・他のアプリの「DAWW へ送る」）。検証の結果はおぼえておく
let inboxCache=[];const inboxCheck=new Map(),inboxTake=new Map();let inboxSub=null;
async function refreshInbox(){try{const C=await loadCore();if(!inboxSub)inboxSub=C.onMaterial(()=>refreshInbox());const all=await C.listMaterials();inboxCache=all;
  for(const m of all)if(!inboxCheck.has(m.id)){inboxCheck.set(m.id,null);C.openMaterial(m.blob).then(r=>{inboxCheck.set(m.id,r);if(browserTab==='in')renderBrowser()}).catch(()=>inboxCheck.set(m.id,{verified:false,tagged:false}))}}catch(e){inboxCache=[]}if(browserTab==='in')renderBrowser()}
function inboxSub2(m){const r=inboxCheck.get(m.id);const app=m.from||'?';if(!r)return app+' · '+LL('確認中…','checking…');if(!r.tagged)return app+' · '+LL('タグなし WAV','untagged WAV');
 const rt=r.rights||{};return app+' · '+(r.verified?LL('検証済み・無劣化','verified, lossless'):LL('検証失敗','verification failed'))+(rt.commercial===false?LL(' · 商用不可',' · non-commercial'):'')+(rt.shareAlike?' · SA':'')}
async function takeFromInbox(id){if(inboxTake.has(id))return inboxTake.get(id);const C=await loadCore();const m=await C.getMaterial(id);if(!m)throw Error('gone');const r=await importBlob(m.blob,(m.name||'material').replace(/\.[^.]+$/,''));inboxTake.set(id,r.id);refreshMine();return r.id}
// 書き出しの出どころ（sawm）：使った録音・楽器・受け取った素材の権利と、mix の処理。受け取った素材の出どころは引き継ぐ
async function provenanceFor(out,{used,skipped,useLoop,peak,ltProc}){const sources=[];
 for(const id of used.keys()){const r=recordings.find(x=>x.id===id);if(r)sources.push({id:'sae:rec:'+id,title:r.title||r.jp||id,author:r.author,license:r.license||'unknown',url:r.url})}
 for(const c of P.clips){if(c.src.t==='notes'){const m=kindSamples(c.src.id)[0];if(m&&!sources.some(x=>x.id==='sae:notes:'+c.src.id))sources.push({id:'sae:notes:'+c.src.id,title:srcName(c.src),license:m.license||'CC0 1.0',url:m.sourceURL})}if(c.src.t==='inst'){const m=instrumentSamples.find(x=>x.id===c.src.id);if(m&&!sources.some(x=>x.id==='sae:inst:'+m.id))sources.push({id:'sae:inst:'+m.id,title:srcName(c.src),license:m.license||'CC0 1.0',url:m.sourceURL})}
  else if(c.src.t==='take'){const t=mineCache.find(x=>x.id===c.src.id);const ms=t&&t.prov&&t.prov.material&&t.prov.material.sources;if(ms)for(const x of ms)if(!sources.some(y=>y.id===x.id))sources.push(x)}}
 const solo=P.tracks.some(t=>t.solo);
 return {schema:'saww.material/1',id:'daww-'+Date.now().toString(36),from:{app:'DAWW',project:P.name||''},sources,
  processing:[{op:'mix',tracks:P.tracks.filter(t=>!t.mute&&(!solo||t.solo)).length,clips:P.clips.length,excluded:[...skipped],peakDb:+(20*Math.log10(Math.max(peak,1e-9))).toFixed(2)}].concat(ltProc?[ltProc]:[]),
  music:Object.assign({bpm:P.bpm},useLoop?{loop:{start:0,end:out.length}}:{})}}
function wav24(b){const ch=b.numberOfChannels,n=b.length,sr=b.sampleRate,bps=3,buf=new ArrayBuffer(44+n*ch*bps+(n*ch*bps&1)),v=new DataView(buf);const w=(o,s)=>{for(let i=0;i<s.length;i++)v.setUint8(o+i,s.charCodeAt(i))};
 w(0,'RIFF');v.setUint32(4,36+n*ch*bps+(n*ch*bps&1),true);w(8,'WAVE');w(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,ch,true);v.setUint32(24,sr,true);v.setUint32(28,sr*ch*bps,true);v.setUint16(32,ch*bps,true);v.setUint16(34,24,true);w(36,'data');v.setUint32(40,n*ch*bps,true);
 /* v1.16 24-bit 化は TPDF ディザー（±1 LSB）。フルスケールは 2^23。範囲外は黙って切らずに端の値（書き出し側が 0 dBFS 以上を float に回す） */
 const d=[...Array(ch)].map((_,i)=>b.getChannelData(i));let o=44;for(let i=0;i<n;i++)for(let c=0;c<ch;c++){let s=Math.round(d[c][i]*8388608+Math.random()-Math.random());if(s>8388607)s=8388607;else if(s<-8388608)s=-8388608;if(s<0)s+=16777216;v.setUint8(o,s&255);v.setUint8(o+1,(s>>8)&255);v.setUint8(o+2,(s>>16)&255);o+=3}return buf}
function wavFloat(b){const ch=b.numberOfChannels,n=b.length,sr=b.sampleRate,buf=new ArrayBuffer(58+n*ch*4),v=new DataView(buf);const w=(o,s)=>{for(let i=0;i<s.length;i++)v.setUint8(o+i,s.charCodeAt(i))};
 w(0,'RIFF');v.setUint32(4,50+n*ch*4,true);w(8,'WAVE');w(12,'fmt ');v.setUint32(16,18,true);v.setUint16(20,3,true);v.setUint16(22,ch,true);v.setUint32(24,sr,true);v.setUint32(28,sr*ch*4,true);v.setUint16(32,ch*4,true);v.setUint16(34,32,true);v.setUint16(36,0,true);w(38,'fact');v.setUint32(42,4,true);v.setUint32(46,n,true);w(50,'data');v.setUint32(54,n*ch*4,true);
 const d=[...Array(ch)].map((_,i)=>b.getChannelData(i));let o=58;for(let i=0;i<n;i++)for(let c=0;c<ch;c++){v.setFloat32(o,d[c][i],true);o+=4}return buf}
function dl(blob,name){const a=E('a',{href:URL.createObjectURL(blob),download:name});document.body.append(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},4000)}
// ───────── 画面 ─────────
let root=null,cv=null,cx2=null,heads=null,scrollX=0,scrollY=0,W=0,H=0,dpr=1,drag=null,rafId=0;
const pps=()=>P.pps||60; // 1秒あたりの画素
const xOfB=b=>b2s(b)*pps()-scrollX,bOfX=x=>s2b((x+scrollX)/pps());
const snapB=b=>{const s=P.snap;return s?Math.round(b/s)*s:b};
function build(){if(root)return;
 root=E('div',{id:'daw',class:'daw',role:'dialog','aria-modal':'true','aria-label':'DAWW',hidden:true});
 const top=E('div',{class:'dawTop'});
 const proj=E('div',{class:'dawProj'},E('select',{id:'dawProjSel','aria-label':'プロジェクト',onchange:e=>openProject(e.target.value)}),E('button',{type:'button',class:'dawBtn',id:'dawProjMenu','aria-haspopup':'true',text:'⋯','aria-label':'プロジェクトの操作',onclick:projMenu}));
 const tp=E('div',{class:'dawTransport',role:'group','aria-label':'トランスポート'},
  E('button',{type:'button',class:'dawBtn',id:'dawHome','aria-label':'先頭へ',text:'⏮',onclick:()=>{const was=!!run;stop();P.playhead=P.loop.on?P.loop.a:0;scrollToPlayhead(true);if(was)start();draw()}}),
  E('button',{type:'button',class:'dawBtn dawPlay',id:'dawPlay','aria-label':'再生',text:'▶',onclick:()=>run?stop():start()}),
  E('button',{type:'button',class:'dawBtn dawRec',id:'dawRec','aria-label':'録音',text:'●',onclick:()=>rec?recStop():recStart()}),
  E('button',{type:'button',class:'dawBtn',id:'dawLoop','aria-label':'ループ','aria-pressed':'false',text:'⟲',onclick:toggleLoop}),
  E('button',{type:'button',class:'dawBtn',id:'dawMetro','aria-label':'メトロノーム','aria-pressed':'false',text:'♩',onclick:()=>{P.metro=!P.metro;if(P.metro)metroLoad();transportUI();touch(false)}}));
 const pos=E('div',{class:'dawPos'},E('output',{id:'dawPosBar','data-i18n-skip':true,text:'1.1.1'}),E('output',{id:'dawPosTime','data-i18n-skip':true,text:'0:00.0'}));
 const bpm=E('label',{class:'dawBpm'},E('input',{id:'dawBpm',type:'number',min:'30',max:'240',step:'0.5','aria-label':'BPM',onchange:e=>{const v=clamp(Number(e.target.value)||100,30,240);touch();for(const c of P.clips)if(c.warp||c.src.t==='notes'){c.len*=P.bpm/v;if(c.src.t==='notes')c.off=(c.off||0)*P.bpm/v}/* 打ち込みも拍のまま *//* v1.21 ワープしたクリップは拍の長さのまま */P.bpm=v;after();e.target.value=v}}),E('span',{class:'micro',text:'BPM'}));
 const snapSel=E('select',{id:'dawSnap','aria-label':'グリッド',onchange:e=>{P.snap=Number(e.target.value);touch(false);draw()}});for(const [v,t] of SNAPS)snapSel.append(E('option',{value:String(v),text:t}));
 const zoom=E('div',{class:'dawZoom',role:'group','aria-label':'拡大・縮小'},E('button',{type:'button',class:'dawBtn',text:'−','aria-label':'縮小',onclick:()=>zoomBy(1/1.4)}),E('button',{type:'button',class:'dawBtn',text:'＋','aria-label':'拡大',onclick:()=>zoomBy(1.4)}));
 const ur=E('div',{class:'dawUndo',role:'group'},E('button',{type:'button',class:'dawBtn',id:'dawUndo',text:'↶','aria-label':'元に戻す',onclick:undo}),E('button',{type:'button',class:'dawBtn',id:'dawRedo',text:'↷','aria-label':'やり直す',onclick:redo}));
 const right=E('div',{class:'dawRight'},E('button',{type:'button',class:'dawBtn',id:'dawSessBtn','aria-label':LL('セッションビュー','Session view'),'aria-pressed':'false',text:'▦',title:LL('セッションビュー（マスを押して鳴らす）','Session view (tap slots to play)'),onclick:()=>sessToggle()}),E('button',{type:'button',class:'dawBtn dawWide',id:'dawExport','aria-label':'書き出す',onclick:exportMix},'⬇',E('span',{class:'dawExpTxt',text:'書き出す'})),E('button',{type:'button',class:'dawBtn',id:'dawClose','aria-label':'閉じる',text:'×',onclick:close}));
 top.append(proj,tp,pos,bpm,E('label',{class:'dawSnapL'},E('span',{class:'micro',text:'グリッド'}),snapSel),zoom,ur,right);
 // ブラウザー
 const br=E('aside',{class:'dawBrowser',id:'dawBrowser','aria-label':'音を選ぶ'});
 const tabs=E('div',{class:'dawTabs',role:'tablist'});const list=E('div',{class:'dawList',id:'dawList',role:'listbox','aria-label':'音'});
 for(const [k,t] of [['rec','自然の音'],['inst','楽器'],['pad','サンプラー'],['loop','ルーパー'],['ssa','SSA'],['mine','録音・読み込み'],['in','受け取り']])tabs.append(E('button',{type:'button',role:'tab','data-tab':k,text:t,onclick:()=>{browserTab=k;if(k==='in')refreshInbox();if(k==='ssa'||k==='loop')refreshShelves();renderBrowser()}}));
 const q=E('input',{type:'search',id:'dawSearch',class:'dawSearch',placeholder:'探す',oninput:()=>renderBrowser(),'aria-label':'探す'});
 const imp=E('label',{class:'dawImport'},E('input',{type:'file',accept:'audio/*',multiple:true,hidden:true,onchange:e=>importFiles(e.target.files)}),E('span',{text:'＋ 音声ファイルを読み込む'}));
 br.append(tabs,q,list,imp,E('p',{class:'micro dawHint',id:'dawHint',text:'音をタイムラインへドラッグ。スマホは音を押してから、置きたい場所を押す。'}));
 // アレンジ
 const arr=E('div',{class:'dawArr'});heads=E('div',{class:'dawHeads',id:'dawHeads'});const tl=E('div',{class:'dawTl',id:'dawTl'});cv=E('canvas',{class:'dawCanvas',id:'dawCanvas','aria-label':'タイムライン',tabindex:'0'});tl.append(cv);
 const addT=E('button',{type:'button',class:'dawAddTrack',id:'dawAddTrack',text:'＋ トラック',onclick:()=>{if(P.tracks.length>=MAXT)return;touch();P.tracks.push(trackNew(P.tracks.length));after()}});
 arr.append(E('div',{class:'dawCorner'},addT),E('div',{class:'dawRulerPad'}),heads,tl);
 // 下：選んだクリップ
 const ins=E('div',{class:'dawInspector',id:'dawInspector'});
 const status=E('div',{class:'dawStatus micro'},
  E('span',{id:'dawStatus',role:'status','aria-live':'polite'}),
  E('output',{id:'dawLoopRange',hidden:true}));
 const sess=E('div',{class:'dawSess',id:'dawSess'});
 root.append(top,E('div',{class:'dawBody'},br,arr,sess),ins,status);document.body.append(root);
 cx2=cv.getContext('2d');bindCanvas();new ResizeObserver(()=>{resize();draw()}).observe(tl);
 tl.addEventListener('dragover',e=>{if([...e.dataTransfer.types].includes('text/saww-src')){e.preventDefault();e.dataTransfer.dropEffect='copy'}});
 tl.addEventListener('drop',async e=>{const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;const d=e.dataTransfer.getData('text/saww-src');
  if(!d){const fs=[...(e.dataTransfer.files||[])];if(!fs.length)return;e.preventDefault();/* v1.17 ファイルを直接タイムラインへ（読み込んでその場所に置く） */
   for(const f of fs){try{const k=await importBlob(f,f.name.replace(/\.[^.]+$/,''));await dropAt({t:'take',id:k.id,name:f.name},x,y);setStatus(LL('読み込みました：','Imported: ')+f.name+(provText(k.prov)?' · '+provText(k.prov):''))}catch(err){setStatus(LL('読み込めませんでした：','Could not import: ')+f.name)}}refreshMine();return}
  e.preventDefault();dropAt(JSON.parse(d),x,y)});
 root.addEventListener('keydown',keys);}
let browserTab='rec';
// v1.18 指（iPhone・iPad）ではカードをドラッグ可能にしない：iOS では draggable が横スクロールの指の動きを取ってしまうため。指は「押して置く」
const FINE=(()=>{try{return matchMedia('(pointer:fine)').matches}catch(e){return true}})();
function renderBrowser(){const list=$('dawList');if(!list)return;root.classList.toggle('dawPlacing',!!placing);list.textContent='';for(const b of root.querySelectorAll('.dawTabs button'))b.setAttribute('aria-selected',String(b.dataset.tab===browserTab));
 const q=($('dawSearch').value||'').trim().toLowerCase();const items=[];
 try{if(browserTab==='rec')for(const r of recordings)items.push({s:{t:'rec',id:r.id},n:srcName({t:'rec',id:r.id}),sub:(r.location||'')+' · '+r.license,ok:srcRights({t:'rec',id:r.id})});
  else if(browserTab==='inst'){const by={};for(const m of instrumentSamples)(by[m.kind]=by[m.kind]||[]).push(m);for(const [k,ms] of Object.entries(by)){items.push({s:{t:'notes',id:k},n:kindName(k)+' ♪',sub:LL('打ち込み（ピアノロール）','Piano roll'),ok:true});for(const m of ms.sort((a,b)=>a.midi-b.midi))items.push({s:{t:'inst',id:m.id},n:srcName({t:'inst',id:m.id}),sub:m.license,ok:true})}}
  else if(browserTab==='loop'){const nL=window.__looper&&__looper.state?__looper.state().length:0;for(let i=0;i<nL;i++){const b=__looper.buffer(i);if(b)items.push({s:{t:'loop',i},n:LL('ルーパー ','Looper ')+(i+1),sub:b.duration.toFixed(1)+' s',ok:true})}
   for(const l of savedLoops)items.push({s:{t:'sloop',id:l.id},n:l.name,sub:LL('保存したループ','Saved loop')+' · '+(l.len/l.sr).toFixed(1)+' s',ok:true});if(!items.length)list.append(E('p',{class:'micro',text:'ルーパーに録った音がここに出ます。'}))}
  else if(browserTab==='pad'){const pads=typeof smp!=='undefined'&&smp.pads||[];pads.forEach((p,i)=>{if(p)items.push({s:{t:'pad',i},n:(i+1)+' · '+p.name,sub:[(p.end-p.start).toFixed(2)+' s',p.reverse?'REV':'',p.pitch?(p.pitch>0?'+':'')+p.pitch+' st':'',p.mode==='loop'?LL('ループ','loop'):''].filter(Boolean).join(' · '),ok:!(typeof smpPadBlocked==='function'&&smpPadBlocked(p))})});
   if(!items.length)list.append(E('p',{class:'micro',text:'サンプラーのパッドに切り取った音がここに出ます。DAWW のクリップは「→ サンプラー」でパッドに送れます。'}))}
  else if(browserTab==='ssa'){for(const t of ssaTakes)items.push({s:{t:'ssa',id:t.id},n:t.name,sub:'SSA · '+t.len.toFixed(1)+' s',ok:true});if(!items.length)list.append(E('p',{class:'micro',text:'SSA（saww sound archeology）で録った音・読み込んだ音がここに出ます（同じ端末・同じブラウザ）。'}))}
  else if(browserTab==='in'){for(const m of inboxCache)items.push({s:{t:'in',id:m.id},n:(m.name||'material').replace(/\.[^.]+$/,''),sub:inboxSub2(m),ok:(inboxCheck.get(m.id)||{}).verified!==false});if(!items.length)list.append(E('p',{class:'micro',text:'SSA・他のアプリの「DAWW へ送る」で届いた素材がここに出ます（届いた音が変わっていないかを確かめてから使えます）。'}))}
  else for(const t of mineCache)items.push({s:{t:'take',id:t.id,name:t.name},n:t.name,sub:[t.len?t.len.toFixed(1)+' s':'',provText(t.prov)].filter(Boolean).join(' · '),ok:true})}catch(e){}
 for(const it of items){if(q&&!(it.n+' '+it.sub).toLowerCase().includes(q))continue;const b=E('button',{type:'button',class:'dawItem'+(placing&&JSON.stringify(placing)===JSON.stringify(it.s)?' on':''),role:'option',draggable:FINE?'true':null,disabled:!it.ok||undefined},E('strong',{text:it.n,'data-i18n-skip':true}),E('span',{class:'micro',text:it.sub,'data-i18n-skip':true}));
  b.addEventListener('dragstart',e=>{e.dataTransfer.setData('text/saww-src',JSON.stringify(it.s));e.dataTransfer.effectAllowed='copy'});
  b.addEventListener('click',()=>{/* v1.18 1回目：試聴して置く場所を待つ。同じ音をもう一度：録音待機のトラックの再生位置にすぐ置く（iPhone で最短の2タップ） */
   if(placing&&JSON.stringify(placing)===JSON.stringify(it.s)){placing=null;sessOn?sPlaceFirst(it.s):placeAtPlayhead(it.s);renderBrowser();return}
   placing=it.s;prelisten(it.s);setStatus(sessOn?LL('置きたいマスを押す ・ もう一度押すと空いたマスに置きます','Tap a slot to place it · tap the sound again to drop it in a free slot'):LL('置きたい場所を押す ・ もう一度押すと再生位置に置きます','Tap where to place it · tap the sound again to drop it at the playhead'));renderBrowser()});list.append(b)}
 if(browserTab==='mine'&&!items.length)list.append(E('p',{class:'micro',text:'録音した音・読み込んだ音がここに出ます。'}))}
let mineCache=[];async function refreshMine(){try{const d=await db();mineCache=await new Promise(res=>{const out=[];const c=d.transaction('audio').objectStore('audio').openCursor();c.onsuccess=()=>{const cur=c.result;if(cur){const v=cur.value;out.push({id:cur.key,name:v.name||cur.key,len:v.ch[0].length/v.sr,prov:v.prov||null});cur.continue()}else res(out)};c.onerror=()=>res(out)})}catch(e){}}
let pre=null;async function prelisten(s){try{ensureAudio();wake();const src=await resolveSrc(s);const b=await loadSrc(src);if(pre)try{pre.stop()}catch(e){}pre=ctx.createBufferSource();const g=ctx.createGain();g.gain.value=.7;pre.buffer=b;pre.connect(g);g.connect(bus);pre.start(ctx.currentTime+.02,0,Math.min(4,b.duration))}catch(e){}}
// v1.18 素材の棚：SSA の録音（IndexedDB 'sa-daw'）と、SAE・SSA 共通の保存ループ（'saww-looper'）。同じサイトなので端末の中で読める。
// 相手のアプリと同じ形で開く（無ければ同じ形で作る＝相手のアプリを壊さない）。読むだけで、相手の側は書き換えない
function openShelf(name,stores){return new Promise((res,rej)=>{const q=indexedDB.open(name,1);q.onupgradeneeded=()=>{for(const [n,o] of stores)if(!q.result.objectStoreNames.contains(n))q.result.createObjectStore(n,o)};q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error);q.onblocked=()=>rej(Error('blocked'))})}
function shelfAll(d,store,map){return new Promise(res=>{const out=[];try{const c=d.transaction(store).objectStore(store).openCursor();c.onsuccess=()=>{const k=c.result;if(k){const v=map(k.key,k.value);if(v)out.push(v);k.continue()}else res(out)};c.onerror=()=>res(out)}catch(e){res(out)}})}
function shelfGet(d,store,key){return new Promise((res,rej)=>{const r=d.transaction(store).objectStore(store).get(key);r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}
let ssaTakes=[],savedLoops=[];const shelfTake=new Map(),padTake=new WeakMap();
async function refreshShelves(){
 try{const d=await openShelf('sa-daw',[['projects'],['audio']]);ssaTakes=await shelfAll(d,'audio',(k,v)=>v&&v.ch&&v.ch[0]?{id:k,name:v.name||k,len:v.ch[0].length/v.sr}:null);d.close()}catch(e){ssaTakes=[]}
 try{const d=await openShelf('saww-looper',[['loops',{keyPath:'id'}]]);savedLoops=await shelfAll(d,'loops',(k,v)=>v&&v.l?{id:k,name:v.name||k,len:v.len||v.l.length,sr:v.sr}:null);d.close()}catch(e){savedLoops=[]}
 if(browserTab==='ssa'||browserTab==='loop')renderBrowser()}
async function takeFromShelf(kind,id){const key=kind+':'+id;if(shelfTake.has(key))return shelfTake.get(key);ensureAudio();let b=null,name='',prov=null;
 if(kind==='ssa'){const d=await openShelf('sa-daw',[['projects'],['audio']]);const v=await shelfGet(d,'audio',id);d.close();if(!v)throw Error('gone');b=ctx.createBuffer(v.ch.length,v.ch[0].length,v.sr);v.ch.forEach((x,i)=>b.copyToChannel(x,i));name='SSA · '+(v.name||id);prov={material:{from:{app:'SSA'},verified:true,sources:[],processing:[]}}}
 else{const d=await openShelf('saww-looper',[['loops',{keyPath:'id'}]]);const v=await shelfGet(d,'loops',id);d.close();if(!v)throw Error('gone');b=ctx.createBuffer(2,v.l.length,v.sr);b.copyToChannel(v.l,0);b.copyToChannel(v.r||v.l,1);name=v.name||id}
 const t=await storeAudio(b,name,prov);names.set('take:'+t,name);const src={t:'take',id:t,name};shelfTake.set(key,src);refreshMine();return src}
// サンプラーのパッド → クリップ：切り取った音をそのまま使い、逆再生・ピッチ・ループはクリップの設定に移す（壊さずに後から変えられる）
async function takeFromPad(i){const p=smp.pads[i];if(!p)throw Error('empty');let src=padTake.get(p.buf);
 if(!src){const name=LL('パッド','Pad ')+(i+1)+' · '+p.name;const t=await storeAudio(p.buf,name,{sampler:{name:p.name,start:p.start,end:p.end}});names.set('take:'+t,name);src={t:'take',id:t,name};padTake.set(p.buf,src);refreshMine()}
 return Object.assign({},src,{clip:{rev:!!p.reverse,st:p.pitch||0,loop:p.mode==='loop',gain:clamp((p.vol||100)/100,0,2)}})}
// クリップ → サンプラー：選んだクリップの区間（逆再生・ピッチ・音量込み）を、サンプラーで選んでいるパッド（空きがあれば空き）へ
async function clipToSampler(c){if(typeof smp==='undefined'||typeof smpSlice!=='function'){setStatus(LL('サンプラーが見つかりません','Sampler not available'));return}
 try{ensureAudio();const b=await loadSrc(c.src);const a=c.off||0,e=Math.min(b.duration,a+Math.min(c.len,typeof SMP_MAX!=='undefined'?SMP_MAX:12));let buf=smpSlice(ctx,b,a,e);if(c.rev)buf=smpReversed(ctx,buf);
  const selEl=$('smpPadSel');let i=smp.pads.findIndex(x=>!x);if(i<0)i=selEl?+selEl.value:0;
  smp.pads[i]={src:{kind:'daww',id:c.id,name:srcName(c.src)},name:srcName(c.src),start:a,end:e,buf,rev:smpReversed(ctx,buf),mode:c.loop?'loop':'oneshot',reverse:false,pitch:c.st||0,fade:Math.round(Math.max(2,Math.min(50,(c.fi||.005)*1000))),quant:false,vol:Math.round((c.gain??1)*100),gain:(c.gain??1)*.5};
  if(typeof smpRenderPads==='function')smpRenderPads();setStatus(LL('サンプラーのパッド','Sent to sampler pad ')+(i+1)+LL(' に送りました（'+(e-a).toFixed(2)+' 秒）',' ('+(e-a).toFixed(2)+' s)'))}catch(err){setStatus(LL('サンプラーへ送れませんでした','Could not send to the sampler'))}}
async function resolveSrc(s){if(s.t==='notes')return {t:'notes',id:s.id,clip:{len:b2s(P.sig*4),notes:[],fi:0,fo:0}};if(s.t==='pad')return takeFromPad(s.i);if(s.t==='ssa'||s.t==='sloop')return takeFromShelf(s.t,s.id);if(s.t==='in'){const id=await takeFromInbox(s.id);const n=names.get('take:'+id)||'material';return {t:'take',id,name:n}}if(s.t!=='loop')return s;const b=__looper.buffer(s.i);const id=await storeAudio(b,LL('ルーパー ','Looper ')+(s.i+1));const t={t:'take',id,name:LL('ルーパー ','Looper ')+(s.i+1)};names.set('take:'+id,t.name);refreshMine();return t}
async function placeAtPlayhead(s){const tr=P.tracks.find(t=>t.arm)||P.tracks[0];if(!tr)return;
 try{const src=await resolveSrc(s);const buf=await loadSrc(src);touch();const x=src.clip;delete src.clip;const c={id:newId(),tr:tr.id,start:Math.max(0,snapB(posB())),src,off:0,len:Math.min(buf.duration,600),gain:1,fi:.01,fo:.03,loop:false,rev:false,st:0,...(x||{})};P.clips.push(c);sel=new Set([c.id]);after();setStatus(LL('置きました：','Placed: ')+srcName(src)+' → '+tr.name)}catch(e){setStatus(LL('この音を読み込めませんでした','Could not load this sound'))}}
async function dropAt(s,x,y){const ti=Math.floor((y+scrollY-RULER_H)/TRACK_H);const tr=P.tracks[clamp(ti,0,P.tracks.length-1)];if(!tr)return;const b=Math.max(0,snapB(bOfX(x)));
 try{const src=await resolveSrc(s);const buf=await loadSrc(src);touch();const x=src.clip;delete src.clip;const c={id:newId(),tr:tr.id,start:b,src,off:0,len:Math.min(buf.duration,600),gain:1,fi:.01,fo:.03,loop:false,rev:false,st:0,...(x||{})};P.clips.push(c);sel=new Set([c.id]);after()}catch(e){setStatus(LL('この音を読み込めませんでした','Could not load this sound'))}}
async function importFiles(fl){let last='';for(const f of fl){try{const r=await importBlob(f,f.name.replace(/\.[^.]+$/,''));last=f.name+(provText(r.prov)?' · '+provText(r.prov):'')}catch(e){setStatus(e&&e.message==='long'?LL('10分を超える音は読み込めません','Files longer than 10 minutes are not supported'):LL('読み込めませんでした：','Could not import: ')+f.name);last=''}}await refreshMine();browserTab='mine';renderBrowser();if(last)setStatus(LL('読み込みました：','Imported: ')+last)}
function renderHeads(){heads.textContent='';heads.style.height=(P.tracks.length*TRACK_H)+'px';
 P.tracks.forEach((t,i)=>{const h=E('div',{class:'dawHead','data-track':t.id,style:'--tc:'+t.color+';height:'+TRACK_H+'px'});
  const nm=E('input',{class:'dawTName',value:t.name,'aria-label':'トラックの名前','data-i18n-skip':true,onchange:e=>{touch();t.name=e.target.value.slice(0,24)||t.name;after()}});
  const btn=(cls,txt,on,lab,f)=>E('button',{type:'button',class:'dawTB '+cls,'aria-pressed':String(!!on),'aria-label':lab,text:txt,onclick:f});
  const row=E('div',{class:'dawTRow'},btn('m','M',t.mute,'ミュート',()=>{t.mute=!t.mute;mixUpdate();renderHeads();touch(false)}),btn('s','S',t.solo,'ソロ',()=>{t.solo=!t.solo;mixUpdate();renderHeads();touch(false)}),btn('a','●',t.arm,'録音待機',()=>{P.tracks.forEach(x=>x.arm=x===t?!t.arm:false);renderHeads();touch(false)}),btn('f'+((t.fx||[]).length?' has':''),'FX',fxTrack===t.id,'エフェクト',()=>{fxTrack=fxTrack===t.id?null:t.id;autoTrack=null;sel.clear();renderHeads();renderInspector();draw()}),
   btn('au'+(autoPts(t,'vol')||autoPts(t,'pan')?' has':''),'∿',autoTrack===t.id,'オートメーション',()=>{autoTrack=autoTrack===t.id?null:t.id;fxTrack=null;sel.clear();renderHeads();renderInspector();draw()}),
   E('button',{type:'button',class:'dawTB x','aria-label':'トラックを消す',text:'×',onclick:()=>{if(h.dataset.confirm!=='1'){h.dataset.confirm='1';setStatus(LL('もう一度押すと、このトラックとクリップを消します','Press again to delete this track and its clips'));setTimeout(()=>delete h.dataset.confirm,2500);return}touch();P.clips=P.clips.filter(c=>c.tr!==t.id);P.tracks.splice(i,1);after()}}));
  const vol=E('input',{type:'range',class:'dawVol',min:'0',max:'100',value:String(Math.round(t.vol*100)),'aria-label':'音量',disabled:autoPts(t,'vol')?'':null,title:autoPts(t,'vol')?LL('オートメーションで動いています','Following automation'):null,oninput:e=>{t.vol=e.target.value/100;mixUpdate();touch(false)}});
  const pan=E('input',{type:'range',class:'dawPan',min:'-100',max:'100',value:String(Math.round(t.pan*100)),'aria-label':'定位',disabled:autoPts(t,'pan')?'':null,oninput:e=>{t.pan=e.target.value/100;mixUpdate();touch(false)},ondblclick:e=>{e.target.value=0;t.pan=0;mixUpdate()}});
  const xb=row.lastChild;row.append(vol,pan);h.append(E('div',{class:'dawTTop'},nm,xb),row,E('div',{class:'dawMeter','aria-hidden':'true'},E('b')));heads.append(h)});
 heads.style.transform='translateY('+(-scrollY)+'px)'}
function renderAuto(box){const t=P.tracks.find(x=>x.id===autoTrack);if(!t){autoTrack=null;return false}
 box.append(E('div',{class:'dawInsHead'},E('strong',{text:t.name+' · '+LL('オートメーション','Automation'),'data-i18n-skip':true}),E('span',{class:'micro',text:LL('トラックの上を押すと点が増えます。点はドラッグで動き、押すと消えます。再生にも書き出しにも効きます','Tap the track to add a point. Drag a point to move it, tap it to remove it. Works in playback and export')})));
 box.append(E('div',{class:'dawAutoSeg',role:'group','aria-label':LL('動かすもの','Parameter')},...['vol','pan'].map(k=>E('button',{type:'button',class:'dawBtn','aria-pressed':String(autoParam===k),text:LL(AP[k].ja,AP[k].en)+(autoPts(t,k)?' ·'+autoPts(t,k).length:''),onclick:()=>{autoParam=k;renderInspector();draw()}}))),
  E('button',{type:'button',class:'dawBtn dawDanger dawWide',text:LL('この線を消す','Clear this line'),disabled:!autoPts(t,autoParam)||undefined,onclick:()=>{touch();delete t.auto[autoParam];after()}}));return true}
function renderFx(box){const t=P.tracks.find(x=>x.id===fxTrack),pd=PD();if(!t||!pd){fxTrack=null;return false}const N=a=>LL(a[0],a[1]);t.fx=t.fx||[];
 const ch=f=>{touch();f();mixUpdate();renderHeads();renderInspector()};/* 先に履歴を取ってから変える（元に戻すで前の並びに戻る） */
 box.append(E('div',{class:'dawInsHead'},E('strong',{text:t.name+' · '+LL('エフェクト','Effects'),'data-i18n-skip':true}),E('span',{class:'micro',text:LL('上から順に音が通ります。書き出しにも同じ音で入ります','Sound flows top to bottom. Exports sound the same')})));
 const list=E('div',{class:'dawFxList'});
 t.fx.forEach((e,i)=>{const d=pd.def[e.id];if(!d)return;const ok=fxUsable(e)&&pd.allowed(e.id),v=Object.assign(fxDefaults(e.id),e.v||{});
  const live=()=>{const n=tn.get(t.id);return n&&n.ps?n.ps[(t.fx.filter(fxLive)).indexOf(e)]:null};
  const head=E('div',{class:'dawFxHead'},E('button',{type:'button',class:'dawBtn dawFxOn','aria-pressed':String(e.on!==false),style:'--fc:'+(d.color||'#e6c27a'),disabled:!ok||undefined,text:N(d.name),onclick:()=>ch(()=>{e.on=e.on===false})}),
   E('button',{type:'button',class:'dawBtn','aria-label':LL('上へ','Move up'),text:'↑',disabled:i===0||undefined,onclick:()=>ch(()=>t.fx.splice(i-1,0,t.fx.splice(i,1)[0]))}),
   E('button',{type:'button',class:'dawBtn','aria-label':LL('下へ','Move down'),text:'↓',disabled:i===t.fx.length-1||undefined,onclick:()=>ch(()=>t.fx.splice(i+1,0,t.fx.splice(i,1)[0]))}),
   E('button',{type:'button',class:'dawBtn dawDanger','aria-label':LL('外す','Remove'),text:'×',onclick:()=>ch(()=>t.fx.splice(i,1))}));
  const knobs=E('div',{class:'dawInsGrid'});
  if(d.steps){const sl=E('select',{'aria-label':N(d.steps.l),onchange:ev=>{touch();e.v=Object.assign(e.v||{},{[d.steps.k]:+ev.target.value});const p=live();if(p)try{p.set(d.steps.k,+ev.target.value)}catch(er){}mixUpdate()}});d.steps.opts.forEach((o,j)=>sl.append(E('option',{value:String(o),selected:v[d.steps.k]===o||undefined,text:d.steps.labels?N(d.steps.labels[j]):String(o)})));knobs.append(E('label',{class:'dawNum'},E('span',{text:N(d.steps.l)}),sl,E('output')))}
  for(const k of d.knobs){const o=E('output',{'data-i18n-skip':true,text:v[k.k]+(k.u||'')});
   knobs.append(E('label',{class:'dawNum'},E('span',{text:N(k.l)}),E('input',{type:'range',min:String(k.min),max:String(k.max),step:String(k.step||1),value:String(v[k.k]),'aria-label':N(k.l),
    oninput:ev=>{if(!ev.target._t){ev.target._t=1;touch()}const x=+ev.target.value;e.v=Object.assign(e.v||{},{[k.k]:x});o.textContent=x+(k.u||'');const p=live();if(p)try{p.set(k.k,x)}catch(er){}const n=tn.get(t.id);if(n)n.vals=JSON.stringify(t.fx)},onchange:ev=>{if(!ev.target._t)touch();ev.target._t=0}}),o))}
  list.append(E('div',{class:'dawFx'+(ok?'':' off'),style:'--fc:'+(d.color||'#e6c27a')},head,knobs))});
 box.append(list);
 if(t.fx.length<FXMAX){const cat=fxCatalog(),add=E('select',{class:'dawFxAdd','aria-label':LL('エフェクトを足す','Add effect'),onchange:ev=>{const id=ev.target.value;if(!id)return;ch(()=>t.fx.push({id,on:true,v:fxDefaults(id)}))}});
  add.append(E('option',{value:'',text:LL('＋ エフェクトを足す','+ Add effect')}));
  for(const [ck,cj,ce] of pd.cats){const og=E('optgroup',{label:LL(cj,ce)});for(const id of cat)if(pd.def[id].cat===ck)og.append(E('option',{value:id,disabled:!pd.allowed(id)||undefined,text:N(pd.def[id].name)}));if(og.children.length)add.append(og)}
  box.append(add)}
 return true}
// ピアノロール：横が拍、縦が音の高さ。何もない所を押すと音符、音符を押すと消える、ドラッグで動かす、右端のドラッグで長さ。何もない所のドラッグは横に流す
const prView=new Map(),PR_ROW=16,PR_ROWS=(window.innerHeight||800)<760?12:16,PR_KEY=34;/* 低い画面（iPhone）は 12 段 */
function pianoRoll(c){const k=c.src.id,[rlo,rhi]=kindRange(k);let v=prView.get(c.id);if(!v){const ns=c.notes||[],mid=ns.length?Math.round(ns.reduce((a,n)=>a+n[2],0)/ns.length):Math.round((Math.max(rlo,48)+Math.min(rhi,84))/2);v={lo:clamp(mid-8,rlo,Math.max(rlo,rhi-PR_ROWS+1)),step:.5,sl:0};prView.set(c.id,v)}
 const tr=P.tracks.find(t=>t.id===c.tr),totalB=()=>s2b((c.off||0)+c.len),wrap=E('div',{class:'dawPRw'}),cv=E('canvas',{class:'dawPRc',id:'dawPR','aria-label':LL('ピアノロール','Piano roll')});wrap.append(cv);
 const ppb=()=>Math.max(44/v.step*.5,((wrap.clientWidth||320)-PR_KEY)/Math.max(1,totalB()));
 const g2=cv.getContext('2d');
 function paintPR(){const W2=Math.ceil(PR_KEY+totalB()*ppb()),H2=PR_ROW*PR_ROWS,d=window.devicePixelRatio||1;if(cv.width!==W2*d||cv.height!==H2*d){cv.width=W2*d;cv.height=H2*d;cv.style.width=W2+'px';cv.style.height=H2+'px'}
  g2.setTransform(d,0,0,d,0,0);g2.fillStyle='#121715';g2.fillRect(0,0,W2,H2);const hiM=v.lo+PR_ROWS-1;
  for(let r=0;r<PR_ROWS;r++){const m=hiM-r,y=r*PR_ROW,blk=[1,3,6,8,10].includes(((m%12)+12)%12),out=m<rlo||m>rhi;g2.fillStyle=out?'#0c0f0e':blk?'#151b18':'#1a211d';g2.fillRect(PR_KEY,y,W2,PR_ROW);g2.fillStyle=blk?'#2a302c':'#d8d2c2';g2.fillRect(0,y,PR_KEY-2,PR_ROW-1);
   if(m%12===0){g2.fillStyle='#141812';g2.font='600 9px system-ui,sans-serif';g2.textBaseline='middle';g2.fillText(noteName(m),3,y+PR_ROW/2)}g2.fillStyle='rgba(255,255,255,.04)';g2.fillRect(PR_KEY,y+PR_ROW-1,W2,1)}
  for(let b=0;b<=totalB()+1e-9;b+=v.step){const x=Math.round(PR_KEY+b*ppb())+.5;g2.fillStyle=Math.abs(b%P.sig)<1e-9?'rgba(255,255,255,.22)':Math.abs(b%1)<1e-9?'rgba(255,255,255,.09)':'rgba(255,255,255,.035)';g2.fillRect(x,0,1,H2)}
  const off=s2b(c.off||0);g2.fillStyle='rgba(0,0,0,.45)';g2.fillRect(PR_KEY,0,off*ppb(),H2);
  for(const n of c.notes||[]){const r=hiM-n[2];if(r<0||r>=PR_ROWS)continue;const x=PR_KEY+n[0]*ppb(),w=Math.max(4,n[1]*ppb()-2);g2.fillStyle=tr?tr.color:'#e6c27a';g2.globalAlpha=.55+.45*(n[3]==null?.8:n[3]);g2.fillRect(x+1,r*PR_ROW+2,w,PR_ROW-4);g2.globalAlpha=1;g2.fillStyle='rgba(0,0,0,.35)';g2.fillRect(x+w-2,r*PR_ROW+2,3,PR_ROW-4)}
  const ph=posB()-c.start+off;if(ph>=0&&ph<=totalB()){g2.fillStyle='#f4f1e8';g2.fillRect(PR_KEY+ph*ppb(),0,1.5,H2)}}
 const at=(e)=>{const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;return {x,y,b:(x-PR_KEY)/ppb(),m:v.lo+PR_ROWS-1-Math.floor(y/PR_ROW)}};
 const find=p=>{for(let i=(c.notes||[]).length-1;i>=0;i--){const n=c.notes[i];if(n[2]===p.m&&p.b>=n[0]-.02&&p.b<=n[0]+n[1]+.02)return {n,edge:(PR_KEY+(n[0]+n[1])*ppb())-p.x<(FINE?6:12)&&n[1]*ppb()>14}}return null};
 const sn=b=>Math.round(b/v.step)*v.step;let dr=null;
 cv.addEventListener('pointerdown',e=>{e.preventDefault();cv.setPointerCapture(e.pointerId);const p=at(e);if(p.x<PR_KEY){previewNote(k,p.m,tr);return}const f=find(p);
  if(f){touch();dr={k:f.edge?'len':'move',n:f.n,b0:f.n[0],l0:f.n[1],m0:f.n[2],x0:e.clientX,y0:e.clientY,moved:false}}else dr={k:'pan',x0:e.clientX,y0:e.clientY,sl:wrap.scrollLeft,moved:false,p}});
 cv.addEventListener('pointermove',e=>{if(!dr)return;const dx=e.clientX-dr.x0,dy=e.clientY-dr.y0;if(!dr.moved&&Math.hypot(dx,dy)<6)return;dr.moved=true;
  if(dr.k==='pan'){wrap.scrollLeft=dr.sl-dx;v.sl=wrap.scrollLeft;return}
  if(dr.k==='move'){const nb=clamp(sn(dr.b0+dx/ppb()),0,Math.max(0,totalB()-v.step)),nm=clamp(dr.m0-Math.round(dy/PR_ROW),rlo,rhi);if(nm!==dr.n[2])previewNote(k,nm,tr);dr.n[0]=nb;dr.n[2]=nm}
  else dr.n[1]=Math.max(v.step,sn(dr.l0+dx/ppb()));paintPR();draw()});
 const up=e=>{if(!dr)return;const d=dr;dr=null;
  if(d.k==='pan'){if(d.moved)return;const p=d.p;if(p.m<rlo||p.m>rhi||p.b<0||p.b>=totalB())return;touch();c.notes=c.notes||[];c.notes.push([Math.max(0,Math.floor(p.b/v.step+1e-9)*v.step),v.step,p.m,.8]);c.notes.sort((a,b)=>a[0]-b[0]||a[2]-b[2]);previewNote(k,p.m,tr)}
  else if(!d.moved&&d.k==='move')c.notes.splice(c.notes.indexOf(d.n),1);
  else c.notes.sort((a,b)=>a[0]-b[0]||a[2]-b[2]);after()};
 cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
 const steps=[[1,'1/4'],[.5,'1/8'],[.25,'1/16']];
 const bar=E('div',{class:'dawPRbar'},
  E('button',{type:'button',class:'dawBtn',text:'▲',title:LL('高い音へ','Higher'),'aria-label':LL('高い音へ','Higher'),onclick:()=>{v.lo=Math.min(Math.max(rlo,rhi-PR_ROWS+1),v.lo+12);paintPR()}}),
  E('button',{type:'button',class:'dawBtn',text:'▼',title:LL('低い音へ','Lower'),'aria-label':LL('低い音へ','Lower'),onclick:()=>{v.lo=Math.max(rlo,v.lo-12);paintPR()}}),
  (()=>{const sl=E('select',{'aria-label':LL('音符の細かさ','Note grid'),onchange:ev=>{v.step=+ev.target.value;paintPR()}});for(const [x,l] of steps)sl.append(E('option',{value:String(x),text:l,selected:v.step===x||undefined}));return sl})(),
  E('button',{type:'button',class:'dawBtn',text:LL('− 1 小節','− 1 bar'),onclick:()=>{if(c.len<=b2s(P.sig)+1e-6)return;touch();c.len=Math.max(b2s(P.sig),c.len-b2s(P.sig));after()}}),
  E('button',{type:'button',class:'dawBtn',text:LL('＋ 1 小節','+ 1 bar'),onclick:()=>{touch();c.len+=b2s(P.sig);after()}}),
  E('span',{class:'micro','data-i18n-skip':true,text:(c.notes||[]).length+LX(' 音',' notes')}));
 const box=E('div',{class:'dawPR'},bar,wrap,E('p',{class:'micro',text:LL('空いた所を押すと音符、音符を押すと消えます。ドラッグで動かし、右端で長さを変えます。左の鍵盤を押すと音を確かめられます','Tap an empty cell for a note, tap a note to remove it. Drag to move, drag its right end to resize. Tap the keys on the left to listen')}));
 requestAnimationFrame(()=>{paintPR();wrap.scrollLeft=v.sl});prRepaint=paintPR;return box}
let prRepaint=null;
function renderInspector(){const box=$('dawInspector');if(!box)return;box.textContent='';if(!sel.size||sessOn)multiPick=false;if(sessOn){sessInspector(box);return}const cs=P.clips.filter(c=>sel.has(c.id));
 if(!cs.length&&fxTrack&&renderFx(box))return;if(cs.length&&fxTrack){fxTrack=null;renderHeads()}if(autoTrack&&renderAuto(box))return;
 if(!cs.length){box.append(E('p',{class:'micro',text:P.clips.length?'クリップを押すと、ここで音量・フェード・ピッチなどを変えられます。':'左の一覧から音をタイムラインへ。● で、いま鳴っている SAE の音を録れます。'}));return}
 const c=cs[0];
 const mk=(lab,get,set,min,max,step,show)=>{const o=E('output',{'data-i18n-skip':true,text:show(get())});const i=E('input',{type:'range',min:String(min),max:String(max),step:String(step),value:String(get()),'aria-label':lab,oninput:e=>{for(const x of cs)set(x,Number(e.target.value));o.textContent=show(get());draw()},onchange:()=>{touch();if(run)resched()}});return E('label',{class:'dawNum'},E('span',{text:lab}),i,o)};
 const add=(...a)=>box.append(...a.filter(x=>x!=null));/* null は入れない（box.append は null を文字にしてしまう） */
 const range=selectedRange(cs),active=sameRange(range);
 const name=cs.length===1?srcName(c.src):cs.length+LX(' クリップ',' clips');
 add(E('div',{class:'dawInsHead dawSelection'},
   E('div',{class:'dawSelectionInfo','data-i18n-skip':true},E('strong',{text:name,title:name}),E('span',{text:loopLabel(range)+' · '+b2s(range.b-range.a).toFixed(2)+' s'})),
   P.clips.length>1?E('button',{type:'button',class:'dawBtn dawWide',id:'dawMultiPick','aria-pressed':String(multiPick),
    text:LL('複数選択','Multi-select'),onclick:e=>{multiPick=!multiPick;e.currentTarget.setAttribute('aria-pressed',String(multiPick));if(multiPick)setStatus(LL('重ねて聴くクリップを押して選択・解除','Tap clips to add or remove them from the selection'))}}):null,
   E('button',{type:'button',class:'dawBtn dawWide',id:'dawLoopSelection','aria-pressed':String(active),disabled:!!rec,
    'aria-keyshortcuts':'Shift+L',title:LL('選択区間を全トラックで繰り返し再生（Shift + L）','Loop the selected range across all tracks (Shift + L)'),
    text:active?LL('⟲ ループ解除','⟲ Loop off'):LL('⟲ 選択をループ','⟲ Loop selection'),onclick:loopSelection})),
  c.src.t==='notes'&&cs.length===1?pianoRoll(c):null,
  E('div',{class:'dawInsGrid'},
   mk('音量',()=>Math.round((c.gain??1)*100),(x,v)=>x.gain=v/100,0,200,1,v=>v+'%'),
   mk('ピッチ',()=>c.st||0,(x,v)=>x.st=v,-24,24,1,v=>(v>0?'+':'')+v+' st'),
   mk('フェードイン',()=>Math.round((c.fi||0)*100)/100,(x,v)=>x.fi=v,0,Math.max(.1,Math.floor(c.len*50)/100),.01,v=>v.toFixed(2)+' s'),
   mk('フェードアウト',()=>Math.round((c.fo||0)*100)/100,(x,v)=>x.fo=v,0,Math.max(.1,Math.floor(c.len*50)/100),.01,v=>v.toFixed(2)+' s')),
  c.warp?E('div',{class:'dawWarp'},E('label',{class:'dawNum'},E('span',{text:LL('素材のテンポ','Source tempo')}),E('input',{type:'number',id:'dawWarpBpm',min:'30',max:'300',step:'0.1',value:String(Math.round(c.warp.bpm*10)/10),'aria-label':LL('素材のテンポ（BPM）','Source tempo (BPM)'),onchange:e=>{const v=clamp(Number(e.target.value)||P.bpm,30,300);touch();for(const x of cs)if(x.warp){x.len*=v/x.warp.bpm;x.warp.bpm=v}after()}})),
   E('button',{type:'button',class:'dawBtn dawWide',id:'dawWarpFit',text:LL('小節に合わせる','Fit to bars'),title:LL('素材の長さがちょうど 1・2・4・8… 小節になるテンポにします','Pick the source tempo that makes it exactly 1, 2, 4, 8… bars'),onclick:()=>warpFit(cs)}),
   E('span',{class:'micro',text:LL('素材の 1 拍が、この DAWW の 1 拍になります。ピッチを変えてもテンポはそのまま','One source beat becomes one beat here. Pitch changes keep the tempo')})):null,
  E('div',{class:'dawInsBtns'},
   c.src.t==='notes'?null:E('button',{type:'button',class:'dawBtn dawWide','aria-pressed':String(!!c.loop),text:LL('⟲ 素材を反復','⟲ Repeat sample'),onclick:()=>{const on=!c.loop;touch();for(const x of cs)if(x.src.t!=='notes')x.loop=on;after()}}),
   c.src.t==='notes'?null:E('button',{type:'button',class:'dawBtn dawWide','aria-pressed':String(!!c.rev),text:'⇄ 逆再生',onclick:()=>{touch();for(const x of cs)x.rev=!c.rev;after()}}),
   c.src.t==='notes'?null:E('button',{type:'button',class:'dawBtn dawWide dawWarpBtn','aria-pressed':String(!!c.warp),text:'⏱ テンポに合わせる',title:LL('音の高さを変えずに、BPM に合わせて伸び縮み','Stretch to the BPM without changing pitch'),onclick:()=>{touch();for(const x of cs){if(x.warp)delete x.warp;else x.warp={bpm:P.bpm}}after()}}),
   E('button',{type:'button',class:'dawBtn dawWide',text:'✂ 分割',onclick:split}),E('button',{type:'button',class:'dawBtn dawWide',text:'⧉ 複製',onclick:dup}),cs.length===1?E('button',{type:'button',class:'dawBtn dawWide',id:'dawToSess',text:LL('▦ セッションへ','▦ To session'),title:LL('このクリップを、セッションのこのトラックの空いたマスへ','Copy this clip into a free session slot on its track'),onclick:()=>clipToSess(c)}):null,c.src.t==='notes'?null:E('button',{type:'button',class:'dawBtn dawWide',text:'→ サンプラー',title:'このクリップの区間をサンプラーのパッドへ',onclick:()=>clipToSampler(c)}),E('button',{type:'button',class:'dawBtn dawWide dawDanger',text:'削除',onclick:del})))}
// 素材の長さが 2 のべき乗の小節数になるテンポを選ぶ（ループ素材をそのまま BPM に乗せる）
async function warpFit(cs){touch();for(const c of cs){if(!c.warp)continue;let b;try{b=await loadSrc(c.src)}catch(e){continue}const dur=Math.max(.05,b.duration-(c.off||0));
 let bars=Math.pow(2,Math.round(Math.log2(Math.max(1e-3,dur*P.bpm/60/P.sig))));let v=bars*P.sig*60/dur;while(v>300&&bars>1){bars/=2;v/=2}while(v<30){bars*=2;v*=2}
 v=Math.round(v*1000)/1000;c.warp.bpm=v;if(!c.loop)c.len=bars*P.sig*60/P.bpm}after();setStatus(LL('小節に合わせました','Fitted to bars'))}
function transportUI(){if(!root)return;$('dawPlay').textContent=run?'■':'▶';$('dawPlay').setAttribute('aria-label',run?LL('停止','Stop'):LL('再生','Play'));$('dawPlay').classList.toggle('on',!!run);$('dawRec').classList.toggle('on',!!rec);$('dawRec').setAttribute('aria-pressed',String(!!rec));
 const range=$('dawLoopRange');range.hidden=!P.loop.on;range.textContent=P.loop.on?'⟲ '+loopLabel(P.loop):'';
 range.title=LL('ループ中の書き出しはこの範囲のみ','Only the loop range is exported');
 if($('dawLoopSelection'))$('dawLoopSelection').disabled=!!rec;
 $('dawLoop').setAttribute('aria-pressed',String(P.loop.on));$('dawMetro').setAttribute('aria-pressed',String(!!P.metro));$('dawBpm').value=P.bpm;$('dawSnap').value=String(P.snap)}
function updateUndo(){if(!root)return;$('dawUndo').disabled=!hist.length;$('dawRedo').disabled=!fut.length}
function setStatus(m){const s=$('dawStatus');if(!s)return;s.textContent=m;clearTimeout(msgT);msgT=setTimeout(()=>{if(s.textContent===m)s.textContent=''},6000)}
async function renderProjects(){const s=$('dawProjSel');if(!s)return;let all=[];try{all=await idb('projects','all')}catch(e){}if(!all.some(x=>x.id===P.id))all.push(P);all.sort((a,b)=>(b.saved||b.created||0)-(a.saved||a.created||0));s.textContent='';for(const x of all)s.append(E('option',{value:x.id,text:x.id===P.id?P.name:x.name,'data-i18n-skip':true}));s.value=P.id}
async function openProject(id){if(id===P.id)return;await save();stop();const x=await idb('projects','get',id);if(!x)return;P=Object.assign(blank(),x);hist=[];fut=[];sel.clear();localStorage.setItem('saww.daw.last',P.id);renderAll();for(const c of P.clips)loadSrc(c.src).catch(()=>{})}
const LT_CEIL=-1,LTS=[[null,'書き出しの音量：そのまま','Export loudness: as is'],[-14,'書き出しの音量：−14 LUFS（Spotify・YouTube など）','Export loudness: −14 LUFS (Spotify, YouTube…)'],[-16,'書き出しの音量：−16 LUFS（Apple Music）','Export loudness: −16 LUFS (Apple Music)'],[-23,'書き出しの音量：−23 LUFS（放送 EBU R128）','Export loudness: −23 LUFS (broadcast, EBU R128)']];
function projMenu(){const m=E('div',{class:'dawMenu',role:'menu'});const item=(t,f,on)=>m.append(E('button',{type:'button',role:on==null?'menuitem':'menuitemradio','aria-checked':on==null?null:String(on),class:on?'dawLtOn':null,text:t,onclick:()=>{m.remove();f()}}));
 for(const [v,ja,en] of LTS)item(LL(ja,en),()=>{touch();P.lt=v;after();setStatus(LL(ja,en))},(P.lt==null?null:P.lt)===v);
 item('新しいプロジェクト',async()=>{await save();stop();P=blank();hist=[];fut=[];sel.clear();dirty=true;await save();renderAll()});
 item('名前を変える',()=>{const n=prompt(LL('プロジェクトの名前','Project name'),P.name);if(n){touch();P.name=n.slice(0,40);after();renderProjects()}});
 item('複製する',async()=>{await save();const c=JSON.parse(JSON.stringify(P));c.id=newId();c.name=P.name+LL(' のコピー',' copy');P=c;dirty=true;await save();renderAll()});
 item('このプロジェクトを消す',async()=>{if(m.dataset.c!=='1'&&!confirm(LL('このプロジェクトを消しますか？（録った音は残ります）','Delete this project? (recorded audio is kept)')))return;stop();await idb('projects','del',P.id);const all=await idb('projects','all');P=all[0]?Object.assign(blank(),all[0]):blank();hist=[];fut=[];renderAll()});
 const b=$('dawProjMenu');b.after(m);setTimeout(()=>document.addEventListener('pointerdown',function f(e){if(!m.contains(e.target)){m.remove();document.removeEventListener('pointerdown',f)}}),0)}
function renderAll(){if(!root)return;renderSess();renderHeads();renderInspector();renderBrowser();renderProjects();transportUI();updateUndo();resize();draw()}
// ───────── 描く ─────────
function resize(){if(!cv)return;const r=cv.parentElement.getBoundingClientRect();dpr=Math.min(2,window.devicePixelRatio||1);W=Math.max(100,r.width);H=Math.max(80,r.height);cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);cv.style.width=W+'px';cv.style.height=H+'px'}
function draw(){if(!open||!cx2)return;cancelAnimationFrame(rafId);rafId=requestAnimationFrame(paint)}
function paint(){const c=cx2;c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,W,H);const ppb=b2s(1)*pps();
 // 背景・レーン
 c.fillStyle='#121715';c.fillRect(0,0,W,H);P.tracks.forEach((t,i)=>{const y=RULER_H+i*TRACK_H-scrollY;if(y>H||y+TRACK_H<RULER_H)return;c.fillStyle=i%2?'#151b18':'#171e1a';c.fillRect(0,y,W,TRACK_H);c.fillStyle='rgba(255,255,255,.04)';c.fillRect(0,y+TRACK_H-1,W,1)});
 // グリッド：拡大率に応じて、小節・拍・細かい線
 const b0=Math.floor(bOfX(0)),b1=Math.ceil(bOfX(W));const step=ppb<8?P.sig*Math.pow(2,Math.ceil(Math.log2(10/(ppb*P.sig)))):1;const sub=ppb>60?(ppb>160?.25:.5):0;
 for(let b=Math.floor(b0/step)*step;b<=b1;b+=step){const x=Math.round(xOfB(b))+.5;const bar=b%P.sig===0;c.fillStyle=bar?'rgba(255,255,255,.12)':'rgba(255,255,255,.05)';c.fillRect(x,RULER_H,1,H)}
 if(sub)for(let b=b0;b<=b1;b+=sub){if(Math.abs(b-Math.round(b))<1e-6)continue;const x=Math.round(xOfB(b))+.5;c.fillStyle='rgba(255,255,255,.025)';c.fillRect(x,RULER_H,1,H)}
 // ループ範囲
 const region=drag?.range||P.loop;
 if(region.b>region.a){const x0=xOfB(region.a),x1=xOfB(region.b);c.fillStyle=region.on?'rgba(230,194,122,.07)':'rgba(255,255,255,.03)';c.fillRect(x0,RULER_H,x1-x0,H)}
 // クリップ
 for(const cl of P.clips){const ti=P.tracks.findIndex(t=>t.id===cl.tr);if(ti<0)continue;const t=P.tracks[ti];const x=xOfB(cl.start),w=b2s(s2b(cl.len))*pps(),y=RULER_H+ti*TRACK_H-scrollY+3,h=TRACK_H-7;if(x>W||x+w<0||y>H||y+h<RULER_H)continue;drawClip(c,cl,t,x,y,w,h,sel.has(cl.id))}
 // v1.20 オートメーションの線（編集中のトラックは濃く、ほかは音量の線を薄く）
 for(let i=0;i<P.tracks.length;i++){const t=P.tracks[i],ed=t.id===autoTrack,k=ed?autoParam:'vol',pts=autoPts(t,k);if(!ed&&!pts)continue;const y0=RULER_H+i*TRACK_H-scrollY;if(y0>H||y0+TRACK_H<RULER_H)continue;
  if(ed){c.fillStyle='rgba(8,10,9,.45)';c.fillRect(0,y0,W,TRACK_H)}const Y=v=>autoY(i,v,k);c.strokeStyle=ed?'#f4f1e8':hexA(t.color,.55);c.lineWidth=ed?2:1;c.setLineDash(pts?[]:[5,4]);c.beginPath();
  if(!pts){const v=k==='vol'?t.vol:t.pan;c.moveTo(0,Y(v));c.lineTo(W,Y(v))}else{c.moveTo(0,Y(autoAt(pts,bOfX(0))));for(const q of pts){const x=xOfB(q[0]);if(x>0&&x<W)c.lineTo(x,Y(q[1]))}c.lineTo(W,Y(autoAt(pts,bOfX(W))))}c.stroke();c.setLineDash([]);
  if(ed&&pts)for(const q of pts){const x=xOfB(q[0]);if(x<-6||x>W+6)continue;c.beginPath();c.arc(x,Y(q[1]),FINE?4.5:6,0,7);c.fillStyle=t.color;c.fill();c.strokeStyle='#f4f1e8';c.lineWidth=1.5;c.stroke()}}
 // ルーラー
 c.fillStyle='#0d1210';c.fillRect(0,0,W,RULER_H);c.fillStyle='rgba(255,255,255,.08)';c.fillRect(0,RULER_H-1,W,1);
 if(region.b>region.a){const x0=xOfB(region.a),x1=xOfB(region.b);c.fillStyle=region.on?'#e6c27a':'rgba(230,194,122,.35)';c.fillRect(x0,2,x1-x0,6);c.fillRect(x0,2,2,10);c.fillRect(x1-2,2,2,10)}
 c.font='600 11px system-ui,-apple-system,sans-serif';c.textBaseline='middle';const lstep=Math.max(P.sig,Math.pow(2,Math.ceil(Math.log2(48/ppb/P.sig)))*P.sig);
 for(let b=Math.floor(b0/lstep)*lstep;b<=b1;b+=lstep){const x=Math.round(xOfB(b));c.fillStyle='rgba(255,255,255,.55)';c.fillText(String(b/P.sig+1),x+4,RULER_H/2+4);c.fillStyle='rgba(255,255,255,.25)';c.fillRect(x,RULER_H-9,1,9)}
 // 再生位置
 const ph=posB(),px=Math.round(xOfB(ph))+.5;c.fillStyle=rec?'#f06a5a':'#f4f1e8';c.fillRect(px-.5,0,1.5,H);c.beginPath();c.moveTo(px-6,0);c.lineTo(px+6,0);c.lineTo(px,8);c.closePath();c.fill();
 // 置く音を選んでいる時の案内
 if(placing){c.fillStyle='rgba(230,194,122,.9)';c.font='600 12px system-ui,sans-serif';c.fillText(LL('置く場所を押す','Tap to place'),10,RULER_H+14)}
 posUI(ph);meters();if(run&&prRepaint&&document.getElementById('dawPR'))prRepaint();if(run&&!drag){const x=xOfB(ph);if(x>W*.88||x<0){scrollX=Math.max(0,scrollX+x-W*.2)}}if(run||drag)rafId=requestAnimationFrame(paint)}
function drawClip(c,cl,t,x,y,w,h,on){const r=6,col=t.color,k=keyOf(cl.src),pk=peaks.get(k),b=bufs.get(k);
 c.save();c.beginPath();c.roundRect?c.roundRect(x,y,w,h,r):c.rect(x,y,w,h);c.clip();
 const g=c.createLinearGradient(0,y,0,y+h);g.addColorStop(0,hexA(col,on?.42:.30));g.addColorStop(1,hexA(col,on?.26:.16));c.fillStyle=g;c.fillRect(x,y,w,h);
 c.fillStyle=hexA(col,.95);c.fillRect(x,y,w,15);c.fillStyle='#10140f';c.font='600 11px system-ui,-apple-system,sans-serif';c.textBaseline='middle';const nm=srcName(cl.src)+(cl.loop?' ⟲':'')+(cl.rev?' ⇄':'')+(cl.st?' '+(cl.st>0?'+':'')+cl.st:'');c.fillText(nm,x+6,y+8,Math.max(0,w-10));
 // 波形（打ち込みは音符の帯）
 if(cl.src.t==='notes')drawNoteBars(c,cl,col,x,y,w,h);
 else if(pk&&b){const rr=clipRate(cl),sd=b.duration,off=cl.off||0,mid=y+15+(h-15)/2,amp=(h-19)/2*Math.min(1.6,(cl.gain??1));c.fillStyle=hexA(col,.95);
  const x0=Math.max(x,0),x1=Math.min(x+w,W);for(let px=Math.floor(x0);px<x1;px++){const u=(px-x)/pps();let s=u*rr;if(cl.loop){const span=sd-off;s=off+(s%span)}else s=off+s;if(s>=sd)break;let s2=s+rr/pps();if(cl.rev){s=sd-s;s2=sd-s2;const tt=s;s=s2;s2=tt}
   const i0=Math.floor(s*pk.sr/256),i1=Math.max(i0+1,Math.floor(s2*pk.sr/256));let lo=0,hi=0;for(let i=i0;i<i1&&i<pk.mn.length;i++){if(pk.mn[i]<lo)lo=pk.mn[i];if(pk.mx[i]>hi)hi=pk.mx[i]}
   const fe=Math.min(1,cl.fi?u/cl.fi:1,cl.fo?(cl.len-u)/cl.fo:1);c.fillRect(px,mid-hi*amp*fe,1,Math.max(1,(hi-lo)*amp*fe))}
  if(cl.loop){const span=(sd-off)/rr;for(let n=1;n*span<cl.len;n++){const lx=x+n*span*pps();c.fillStyle='rgba(0,0,0,.35)';c.fillRect(lx,y+15,1,h-15)}}}
 else{c.fillStyle='rgba(255,255,255,.35)';c.fillText(LL('読み込み中…','Loading…'),x+6,y+h/2+6)}
 // フェードの線
 c.strokeStyle='rgba(255,255,255,.7)';c.lineWidth=1;if(cl.fi>.02){c.beginPath();c.moveTo(x,y+h);c.lineTo(x+cl.fi*pps(),y+15);c.stroke()}if(cl.fo>.02){c.beginPath();c.moveTo(x+w,y+h);c.lineTo(x+w-cl.fo*pps(),y+15);c.stroke()}
 c.restore();c.strokeStyle=on?'#f4f1e8':hexA(col,.8);c.lineWidth=on?2:1;c.beginPath();c.roundRect?c.roundRect(x+.5,y+.5,w-1,h-1,r):c.rect(x,y,w,h);c.stroke();
 if(on&&w>24){c.fillStyle='#f4f1e8';c.fillRect(x+1,y+h/2-8,3,16);c.fillRect(x+w-4,y+h/2-8,3,16)}}
function drawNoteBars(c,cl,col,x,y,w,h){const ns=cl.notes||[];if(!ns.length){c.fillStyle='rgba(255,255,255,.35)';c.font='500 11px system-ui,sans-serif';c.fillText(LL('押して音符を置く','Tap to add notes'),x+6,y+h/2+6);return}
 let lo=Math.min(...ns.map(n=>n[2])),hi=Math.max(...ns.map(n=>n[2]));if(hi-lo<12){const m=(hi+lo)/2;lo=m-6;hi=m+6}const top=y+17,ht=h-19,rh=Math.max(2,ht/(hi-lo+1)),off=cl.off||0;c.fillStyle=hexA(col,.95);
 for(const n of ns){const nx=x+(b2s(n[0])-off)*pps(),nw=Math.max(2,b2s(n[1])*pps()-1);if(nx+nw<x||nx>x+w)continue;c.fillRect(nx,top+(hi-n[2])*(ht-rh)/Math.max(1,hi-lo),nw,rh)}}
function hexA(h,a){const n=parseInt(h.slice(1),16);return 'rgba('+(n>>16)+','+((n>>8)&255)+','+(n&255)+','+a+')'}
function posUI(b){const bar=Math.floor(b/P.sig)+1,beat=Math.floor(b%P.sig)+1,six=Math.floor((b%1)*4)+1;const s=b2s(b);const a=$('dawPosBar'),t=$('dawPosTime');if(a)a.textContent=bar+'.'+beat+'.'+six;if(t)t.textContent=Math.floor(s/60)+':'+(s%60).toFixed(1).padStart(4,'0')}
function meters(){if(!bus)return;const buf=new Float32Array(256);for(const h of heads.children){const n=tn.get(h.dataset.track);const m=h.querySelector('.dawMeter b');if(!n||!m)continue;n.a.getFloatTimeDomainData(buf);let pk=0;for(const v of buf)pk=Math.max(pk,Math.abs(v));const db=20*Math.log10(pk+1e-6);m.style.width=clamp((db+48)/48*100,0,100)+'%';m.classList.toggle('hot',db>-3)}}
function scrollToPlayhead(force){const x=xOfB(posB());if(force||x>W*.85||x<0){scrollX=Math.max(0,scrollX+x-W*.25);draw()}}
function zoomBy(f,ax){const a=ax==null?W/2:ax;const t=(a+scrollX)/pps();P.pps=clamp(pps()*f,MIN_PX,MAX_PX);scrollX=Math.max(0,t*P.pps-a);draw()}
// ───────── 操作（キャンバス） ─────────
function hit(x,y){if(y<RULER_H)return {zone:'ruler'};const ti=Math.floor((y+scrollY-RULER_H)/TRACK_H);const t=P.tracks[ti];if(!t)return {zone:'none'};
 for(let i=P.clips.length-1;i>=0;i--){const c=P.clips[i];if(c.tr!==t.id)continue;const x0=xOfB(c.start),x1=x0+c.len*pps(),y0=RULER_H+ti*TRACK_H-scrollY+3;if(x<x0-2||x>x1+2)continue;
  const edge=Math.min(10,(x1-x0)/4);let part='body';if(y-y0<15&&x-x0<14)part='fi';else if(y-y0<15&&x1-x<14)part='fo';else if(x-x0<edge)part='l';else if(x1-x<edge)part='r';return {zone:'clip',c,part,ti}}
 return {zone:'lane',ti,t}}
function autoY(ti,v,k){const A=AP[k];return RULER_H+ti*TRACK_H-scrollY+6+(1-(v-A.lo)/(A.hi-A.lo))*(TRACK_H-12)}
function autoVal(ti,y,k){const A=AP[k],u=clamp(1-(y-(RULER_H+ti*TRACK_H-scrollY+6))/(TRACK_H-12),0,1);return Math.round((A.lo+u*(A.hi-A.lo))*1000)/1000}
// 点の近くを押したら掴む（指は大きめに当たり判定）。何もない所なら点を足して、そのまま掴む
function autoDown(t,ti,x,y){touch();const k=autoParam;t.auto=t.auto||{};const pts=t.auto[k]=t.auto[k]||[];let p=null,best=FINE?9:18;for(const q of pts){const d=Math.hypot(xOfB(q[0])-x,autoY(ti,q[1],k)-y);if(d<best){best=d;p=q}}
 const added=!p;if(added){p=[Math.max(0,snapB(bOfX(x))),autoVal(ti,y,k)];pts.push(p);pts.sort((a,b)=>a[0]-b[0]);autoResync()}drag={k:'auto',k2:k,t,ti,pts,p,added,moved:false,x0:x,y0:y};draw()}
const ptrs=new Map();let pinch=null;
function bindCanvas(){
 cv.addEventListener('pointerdown',e=>{cv.focus({preventScroll:true});ptrs.set(e.pointerId,{x:e.clientX,y:e.clientY});if(ptrs.size===2){const [a,b]=[...ptrs.values()];pinch={d:Math.hypot(a.x-b.x,a.y-b.y),p:pps()};drag=null;return}
  const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,h=hit(x,y);cv.setPointerCapture(e.pointerId);
  if(placing&&h.zone!=='ruler'){const s=placing;placing=null;renderBrowser();dropAt(s,x,y);return}
  if(h.zone==='ruler'){if(y<12||e.shiftKey){drag={k:'loop',x0:x,b0:Math.max(0,snapB(bOfX(x)))};}else{seekBeat(snapB(bOfX(x)));drag={k:'seek'}}draw();return}
  if(autoTrack&&(h.zone==='clip'||h.zone==='lane')&&P.tracks[h.ti]&&P.tracks[h.ti].id===autoTrack){autoDown(P.tracks[h.ti],h.ti,x,y);return}
  if(h.zone==='clip'){const c=h.c;if(multiPick){sel.has(c.id)?sel.delete(c.id):sel.add(c.id);renderInspector();draw();return}
   if(e.shiftKey){sel.has(c.id)?sel.delete(c.id):sel.add(c.id)}else if(!sel.has(c.id))sel=new Set([c.id]);renderInspector();
   const copied=e.altKey&&h.part==='body';if(copied){touch();const copies=P.clips.filter(x=>sel.has(x.id)).map(x=>({...x,src:{...x.src},notes:x.notes&&x.notes.map(n=>n.slice()),id:newId()}));P.clips.push(...copies);sel=new Set(copies.map(x=>x.id));}
   drag={k:h.part,x0:x,y0:y,orig:P.clips.filter(x=>sel.has(x.id)).map(x=>({id:x.id,start:x.start,len:x.len,off:x.off,fi:x.fi,fo:x.fo,tr:x.tr})),ti0:h.ti,moved:copied};draw();return}
  sel.clear();renderInspector();if(h.zone==='lane')seekBeat(snapB(bOfX(x)));drag={k:'pan',x0:e.clientX,y0:e.clientY,sx:scrollX,sy:scrollY};draw()});
 cv.addEventListener('pointermove',e=>{if(ptrs.has(e.pointerId))ptrs.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(pinch&&ptrs.size===2){const [a,b]=[...ptrs.values()],d=Math.hypot(a.x-b.x,a.y-b.y),r=cv.getBoundingClientRect();zoomBy(clamp(pinch.p*d/pinch.d,MIN_PX,MAX_PX)/pps(),(a.x+b.x)/2-r.left);return}
  const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;if(!drag){const h=hit(x,y);cv.style.cursor=h.zone==='clip'?(h.part==='l'||h.part==='r'?'ew-resize':h.part==='fi'||h.part==='fo'?'crosshair':'grab'):h.zone==='ruler'?'pointer':'default';return}
  if(drag.k==='auto'){const d=drag;if(Math.hypot(x-d.x0,y-d.y0)>4)d.moved=true;if(!d.moved)return;d.p[0]=Math.max(0,snapB(bOfX(x)));d.p[1]=autoVal(d.ti,y,d.k2);d.pts.sort((a,b)=>a[0]-b[0]);autoResync();draw();return}
  if(drag.k==='seek'){seekBeat(snapB(bOfX(x)));return}
  if(drag.k==='loop'){const b=Math.max(0,snapB(bOfX(x)));
   drag.range=Math.abs(drag.b0-b)>=.25?{on:true,a:Math.min(drag.b0,b),b:Math.max(drag.b0,b)}:null;draw();return}
  if(drag.k==='pan'){scrollX=Math.max(0,drag.sx-(e.clientX-drag.x0));const maxY=Math.max(0,P.tracks.length*TRACK_H+RULER_H-H+20);scrollY=clamp(drag.sy-(e.clientY-drag.y0),0,maxY);heads.style.transform='translateY('+(-scrollY)+'px)';draw();return}
  // Tapping to select must not clear the redo stack or save an empty edit.
  if(!drag.moved){if(Math.hypot(x-drag.x0,y-drag.y0)<(FINE?1:4))return;touch();drag.moved=true}
  const db=s2b((x-drag.x0)/pps());const dTr=Math.floor((y+scrollY-RULER_H)/TRACK_H)-drag.ti0;
  for(const o of drag.orig){const c=P.clips.find(x=>x.id===o.id);if(!c)continue;const b=bufs.get(keyOf(c.src)),sd=b?b.duration:o.len+o.off,rr=clipRate(c);
   if(drag.k==='body'){c.start=Math.max(0,snapB(o.start+db));const oi=P.tracks.findIndex(t=>t.id===o.tr),ni=clamp(oi+dTr,0,P.tracks.length-1);c.tr=P.tracks[ni].id}
   else if(drag.k==='r'){const nb=snapB(o.start+s2b(o.len)+db);let nl=Math.max(.05,b2s(nb-o.start));if(!c.loop&&c.src.t!=='notes')nl=Math.min(nl,(sd-(c.off||0))/rr);c.len=nl}
   else if(drag.k==='l'){let ns=snapB(o.start+db);ns=Math.min(ns,o.start+s2b(o.len)-s2b(.05));const dS=b2s(ns-o.start);let noff=(o.off||0)+dS*rr;if(noff<0){ns=o.start-s2b((o.off||0)/rr);noff=0}if(!c.loop&&c.src.t!=='notes'&&noff>sd-.01)continue;c.start=Math.max(0,ns);c.off=noff;c.len=o.len-b2s(c.start-o.start)}
   else if(drag.k==='fi')c.fi=clamp(o.fi+(x-drag.x0)/pps(),0,c.len/2);else if(drag.k==='fo')c.fo=clamp(o.fo-(x-drag.x0)/pps(),0,c.len/2)}
  draw()});
 const up=e=>{ptrs.delete(e.pointerId);if(ptrs.size<2)pinch=null;if(!drag)return;const d=drag;drag=null;if(d.k==='auto'){if(!d.moved&&!d.added){d.pts.splice(d.pts.indexOf(d.p),1);if(!d.pts.length)delete d.t.auto[d.k2]}after();return}if(['body','l','r','fi','fo'].includes(d.k)){if(d.moved)after()}else if(d.k==='loop'&&d.range&&e.type==='pointerup'){changeLoop(d.range);return}renderInspector();draw()};
 cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
 cv.addEventListener('dblclick',e=>{const r=cv.getBoundingClientRect(),h=hit(e.clientX-r.left,e.clientY-r.top);if(h.zone==='clip'&&!multiPick){P.playhead=bOfX(e.clientX-r.left);split()}});
 cv.addEventListener('wheel',e=>{e.preventDefault();const r=cv.getBoundingClientRect();if(e.ctrlKey||e.metaKey){zoomBy(Math.exp(-e.deltaY*.01),e.clientX-r.left);return}
  if(e.shiftKey||Math.abs(e.deltaX)>Math.abs(e.deltaY))scrollX=Math.max(0,scrollX+(e.deltaX||e.deltaY));else{const maxY=Math.max(0,P.tracks.length*TRACK_H+RULER_H-H+20);scrollY=clamp(scrollY+e.deltaY,0,maxY);heads.style.transform='translateY('+(-scrollY)+'px)'}draw()},{passive:false})}
function split(){const b=posB();const cs=P.clips.filter(c=>(sel.size?sel.has(c.id):true)&&c.start<b&&clipEndB(c)>b);if(!cs.length)return;touch();for(const c of cs){const cut=b2s(b-c.start),rr=clipRate(c);const n={...c,src:{...c.src},notes:c.notes&&c.notes.map(n=>n.slice()),id:newId(),start:b,len:c.len-cut,off:c.loop?c.off:(c.off||0)+cut*rr,fi:.005};c.len=cut;c.fo=.005;P.clips.push(n)}after()}
function dup(){const cs=P.clips.filter(c=>sel.has(c.id));if(!cs.length)return;touch();const span=Math.max(...cs.map(clipEndB))-Math.min(...cs.map(c=>c.start));const n=cs.map(c=>({...c,src:{...c.src},notes:c.notes&&c.notes.map(n=>n.slice()),id:newId(),start:c.start+snapB(span)||c.start+span}));P.clips.push(...n);sel=new Set(n.map(c=>c.id));after()}
function del(){if(!sel.size)return;touch();P.clips=P.clips.filter(c=>!sel.has(c.id));sel.clear();after()}
let clipboard=[];
function keys(e){if(e.target.closest('input,select,textarea')&&e.key!=='Escape')return;const mod=e.metaKey||e.ctrlKey;const k=e.key;
 if(k===' '){e.preventDefault();run?stop():start()}else if(k==='Escape'){if(placing){placing=null;renderBrowser();draw()}else if(sel.size){sel.clear();renderInspector();draw()}else close()}
 else if(mod&&(k==='z'||k==='Z')){e.preventDefault();e.shiftKey?redo():undo()}else if(mod&&k==='y'){e.preventDefault();redo()}
 else if(mod&&k==='d'){e.preventDefault();dup()}else if(mod&&k==='c'){clipboard=P.clips.filter(c=>sel.has(c.id)).map(c=>JSON.parse(JSON.stringify(c)))}
 else if(mod&&k==='v'){if(!clipboard.length)return;touch();const b0=Math.min(...clipboard.map(c=>c.start)),ph=posB();const n=clipboard.map(c=>({...c,src:{...c.src},notes:c.notes&&c.notes.map(n=>n.slice()),id:newId(),start:ph+(c.start-b0)}));P.clips.push(...n);sel=new Set(n.map(c=>c.id));after()}
 else if(mod&&k==='a'){e.preventDefault();sel=new Set(P.clips.map(c=>c.id));renderInspector();draw()}
 else if(k==='Delete'||k==='Backspace'){e.preventDefault();del()}else if(k==='s'||k==='S'){if(!mod)split()}else if(k==='r'||k==='R'){if(!mod)rec?recStop():recStart()}
 else if(!mod&&(k==='l'||k==='L')){if(e.repeat)return;e.shiftKey?loopSelection():toggleLoop()}else if(k==='m'||k==='M'){const t=P.tracks.find(t=>P.clips.some(c=>sel.has(c.id)&&c.tr===t.id))||P.tracks.find(t=>t.arm);if(t){t.mute=!t.mute;mixUpdate();renderHeads();touch(false)}}
 else if(k==='+'||k==='='){zoomBy(1.4)}else if(k==='-'||k==='_'){zoomBy(1/1.4)}else if(k==='Home'){e.preventDefault();seekBeat(P.loop.on?P.loop.a:0);scrollToPlayhead(true)}
 else if((k==='ArrowLeft'||k==='ArrowRight')&&sel.size){e.preventDefault();touch();const d=(k==='ArrowLeft'?-1:1)*(P.snap||.25)*(e.shiftKey?P.sig:1);for(const c of P.clips)if(sel.has(c.id))c.start=Math.max(0,c.start+d);after()}
 else if((k==='ArrowUp'||k==='ArrowDown')&&sel.size){e.preventDefault();touch();const d=k==='ArrowUp'?-1:1;for(const c of P.clips)if(sel.has(c.id)){const i=P.tracks.findIndex(t=>t.id===c.tr);c.tr=P.tracks[clamp(i+d,0,P.tracks.length-1)].id}after()}}
// ───────── v1.24 セッションビュー（マスを押して鳴らす。列＝トラック、行＝シーン。押すと次の小節の頭から、決めた小節数で繰り返す）─────────
// 鳴らす部品はアレンジと同じ（playClip → トラックの g → エフェクト → パン → 音量 → ミュート）。アレンジの再生とは同時に鳴らさない（片方を始めると、もう片方は止まる）。
// 「● アレンジに録る」：鳴らしたマスを、鳴らした小節の位置のままアレンジのクリップとして書き込む（止めた時にまとめて 1 回の「元に戻す」）。
const SBARS=[1,2,4,8,16],SMAXN=32;let sessOn=false,sessSel=null,S=null,sRecArm=false;
const sd=()=>P.sess||(P.sess={n:8,cells:{}});
const cKey=(t,i)=>t+':'+i,cellLen=c=>b2s(c.bars*P.sig);
const barsFor=sec=>SBARS.find(x=>x>=s2b(sec)/P.sig-.05)||16;
const sCyc=(c,L)=>Object.assign({},c,{len:L==null?cellLen(c):L});
function cellFromClip(c){const x=JSON.parse(JSON.stringify(c));delete x.id;delete x.tr;delete x.start;x.bars=barsFor(c.len);return x}
// マスの音が実際に鳴る長さ（ループでない音は、素材の終わりまで）
function sAvail(c,L){if(c.loop||c.src.t==='notes')return L;const cy=sCyc(c,L),b=c.warp?warpGet(cy):bufs.get(keyOf(c.src));if(!b)return L;const F=c.warp?warpF(cy):1;return Math.max(.02,Math.min(L,(b.duration-(c.off||0)*F)/Math.pow(2,(c.st||0)/12)))}
const sBeat=t=>s2b(t-S.t0);
function sClock(){ensureAudio();wake();if(run)stop();mixUpdate();if(S)return false;const t0=ctx.currentTime+.06;S={t0,tr:{},drain:[],timer:setInterval(sTick,25),rec:null};if(sRecArm)S.rec={b0:sRecB0(),sb0:0,clips:[]};return true}
const sNextBar=()=>S.t0+b2s(Math.ceil(sBeat(ctx.currentTime+.03)/P.sig-1e-9)*P.sig);
const sRecB0=()=>Math.max(0,Math.round(P.playhead/P.sig)*P.sig);
// list：[[トラックid, マスのキー（null＝止める）]]。全部を同じ小節の頭で切り替える
async function sLaunch(list){const cs=list.map(([,k])=>k&&sd().cells[k]).filter(Boolean);
 try{await Promise.all(cs.map(async c=>{await loadSrc(c.src);if(c.warp)await warpPrep(sCyc(c))}))}catch(e){setStatus(LL('この音を読み込めませんでした','Could not load this sound'));return}
 const fresh=sClock(),at=fresh?S.t0:sNextBar();
 for(const [t,k] of list){sCut(t,at);if(k&&sd().cells[k])S.tr[t]={t,key:k,start:at,next:at,end:Infinity,v:[],recs:[]}}sTick();sUI()}
function sKill(v,at){const g=v.g.gain,now=ctx.currentTime;try{if(v.at>=at-1e-4){g.cancelScheduledValues(0);g.setValueAtTime(0,now);v.src.stop(now)}else{if(g.cancelAndHoldAtTime)g.cancelAndHoldAtTime(at);else g.cancelScheduledValues(at+1e-4);g.setTargetAtTime(0,at,.006);v.src.stop(at+.06)}}catch(e){}}
// トラック t を時刻 at で止める（そこまでは鳴らし続ける）
function sCut(t,at){const o=S&&S.tr[t];if(!o)return;delete S.tr[t];o.end=Math.min(o.end,at);for(const v of o.v)sKill(v,at);
 if(S.rec)for(const r of o.recs){if(r._T>=at-1e-6){const i=S.rec.clips.indexOf(r);if(i>=0)S.rec.clips.splice(i,1)}else r.len=Math.min(r.len,at-r._T)}
 // 次の発音をすでに予約済みでも、聞こえているマスは切り替え時刻まで残す。
 if(o.start<o.end&&o.end>ctx.currentTime)S.drain.push(o)}
function sTick(){if(!S)return;const now=ctx.currentTime,hor=now+.3;
 for(const st of Object.values(S.tr).concat(S.drain)){const c=sd().cells[st.key],tr=P.tracks.find(x=>x.id===st.t);if(!c||!tr){if(S.tr[st.t]===st)sCut(st.t,now);else st.end=Math.min(st.end,now);continue}
  while(st.next<hor&&st.next<st.end-1e-4){const L=cellLen(c),cy=sCyc(c,L),T=st.next;st.next+=L;
   if(!bufs.has(keyOf(c.src))){loadSrc(c.src).catch(()=>{});continue}if(c.warp&&!warpGet(cy)){warpPrep(cy).catch(()=>{});continue}
   const d=Math.min(L,st.end-T),u=Math.max(0,now-T);if(d-u<=.01)continue;const v=playClip(cy,T+u,u,d-u,trackNode(tr).g);if(v){v.at=T;st.v.push(v);if(st.v.length>48)st.v.shift()}
   if(S.rec&&sBeat(T)>=S.rec.sb0-1e-6){const r=JSON.parse(JSON.stringify(cy));delete r.bars;Object.assign(r,{id:newId(),tr:st.t,start:S.rec.b0+sBeat(T)-S.rec.sb0,len:Math.min(d,sAvail(c,L)),_T:T});S.rec.clips.push(r);st.recs.push(r);if(st.recs.length>8)st.recs.shift()}}}
 S.drain=S.drain.filter(st=>st.end>now);
 if(!Object.keys(S.tr).length&&!S.drain.length){sRecEnd();clearInterval(S.timer);S=null}sUI()}
function sStop(t){if(!S||!S.tr[t])return;sCut(t,sNextBar());sUI()}
function sStopAll(){if(!S)return;const at=sNextBar();for(const t of Object.keys(S.tr))sCut(t,at);sUI()}
// すぐに全部止める（アレンジの再生を始めた時・閉じた時）
function sHalt(){if(!S)return;const now=ctx.currentTime;for(const st of Object.values(S.tr).concat(S.drain)){for(const v of st.v)sKill(v,now);st.end=Math.min(st.end,now)}sRecEnd();clearInterval(S.timer);S=null;sUI()}
function sScene(i){const D=sd();sLaunch(P.tracks.map(t=>[t.id,D.cells[cKey(t.id,i)]?cKey(t.id,i):null]))}
const sRecOn=()=>!!(S&&S.rec)||sRecArm;
function sRecToggle(){if(sRecOn()){sRecArm=false;sRecEnd();sUI();return}sRecArm=true;if(S)S.rec={b0:sRecB0(),sb0:Math.ceil(sBeat(ctx.currentTime+.03)/P.sig-1e-9)*P.sig,clips:[]};
 sUI();setStatus(LL('アレンジに録っています。マスを押して演奏し、もう一度 ● で止めます','Recording to the arrangement. Launch slots, then press ● again to stop'))}
function sRecEnd(){sRecArm=false;const r=S&&S.rec;if(!r)return;S.rec=null;const now=ctx.currentTime,cs=r.clips.filter(c=>c._T<now-1e-3);
 for(const c of cs){c.len=Math.min(c.len,now-c._T);delete c._T}if(!cs.length){setStatus(LL('アレンジに録れたものはありません','Nothing was recorded to the arrangement'));return}
 touch();P.clips.push(...cs);P.playhead=Math.ceil(Math.max(...cs.map(clipEndB))/P.sig-1e-6)*P.sig;after();setStatus(LX('アレンジに録りました：'+cs.length+' 個のクリップ','Recorded to the arrangement: '+cs.length+' clips'))}
// マスに音を置く
async function sFill(t,i,s){if(s.t==='notes'){setStatus(LL('打ち込みは、アレンジで音符を書いてから「▦ セッションへ」で送ってください','Write notes in the arrangement, then send the clip with “▦ To session”'));return}
 try{const src=await resolveSrc(s),b=await loadSrc(src);const x=src.clip||{};delete src.clip;const c={src,off:0,gain:1,fi:.005,fo:.03,loop:false,rev:false,st:0,...x};c.len=x.len||Math.min(b.duration,600);c.bars=barsFor(c.len);
  touch();sd().cells[cKey(t,i)]=c;sessSel=cKey(t,i);after();setStatus(LL('置きました。マスを押すと次の小節から鳴ります','Placed. Tap the slot to play it from the next bar'))}catch(e){setStatus(LL('この音を読み込めませんでした','Could not load this sound'))}}
function sFreeScene(t){const D=sd();for(let i=0;i<SMAXN;i++)if(!D.cells[cKey(t,i)]){if(i>=D.n)D.n=i+1;return i}return -1}
function sPlaceFirst(s){const tr=P.tracks.find(t=>t.arm)||P.tracks[0];if(!tr)return;const i=sFreeScene(tr.id);if(i<0){setStatus(LL('空いているマスがありません','No free slot'));return}sFill(tr.id,i,s)}
function clipToSess(c){const i=sFreeScene(c.tr);if(i<0){setStatus(LL('空いているマスがありません','No free slot'));return}touch();sd().cells[cKey(c.tr,i)]=cellFromClip(c);sessSel=cKey(c.tr,i);after();setStatus(LX('セッションのシーン '+(i+1)+' に送りました','Sent to session scene '+(i+1)))}
function cellToArr(k){const c=sd().cells[k];if(!c)return;const t=k.split(':')[0],L=cellLen(c),x=JSON.parse(JSON.stringify(c));delete x.bars;touch();const n={...x,id:newId(),tr:t,start:sRecB0(),len:sAvail(c,L)};P.clips.push(n);sel=new Set([n.id]);after();setStatus(LL('アレンジの再生位置に置きました','Placed at the arrangement playhead'))}
function cellTap(t,i){const k=cKey(t,i),c=sd().cells[k];
 if(placing){const s=placing;placing=null;renderBrowser();sFill(t,i,s);return}
 if(!c){sessSel=null;renderInspector();renderSess();setStatus(LL('下の一覧から音を選んで、このマスを押すと置けます','Pick a sound below, then tap this slot to place it'));return}
 sessSel=k;for(const b of root.querySelectorAll('.dawCell'))b.classList.toggle('sel',b.dataset.key===k);renderInspector();sLaunch([[t,k]])}
function sessToggle(on){sessOn=on==null?!sessOn:!!on;root.classList.toggle('sessOn',sessOn);$('dawSessBtn').setAttribute('aria-pressed',String(sessOn));renderSess();renderInspector();if(!sessOn){resize();draw()}}
function renderSess(){const box=$('dawSess');if(!box||!sessOn)return;box.textContent='';const D=sd();
 const bar=E('div',{class:'dawSessBar'},
  E('button',{type:'button',class:'dawBtn dawWide',id:'dawSessStop',text:LL('■ 全部止める','■ Stop all'),onclick:sStopAll}),
  E('button',{type:'button',class:'dawBtn dawWide dawSessRec',id:'dawSessRec','aria-pressed':String(sRecOn()),text:LL('● アレンジに録る','● Record to arrangement'),onclick:sRecToggle}),
  E('span',{class:'micro dawSessHint',text:LL('マスを押すと、次の小節の頭から鳴ります','Slots start at the next bar')}));
 const g=E('div',{class:'dawSessGrid',role:'grid','aria-label':LL('セッション','Session'),style:'--nt:'+P.tracks.length});
 g.append(E('div',{class:'dawSCorner'}));for(const t of P.tracks)g.append(E('div',{class:'dawSTh',style:'--tc:'+t.color,'data-i18n-skip':true,text:t.name}));
 for(let i=0;i<D.n;i++){g.append(E('button',{type:'button',class:'dawSScene','data-scene':String(i),'aria-label':LX('シーン '+(i+1)+' を鳴らす','Launch scene '+(i+1)),onclick:()=>sScene(i)},'▶',E('span',{'data-i18n-skip':true,text:String(i+1)})));
  for(const t of P.tracks){const k=cKey(t.id,i),c=D.cells[k];
   g.append(E('button',{type:'button',class:'dawCell'+(c?' has':'')+(sessSel===k?' sel':''),'data-key':k,style:'--tc:'+t.color,'aria-label':c?srcName(c.src):LL('空きのマス','Empty slot'),onclick:()=>cellTap(t.id,i)},
    c?E('span',{class:'dawCellN','data-i18n-skip':true,text:srcName(c.src)}):E('span',{class:'dawCellE',text:'＋'}),c?E('span',{class:'dawCellB','data-i18n-skip':true,text:c.bars+LX(' 小節',c.bars>1?' bars':' bar')+(c.loop?' ⟲':'')+(c.warp?' ⏱':'')}):null,c?E('i',{class:'dawCellP'}):null))}}
 g.append(E('button',{type:'button',class:'dawSScene dawSAdd',id:'dawSessAdd',text:'＋','aria-label':LL('シーンを足す','Add scene'),disabled:D.n>=SMAXN||undefined,onclick:()=>{touch();sd().n=Math.min(SMAXN,sd().n+1);after()}}));
 for(const t of P.tracks)g.append(E('button',{type:'button',class:'dawSStop','data-tr':t.id,'aria-label':LL('このトラックを止める','Stop this track'),text:'■',onclick:()=>sStop(t.id)}));
 box.append(bar,E('div',{class:'dawSessWrap'},g));sUI()}
function sUI(){if(!root||!sessOn)return;const box=$('dawSess');if(!box)return;const now=ctx?ctx.currentTime:0,act={},q={},on=new Set();
 if(S){for(const st of S.drain)if(now>=st.start&&now<st.end){act[st.key]=st;on.add(st.t)}for(const st of Object.values(S.tr)){if(now>=st.start){act[st.key]=st;on.add(st.t)}else q[st.key]=st}}
 for(const b of box.querySelectorAll('.dawCell')){const k=b.dataset.key,a=act[k],c=sd().cells[k];b.classList.toggle('on',!!a);b.classList.toggle('q',!!q[k]);if(a&&c){const L=cellLen(c);b.style.setProperty('--p',(((now-a.start)%L+L)%L/L).toFixed(3))}}
 for(const b of box.querySelectorAll('.dawSStop'))b.classList.toggle('on',on.has(b.dataset.tr));const rb=$('dawSessRec');if(rb)rb.setAttribute('aria-pressed',String(sRecOn()))}
function sessInspector(box){const k=sessSel,c=k&&sd().cells[k];
 if(!c){box.append(E('p',{class:'micro',text:LL('下の一覧で音を押してからマスを押すと置けます。置いたマスを押すと次の小節から繰り返し鳴ります。左の ▶ で、その行（シーン）を全部いっしょに鳴らします。','Tap a sound below, then a slot to place it. Tap a filled slot to loop it from the next bar. ▶ on the left launches the whole row (scene).')}));return}
 const t=k.split(':')[0],tr=P.tracks.find(x=>x.id===t);
 const ch=f=>{touch();f();if(c.warp)warpPrep(sCyc(c)).catch(()=>{});after()};
 const mk=(lab,get,set,min,max,step,show)=>{const o=E('output',{'data-i18n-skip':true,text:show(get())});return E('label',{class:'dawNum'},E('span',{text:lab}),E('input',{type:'range',min:String(min),max:String(max),step:String(step),value:String(get()),'aria-label':lab,oninput:e=>{set(Number(e.target.value));o.textContent=show(get())},onchange:()=>{touch();if(c.warp)warpPrep(sCyc(c)).catch(()=>{})}}),o)};
 const seg=E('div',{class:'dawSegs',role:'group','aria-label':LL('小節数','Bars')},E('span',{class:'micro',text:LL('小節','Bars')}));
 for(const b of SBARS)seg.append(E('button',{type:'button',class:'dawBtn','aria-pressed':String(c.bars===b),'data-bars':String(b),text:String(b),onclick:()=>ch(()=>{c.bars=b})}));
 const nt=c.src.t==='notes';
 box.append(E('div',{class:'dawInsHead'},E('strong',{text:srcName(c.src),'data-i18n-skip':true}),E('span',{class:'micro','data-i18n-skip':true,text:(tr?tr.name:'')+' · '+LX('シーン ','Scene ')+(Number(k.split(':')[1])+1)})),seg,
  E('div',{class:'dawInsGrid'},mk(LL('音量','Volume'),()=>Math.round((c.gain??1)*100),v=>c.gain=v/100,0,200,1,v=>v+'%'),mk(LL('ピッチ','Pitch'),()=>c.st||0,v=>c.st=v,-24,24,1,v=>(v>0?'+':'')+v+' st')),
  E('div',{class:'dawInsBtns'},...[
   nt?null:E('button',{type:'button',class:'dawBtn dawWide','aria-pressed':String(!!c.loop),text:LL('⟲ ループ','⟲ Loop'),onclick:()=>ch(()=>{c.loop=!c.loop})}),
   nt?null:E('button',{type:'button',class:'dawBtn dawWide dawWarpBtn','aria-pressed':String(!!c.warp),text:LL('⏱ テンポに合わせる','⏱ Fit to tempo'),onclick:()=>ch(()=>{if(c.warp)delete c.warp;else c.warp={bpm:P.bpm}})}),
   nt?null:E('button',{type:'button',class:'dawBtn dawWide','aria-pressed':String(!!c.rev),text:LL('⇄ 逆再生','⇄ Reverse'),onclick:()=>ch(()=>{c.rev=!c.rev})}),
   E('button',{type:'button',class:'dawBtn dawWide',id:'dawCellToArr',text:LL('→ アレンジへ','→ To arrangement'),onclick:()=>cellToArr(k)}),
   E('button',{type:'button',class:'dawBtn dawWide dawDanger',id:'dawCellDel',text:LL('削除','Delete'),onclick:()=>{if(S&&S.tr[t]&&S.tr[t].key===k)sCut(t,ctx.currentTime);touch();delete sd().cells[k];sessSel=null;after()}})].filter(Boolean)))}
// ───────── 開く・閉じる ─────────
let lastFocus=null;
// v1.04 DAWW は PRO の機能（オーナー 2026-12-04）。年末の全機能無料開放（open）・管理者・テスト版（beta）でも使える。
function dawAllowed(){let p='beta';try{p=window.sawwEntitlement?window.sawwEntitlement.plan:'beta'}catch(e){}return p==='pro'||p==='admin'||p==='beta'||p==='open'}
function dawNeedPro(){const n=$('dawLockNote');if(n){n.hidden=false}try{const a=$('planAccount')||$('plansSection');if(a)a.scrollIntoView({behavior:'smooth',block:'center'})}catch(e){}}
async function openDaw(){if(!dawAllowed()){dawNeedPro();return}build();if(!P.loaded){try{const last=localStorage.getItem('saww.daw.last');const x=last&&await idb('projects','get',last);if(x)P=Object.assign(blank(),x)}catch(e){}P.loaded=true}
 lastFocus=document.activeElement;open=true;root.hidden=false;document.documentElement.classList.add('dawOpen');await refreshMine();refreshShelves();renderAll();for(const c of P.clips)loadSrc(c.src).catch(()=>{});setTimeout(()=>$('dawPlay').focus(),30)}
function close(){if(!root)return;stop();sHalt();save();open=false;root.hidden=true;document.documentElement.classList.remove('dawOpen');if(lastFocus&&lastFocus.focus)lastFocus.focus()}
document.addEventListener('saww:lang',()=>{if(root&&open)renderAll()});
// 入口：スタジオの欄に「DAWW」を置く
function launcher(){const st=$('studioGroup');if(!st||$('dawLauncher'))return;const card=E('section',{class:'dawLauncher',id:'dawLauncher'},
 E('div',{class:'dawLTxt'},E('strong',{text:'DAWW — 並べて、重ねて、曲にする'}),E('span',{class:'dawProTag',text:'PRO'}),E('p',{class:'micro',text:'自然の録音・楽器・ルーパー・いま鳴っている音を録ったものを、トラックに並べて編集し、WAV で書き出します。'})),
 E('button',{type:'button',class:'dawOpenBtn',id:'dawOpen',text:'DAWW を開く',onclick:openDaw}),E('p',{class:'micro dawLockNote',id:'dawLockNote',hidden:true,text:'DAWW は PRO で使えます。'}));const lead=st.querySelector('.groupLead');(lead||st.firstElementChild).after(card)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',launcher);else launcher();
try{if(new URLSearchParams(location.search).get('open')==='daw')setTimeout(openDaw,700)}catch(e){}
window.__daw={open:openDaw,close,active:()=>!!run||!!rec,state:()=>P,play:()=>start(),stop,record:recStart,recStop,add:async(s,trIndex,beat)=>{const src=await resolveSrc(s);const b=await loadSrc(src);touch();const x=src.clip;delete src.clip;const c={id:newId(),tr:P.tracks[trIndex||0].id,start:beat||0,src,off:0,len:b.duration,gain:1,fi:.01,fo:.03,loop:false,rev:false,st:0,...(x||{})};P.clips.push(c);after();return c.id},
 select:ids=>{sel=new Set(ids);renderInspector();draw()},split,dup,del,undo,redo,exportMix,pos:posB,save,_tick:()=>tick(),zoom:zoomBy,keys,pads:()=>typeof smp!=='undefined'?smp.pads:null,fxCatalog,fxTrack:id=>{fxTrack=id;sel.clear();renderHeads();renderInspector()},autoTrack:(id,k)=>{autoTrack=id;if(k)autoParam=k;fxTrack=null;sel.clear();renderHeads();renderInspector();draw()},autoAt,kindName,setLt:v=>{P.lt=v},stretch:async(a,F,sr)=>Array.from((await wsola([Float32Array.from(a)],F,sr))[0]),warpReady:()=>Promise.all(P.clips.filter(c=>c.warp).map(warpPrep)).then(()=>true),trackGain:id=>{const n=tn.get(id);return n?n.av.gain.value:null},toSampler:clipToSampler,shelves:refreshShelves,
 sess:()=>({data:sd(),on:sessOn,sel:sessSel,running:!!S,t0:S?S.t0:null,tracks:S?Object.values(S.tr).map(x=>({t:x.t,key:x.key,start:x.start})):[],drain:S?S.drain.length:0,rec:S&&S.rec?S.rec.clips.length:null,now:ctx?ctx.currentTime:0}),sessView:sessToggle,sessFill:(ti,i,s)=>sFill(P.tracks[ti].id,i,s),sessLaunch:(ti,i)=>sLaunch([[P.tracks[ti].id,cKey(P.tracks[ti].id,i)]]),sessScene:sScene,sessStop:ti=>sStop(P.tracks[ti].id),sessStopAll:sStopAll,sessRec:sRecToggle,sessHalt:sHalt,trackLevel:ti=>{const n=tn.get(P.tracks[ti].id);if(!n)return 0;const x=new Float32Array(n.a.fftSize);n.a.getFloatTimeDomainData(x);let m=0;for(const v of x)m=Math.max(m,Math.abs(v));return m},clipToSess:id=>clipToSess(P.clips.find(c=>c.id===id))};
})();
