/*<ae-shapes>*/
// v1.05 音の形（オーナー 2026-12-05「音の形はすごく受ける」「リールで書ける動画も音の形はいいと思うから、できるようにしといて」）
// いま鳴っている音（マスターの出口）から、1コマごとに形を描くリールのテンプレート3種。音は加工しない。
//  shape-phase … 位相の図：波形を「いま」と「少し前」の2軸で描く線
//  shape-salt  … 塩の模様（クラドニ図形）：その時の主な高さで正方形の板が揺れた時、塩が節に集まる様子の計算（シミュレーション）
//  shape-water … 水面の模様（サイマティクス）：丸い皿の水面の定在波の計算（シミュレーション）
const SHAPE_STYLES=['shape-scene','shape-fractal','shape-phase','shape-salt','shape-water'];
const SHP={f:0,fr:0,on:false,amp:0,trail:null,salt:null,water:null,shown:0};
const SHP_J0={0:[2.4048,5.5201,8.6537,11.7915,14.9309,18.0711,21.2116,24.3525],1:[3.8317,7.0156,10.1735,13.3237,16.4706,19.6159,22.7601,25.9037],2:[5.1356,8.4172,11.6198,14.796,17.9598,21.117,24.2701,27.4206],3:[6.3802,9.761,13.0152,16.2235,19.4094,22.5827,25.7482,28.9084],4:[7.5883,11.0647,14.3725,17.616,20.8269,24.019,27.1991,30.371],5:[8.7715,12.3386,15.7002,18.9801,22.2178,25.4303,28.6266,31.8117],6:[9.9361,13.5893,17.0038,20.3208,23.5861,26.8202,30.0337,33.233],7:[11.0864,14.8213,18.2876,21.6415,24.9349,28.1912,31.4228,34.6371],8:[12.2251,16.0378,19.5545,22.9452,26.2668,29.5457,32.7958,36.0256],9:[13.3543,17.2412,20.807,24.2339,27.5837,30.8854,34.1544,37.4001],10:[14.4755,18.4335,22.047,25.5095,28.8874,32.2119,35.4999,38.7618]};
function shpJa(){return (document.documentElement.lang||'ja').startsWith('ja')}
function shpRand(){return (Math.random()+Math.random()+Math.random()-1.5)*2}
const SA={freq:null,wave:null,peakHz:0,rmsDb:-120};
function shpListen(){SHP.on=false;SHP.amp=0;if(!analyser||!ctx)return SHP;const N=analyser.frequencyBinCount;if(!SA.freq||SA.freq.length!==N)SA.freq=new Uint8Array(N);if(!SA.wave||SA.wave.length!==analyser.fftSize)SA.wave=new Float32Array(analyser.fftSize);
 analyser.getByteFrequencyData(SA.freq);analyser.getFloatTimeDomainData(SA.wave);const F=SA.freq,i0=Math.max(3,Math.ceil(150/(ctx.sampleRate/2/N)));let mx=0,mi=0,sum=0;for(let i=i0;i<N;i++){sum+=F[i];if(F[i]>mx){mx=F[i];mi=i}}
 let q=0;for(let i=0;i<SA.wave.length;i++)q+=SA.wave[i]*SA.wave[i];SA.rmsDb=20*Math.log10(Math.sqrt(q/SA.wave.length)+1e-9);SA.peakHz=mi/N*ctx.sampleRate/2;
 const mean=sum/Math.max(1,N-i0);SHP.amp=Math.max(0,Math.min(1.3,(SA.rmsDb+54)/30));SHP.on=SA.rmsDb>-54&&mx>mean*3&&mx>80&&SA.peakHz>40;
 if(SHP.on){const hz=SA.peakHz;SHP.f=SHP.f?SHP.f*.6+hz*.4:hz;SHP.fr=SHP.fr?Math.exp(Math.log(SHP.fr)*.993+Math.log(hz)*.007):hz}return SHP}
function shpBg(c){c.globalCompositeOperation='source-over';c.globalAlpha=1;const g=c.createRadialGradient(REEL_W/2,900,60,REEL_W/2,900,1200);g.addColorStop(0,'#0b1214');g.addColorStop(1,'#020404');c.fillStyle=g;c.fillRect(0,0,REEL_W,REEL_H)}
function shpLabel(c,txt,y){c.save();c.font='500 26px '+REEL_SANS;c.fillStyle='rgba(230,230,224,.78)';c.textAlign='center';c.fillText(txt,REEL_W/2,y);c.restore()}
// ── 位相の図 ──
function shpPhase(c,v){const S=SHP;if(!S.trail){S.trail=document.createElement('canvas');S.trail.width=S.trail.height=1000}const tc=S.trail.getContext('2d');
 tc.globalCompositeOperation='source-over';tc.fillStyle='rgba(0,0,0,'+(reelCalm?.22:.32)+')';tc.fillRect(0,0,1000,1000);
 const w=SA.wave;if(w&&w.length){const sr=(ctx&&ctx.sampleRate)||48000,f0=Math.max(60,Math.min(4000,S.f||220)),tau=Math.max(3,Math.min(w.length>>2,Math.round(sr/(4*f0))));
  let pk=1e-4;for(let i=0;i<w.length;i++){const a=Math.abs(w[i]);if(a>pk)pk=a}S.env=Math.max(pk,(S.env||pk)*.93+pk*.07);const g=.9/Math.max(S.env,.01),sq=x=>x/(1+.35*Math.abs(x));
  tc.globalCompositeOperation='lighter';tc.lineWidth=2.2;tc.strokeStyle='hsla('+((190+v.t*6)%360)+',85%,62%,'+(.55+.45*Math.min(1,S.amp)).toFixed(3)+')';tc.beginPath();
  for(let i=tau;i<w.length;i++){const x=500+sq(w[i]*g)*400,y=500-sq(w[i-tau]*g)*400;i===tau?tc.moveTo(x,y):tc.lineTo(x,y)}tc.stroke()}
 c.save();c.globalCompositeOperation='lighter';c.filter='blur(10px)';c.globalAlpha=.7;c.drawImage(S.trail,130,270,820,820);c.filter='none';c.globalAlpha=1;c.drawImage(S.trail,130,270,820,820);c.restore()}
// ── 塩の模様（クラドニ図形） ──
function shpSaltInit(){const N=24000,p=new Float32Array(N*2);for(let i=0;i<N*2;i++)p[i]=Math.random();const m=[];for(let n=1;n<16;n++)for(let k=0;k<n;k++)for(const s of [1,-1])m.push([n*n+k*k,n,k,s]);m.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
 const R=360,cv=document.createElement('canvas');cv.width=cv.height=R;return {N,p,G:256,cache:new Map(),modes:m,cur:null,cand:null,candT:0,R,cv,cx:cv.getContext('2d'),img:cv.getContext('2d').createImageData(R,R),cnt:new Uint16Array(R*R),hz:0}}
function shpSaltField(S,md){const key=md.join(',');let f=S.cache.get(key);if(f)return f;const G=S.G,az=new Float32Array(G*G),gx=new Float32Array(G*G),gy=new Float32Array(G*G),n=md[1],m=md[2],s=md[3];let mx=1e-9;
 for(let y=0;y<G;y++)for(let x=0;x<G;x++){const u=x/(G-1),q=y/(G-1),z=Math.abs(Math.cos(n*Math.PI*u)*Math.cos(m*Math.PI*q)+s*Math.cos(m*Math.PI*u)*Math.cos(n*Math.PI*q));az[y*G+x]=z;if(z>mx)mx=z}
 for(let i=0;i<G*G;i++)az[i]/=mx;for(let y=0;y<G;y++)for(let x=0;x<G;x++){const i=y*G+x;gx[i]=(az[y*G+Math.min(G-1,x+1)]-az[y*G+Math.max(0,x-1)])*G/2;gy[i]=(az[Math.min(G-1,y+1)*G+x]-az[Math.max(0,y-1)*G+x])*G/2}
 f={az,gx,gy};if(S.cache.size>40)S.cache.clear();S.cache.set(key,f);return f}
function shpPickMode(S,list,target,t,hold){let best=list[0],bd=1e9;for(const q of list){const d=Math.abs(q[0]-target);if(d<bd){bd=d;best=q}}
 if(!S.cur){S.cur=best;return}if(best===S.cur||Math.abs(target-S.cur[0])<S.cur[0]*.15){S.cand=null;return}if(best!==S.cand){S.cand=best;S.candT=t;return}if(t-S.candT>hold){S.cur=best;S.cand=null;S.hz=SHP.f}}
function shpSaltUpdate(v){const S=SHP.salt||(SHP.salt=shpSaltInit()),H=SHP;if(H.on&&H.fr){shpPickMode(S,S.modes,110*H.f/H.fr,v.t,.6);if(!S.hz)S.hz=H.f}
 if(S.cur){const F=shpSaltField(S,S.cur),G=S.G,p=S.p,amp=H.on?Math.min(1.3,H.amp+.15):.03*H.amp,k=Math.sqrt(Math.min(2,Math.max(.3,v.dt*30)));
  for(let it=0;it<4;it++)for(let i=0;i<S.N;i++){let x=p[2*i],y=p[2*i+1];const ix=Math.min(G-1,Math.max(0,(x*(G-1))|0)),iy=Math.min(G-1,Math.max(0,(y*(G-1))|0)),j=iy*G+ix,z=F.az[j],st=.02*amp*z*k;
   x+=shpRand()*st-.00018*amp*F.gx[j];y+=shpRand()*st-.00018*amp*F.gy[j];x=Math.abs(x);y=Math.abs(y);x=1-Math.abs(1-x);y=1-Math.abs(1-y);p[2*i]=x;p[2*i+1]=y}}return S}
// 塩の粒を S.cv に描く。bg=[r,g,b]（板の色）、fg=[r,g,b]（塩の色）、k＝濃さ
function shpSaltPaint(S,bg,fg,k){const R=S.R,cnt=S.cnt,d=S.img.data;cnt.fill(0);for(let i=0;i<S.N;i++){const x=(S.p[2*i]*(R-1))|0,y=(S.p[2*i+1]*(R-1))|0;cnt[y*R+x]++}
 for(let i=0;i<R*R;i++){const a=1-Math.exp(-cnt[i]*k),o=i*4;d[o]=bg[0]+(fg[0]-bg[0])*a;d[o+1]=bg[1]+(fg[1]-bg[1])*a;d[o+2]=bg[2]+(fg[2]-bg[2])*a;d[o+3]=255}S.cx.putImageData(S.img,0,0)}
function shpSalt(c,v){const S=shpSaltUpdate(v);shpSaltPaint(S,[26,28,32],[248,244,232],1.1);
 const X=150,Y=300,W=780;c.save();c.imageSmoothingEnabled=true;c.drawImage(S.cv,X,Y,W,W);c.strokeStyle='rgba(150,152,160,.7)';c.lineWidth=2;c.strokeRect(X-1,Y-1,W+2,W+2);c.fillStyle='#4a4d55';c.beginPath();c.arc(X+W/2,Y+W/2,7,0,6.2832);c.fill();
 if(S.hz){c.font='600 30px '+REEL_MONO;c.fillStyle='rgba(220,220,214,.85)';c.textAlign='right';c.fillText(Math.round(S.hz).toLocaleString('en-US')+' Hz',X+W,Y+W+44)}c.restore();
 shpLabel(c,shpJa()?'塩の模様 · 計算で再現（シミュレーション）':'Salt on a vibrating plate · simulation',Y-28)}
// ── 景色に重ねる（v1.06・オーナー 2026-12-06「この動画の感じ良い」×4本「sae内のリールでも同等のクオリティのリールが書き出せるようにして」）
// 1枚の景色（自分の画像 → 内蔵の CC0 の景色 → 鳴っている生き物の写真の順）に、いま鳴っている音の高さで計算した塩の模様を、光としてうっすらにじませる。
// 声が強いほど模様がはっきりし、止むと景色に溶ける。暖かい色・周辺を少し落とす・フィルムの粒。大きな文字は出さない（クレジットだけ小さく）。
const SHP_SCENES=[];// 内蔵の景色：{src, credit}。build/wire_v106_scene.py が assets/app/scenes/ から入れる
let shpSceneIdx=0;
function shpScenePick(){const RI=window.__reelImg;if(!RI)return null;const b=RI.bg();if(b&&b.img&&b.img.ok)return {img:b.img.img,credit:b.user?'':b.credit};
 if(SHP_SCENES.length){const s=SHP_SCENES[shpSceneIdx%SHP_SCENES.length];const e=RI.canvasImage(s.src);if(e.ok)return {img:e.img,credit:s.credit}}
 const n=typeof reelNowPlaying==='function'?reelNowPlaying()[0]:null;const ph=n?RI.subj(n.id||(n.r&&n.r.id)):null;if(ph&&ph.e&&ph.e.ok)return {img:ph.e.img,credit:ph.credit||(ph.p?(ph.p.author+' · '+ph.p.license):'')};return null}
function shpGrain(){if(!SHP.grain){SHP.grain=[];for(let k=0;k<4;k++){const cv=document.createElement('canvas');cv.width=270;cv.height=480;const g=cv.getContext('2d'),im=g.createImageData(270,480),d=im.data;for(let i=0;i<d.length;i+=4){const v=128+(Math.random()+Math.random()+Math.random()-1.5)*70;d[i]=d[i+1]=d[i+2]=v;d[i+3]=255}g.putImageData(im,0,0);SHP.grain.push(cv)}}return SHP.grain[(SHP.gi=(SHP.gi||0)+1)%4]}
function shpScene(c,v){const H=SHP,S=shpSaltUpdate(v);shpSaltPaint(S,[0,0,0],[255,236,196],1.8);
 H.lit=(H.lit||0)+(((H.on?Math.min(1,H.amp):0)-(H.lit||0))*.06);const sc=shpScenePick(),t=v.t;
 c.save();c.globalCompositeOperation='source-over';c.globalAlpha=1;c.fillStyle='#0b0d0b';c.fillRect(0,0,REEL_W,REEL_H);
 if(sc)window.__reelImg.cover(c,sc.img,0,0,REEL_W,REEL_H,1.04+.012*Math.sin(t*.21));
 // 暖かい色と周辺減光
 c.globalCompositeOperation='soft-light';c.fillStyle='rgba(255,170,90,.32)';c.fillRect(0,0,REEL_W,REEL_H);
 c.globalCompositeOperation='multiply';const vg=c.createRadialGradient(REEL_W/2,REEL_H*.48,REEL_H*.2,REEL_W/2,REEL_H*.5,REEL_H*.72);vg.addColorStop(0,'rgba(255,255,255,1)');vg.addColorStop(1,'rgba(70,60,50,1)');c.fillStyle=vg;c.fillRect(0,0,REEL_W,REEL_H);
 // 模様：音が強いほどはっきり。周りはぼかして景色に溶かす
 if(!H.mask){H.mask=document.createElement('canvas');H.mask.width=H.mask.height=720}const m=H.mask.getContext('2d');m.globalCompositeOperation='source-over';m.clearRect(0,0,720,720);m.imageSmoothingEnabled=true;m.drawImage(S.cv,0,0,720,720);
 m.globalCompositeOperation='destination-in';const rg=m.createRadialGradient(360,360,120,360,360,360);rg.addColorStop(0,'rgba(0,0,0,1)');rg.addColorStop(1,'rgba(0,0,0,0)');m.fillStyle=rg;m.fillRect(0,0,720,720);
 const D=REEL_W*1.25,X=(REEL_W-D)/2,Y=REEL_H*.52-D/2,a=.2+.75*H.lit;c.globalCompositeOperation='screen';c.filter='blur(10px)';c.globalAlpha=a*.7;c.drawImage(H.mask,X,Y,D,D);c.filter='none';c.globalAlpha=a;c.drawImage(H.mask,X,Y,D,D);
 // フィルムの粒
 c.globalCompositeOperation='overlay';c.globalAlpha=.10;c.imageSmoothingEnabled=false;c.drawImage(shpGrain(),0,0,REEL_W,REEL_H);c.imageSmoothingEnabled=true;
 c.restore();
 // 小さなクレジットだけ（下の端）
 const n=typeof reelNowPlaying==='function'?reelNowPlaying()[0]:null,rec=n?((n.r.author||'')+' · '+(n.r.license||'')):'';
 c.save();c.globalCompositeOperation='source-over';c.globalAlpha=1;const g=c.createLinearGradient(0,REEL_H-260,0,REEL_H);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,REEL_H-260,REEL_W,260);
 c.font='20px '+REEL_MONO;c.fillStyle='rgba(235,228,214,.78)';const y0=REEL_SAFE.y1-70;
 const L1=(shpJa()?'音：':'Sound: ')+(n?(n.r.jp||n.en||'')+(rec?' — '+rec:''):''),L2=(sc&&sc.credit?(shpJa()?'景色：':'Scene: ')+sc.credit+' · ':'')+(shpJa()?'模様は音から計算（シミュレーション）':'Pattern computed from the sound (simulation)');
 c.fillText(reelFit(c,L1,960),60,y0);c.fillText(reelFit(c,L2,960),60,y0+30);c.restore()}
// ── 水面の模様（サイマティクス） ──
function shpBessel(n,x){let s=0;const K=40;for(let i=0;i<K;i++){const t=(i+.5)/K*Math.PI;s+=Math.cos(n*t-x*Math.sin(t))}return s/K}
function shpWaterInit(){const m=[];for(let n=0;n<=10;n++)for(let k=1;k<8;k++)m.push([SHP_J0[n][k],n,k]);m.sort((a,b)=>a[0]-b[0]);const G=180,cv=document.createElement('canvas');cv.width=cv.height=G;
 const Rr=new Float32Array(G*G),Th=new Float32Array(G*G);for(let y=0;y<G;y++)for(let x=0;x<G;x++){const u=x/(G-1)*2-1,q=y/(G-1)*2-1;Rr[y*G+x]=Math.hypot(u,q);Th[y*G+x]=Math.atan2(q,u)}
 return {modes:m,G,cv,cx:cv.getContext('2d'),img:cv.getContext('2d').createImageData(G,G),Rr,Th,cache:new Map(),cur:null,prev:null,mix:1,ph:0,amp:0,norm:0,h:new Float32Array(G*G)}}
function shpWaterField(S,md){const key=md[1]+','+md[2];let f=S.cache.get(key);if(f)return f;const G=S.G,a=new Float32Array(G*G),b=new Float32Array(G*G),n=md[1],kz=md[0],off=Math.PI/(2*Math.max(1,n));
 const radial=new Float32Array(256);for(let i=0;i<256;i++)radial[i]=shpBessel(n,kz*i/255);
 for(let i=0;i<G*G;i++){const r=S.Rr[i];if(r>1)continue;const J=radial[Math.min(255,Math.round(r*255))];a[i]=J*Math.cos(n*S.Th[i]);b[i]=J*Math.cos(n*(S.Th[i]+off))}
 f={a,b};if(S.cache.size>30)S.cache.clear();S.cache.set(key,f);return f}
function shpWater(c,v){const S=SHP.water||(SHP.water=shpWaterInit()),H=SHP,G=S.G;const before=S.cur;if(H.on&&H.fr)shpPickMode(S,S.modes,24*Math.pow(H.f/H.fr,2/3),v.t,.25);if(S.cur!==before&&before){S.prev=before;S.mix=0}
 S.amp+=((H.on?Math.min(1.2,H.amp+.1):0)-S.amp)*.15;S.ph+=2*Math.PI*1.6*Math.min(.1,v.dt);S.mix=Math.min(1,S.mix+.08);const h=S.h;h.fill(0);
 if(S.cur){const F=shpWaterField(S,S.cur),cp=Math.cos(S.ph),sp=.35*Math.sin(S.ph),m=S.mix*(.15+S.amp);for(let i=0;i<G*G;i++)h[i]=(F.a[i]*cp+F.b[i]*sp)*m;
  if(S.prev&&S.mix<1){const P=shpWaterField(S,S.prev),m2=(1-S.mix)*(.15+S.amp);for(let i=0;i<G*G;i++)h[i]+=P.a[i]*cp*m2}}
 const d=S.img.data,L=new Float32Array(G*G);let pk=1e-6;const angs=[];for(let k=0;k<12;k++)angs.push([Math.cos(k*Math.PI/6),Math.sin(k*Math.PI/6)]);
 for(let y=1;y<G-1;y++)for(let x=1;x<G-1;x++){const i=y*G+x;if(S.Rr[i]>1)continue;const gx=(h[i+1]-h[i-1])/2,gy=(h[i+G]-h[i-G])/2;let s=0;for(const [ca,sa] of angs){const q=gx*ca+gy*sa;if(q>0)s+=q*q}s=Math.sqrt(s);L[i]=s;if(s>pk)pk=s}
 S.norm=Math.max(pk*.8,S.norm*.97+pk*.03);
 for(let i=0;i<G*G;i++){const o=i*4,r=S.Rr[i];if(r>1){d[o]=d[o+1]=d[o+2]=0;d[o+3]=0;continue}const l=Math.min(1.3,1.25*L[i]/(S.norm||1)),b=.6+.6*(1-r);
  d[o]=Math.min(255,6*b+170*l);d[o+1]=Math.min(255,18*b+220*l);d[o+2]=Math.min(255,36*b+255*l);d[o+3]=255}S.cx.putImageData(S.img,0,0);
 const X=150,Y=300,W=780;c.save();c.imageSmoothingEnabled=true;c.globalCompositeOperation='lighter';c.filter='blur(14px)';c.globalAlpha=.55;c.drawImage(S.cv,X,Y,W,W);c.filter='none';c.globalAlpha=1;c.globalCompositeOperation='source-over';c.drawImage(S.cv,X,Y,W,W);
 c.strokeStyle='rgba(130,140,150,.8)';c.lineWidth=3;c.beginPath();c.arc(X+W/2,Y+W/2,W/2+3,0,6.2832);c.stroke();c.restore();
 shpLabel(c,shpJa()?'水面の模様 · 計算で再現（シミュレーション）':'Water surface · simulation',Y-28)}

// ── フラクタル（v1.06・オーナー 2026-12-06「フラクタル面白い」）：ジュリア集合 z→z²+c。c の向きを主な高さで、半径を音の強さで動かす。
// 216×384 で計算して引き伸ばす（スマホでも軽く）。形は式と音から計算したもの。
function shpFractal(c,v){const H=SHP;if(!H.fr2){const cv=document.createElement('canvas');cv.width=216;cv.height=384;H.fr2={cv,cx:cv.getContext('2d'),img:cv.getContext('2d').createImageData(216,384),p:.5,amp:0,t:0}}
 const F=H.fr2,w=216,h=384,d=F.img.data;if(H.on&&H.fr){const q=Math.log(H.f/H.fr)/Math.log(4)+.5;F.p+=(Math.max(0,Math.min(1,q))-F.p)*.06}F.amp+=((H.on?Math.min(1.2,H.amp):0)-F.amp)*.08;F.t+=Math.min(.1,v.dt);
 const ang=2.1+1.1*F.p+.25*Math.sin(F.t*.45),r=.7685+.03*F.amp,cr=r*Math.cos(ang),ci=r*Math.sin(ang),zoom=1.45*Math.pow(.82,.5-.5*Math.cos(F.t*.45)),rot=.15*Math.sin(F.t*.45),cs=Math.cos(rot),sn=Math.sin(rot),N=64,hb=(.08*F.t/14+.15*F.amp)%1;
 for(let y=0;y<h;y++){const Y=(y/(h-1)*2-1);for(let x=0;x<w;x++){const X=(x/(w-1)*2-1)*(w/h);let zr=(X*cs-Y*sn)*zoom,zi=(X*sn+Y*cs)*zoom,k=0,m=0;for(;k<N;k++){const zr2=zr*zr,zi2=zi*zi;m=zr2+zi2;if(m>16)break;zi=2*zr*zi+ci;zr=zr2-zi2+cr}
  const o=(y*w+x)*4;if(k>=N){d[o]=d[o+1]=d[o+2]=6;d[o+3]=255;continue}const vv=(k+1-Math.log2(Math.log(m)/2+1e-9))/N,val=Math.pow(Math.max(0,Math.min(1,(vv-.03)*1.7)),.85),hue=(.02+.9*vv+hb)%1,sat=.5+.45*vv;
  const i6=Math.floor(hue*6),f=hue*6-i6,pp=val*(1-sat),qq=val*(1-f*sat),tt=val*(1-(1-f)*sat);let R,G,B;switch(i6%6){case 0:R=val;G=tt;B=pp;break;case 1:R=qq;G=val;B=pp;break;case 2:R=pp;G=val;B=tt;break;case 3:R=pp;G=qq;B=val;break;case 4:R=tt;G=pp;B=val;break;default:R=val;G=pp;B=qq}
  d[o]=R*255;d[o+1]=G*255;d[o+2]=B*255;d[o+3]=255}}
 F.cx.putImageData(F.img,0,0);c.save();c.imageSmoothingEnabled=true;c.globalCompositeOperation='source-over';c.drawImage(F.cv,0,0,REEL_W,REEL_H);c.globalCompositeOperation='lighter';c.filter='blur(18px)';c.globalAlpha=.35;c.drawImage(F.cv,0,0,REEL_W,REEL_H);c.filter='none';c.restore();
 const n=typeof reelNowPlaying==='function'?reelNowPlaying()[0]:null;c.save();c.globalCompositeOperation='source-over';c.globalAlpha=1;c.font='20px '+REEL_MONO;c.fillStyle='rgba(235,228,214,.78)';const y0=REEL_SAFE.y1-70;
 c.fillText(reelFit(c,(shpJa()?'音：':'Sound: ')+(n?(n.r.jp||n.en||'')+' — '+(n.r.author||'')+' · '+(n.r.license||''):''),960),60,y0);c.fillText(reelFit(c,shpJa()?'形は声の高さと強さで式（z→z²+c）を動かして計算':'Shape computed from the pitch and loudness (z→z²+c)',960),60,y0+30);c.restore()}
function shpDraw(c,style,v){if(!SHAPE_STYLES.includes(style))return false;shpListen();if(style==='shape-scene'){shpScene(c,v);return true}if(style==='shape-fractal'){shpFractal(c,v);return true}shpBg(c);
 if(style==='shape-phase'){shpPhase(c,v);shpLabel(c,shpJa()?'音の形 · この音の波そのものを描いています':'The shape of this sound — drawn from its waveform',272)}else if(style==='shape-salt')shpSalt(c,v);else shpWater(c,v);
 c.globalCompositeOperation='source-over';c.globalAlpha=1;vxOverlay(c);return true}
for(const s of SHAPE_STYLES){if(!VX_STYLES.includes(s))VX_STYLES.push(s);if(!REEL_STYLES.includes(s))REEL_STYLES.push(s)}

document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('.tplChip[data-tpl="shape-scene"]');if(b&&b.getAttribute('aria-pressed')==='true')shpSceneIdx++},true);// 選んである「景色」をもう一度押すと、内蔵の景色が次に変わる
window.__shapes={styles:SHAPE_STYLES,draw:()=>reelDraw(),state:()=>({sceneIdx:shpSceneIdx,pick:(()=>{try{const p=shpScenePick();return p?('img'+(p.credit?' credit':'')):'none'}catch(e){return 'err '+e.message}})(),lit:SHP.lit,scenes:SHP_SCENES.length,f:SHP.f,fr:SHP.fr,on:SHP.on,salt:SHP.salt&&SHP.salt.cur,water:SHP.water&&SHP.water.cur})};
/*</ae-shapes>*/
