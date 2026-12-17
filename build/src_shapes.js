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
 // v1.11：音が鳴っていない時は見本の線を薄く描く（オーナー「リールを作るのプリセットの画面が線になるようにして」）。録音から描いたものではないので「見本」と書く
 let idle=!(w&&w.length);if(!idle){let pk=0;for(let i=0;i<w.length;i+=8){const a=Math.abs(w[i]);if(a>pk)pk=a}idle=pk<.004}
 if(idle){tc.globalCompositeOperation='lighter';tc.lineWidth=2;tc.strokeStyle='hsla('+((190+v.t*6)%360)+',80%,64%,.6)';tc.beginPath();const ph=v.t*.35;
  for(let i=0;i<=900;i++){const a=i/900*6.2832*3,x=500+380*(.72*Math.sin(a)+.22*Math.sin(3.02*a+ph)+.06*Math.sin(7.1*a)),y=500-380*(.72*Math.sin(a+1.15)+.2*Math.sin(2.97*a+ph+.6)+.06*Math.cos(6.9*a));i?tc.lineTo(x,y):tc.moveTo(x,y)}tc.stroke()}
 // にじみ：filter の blur は端末によって重いので、小さく縮めてから引き伸ばす（v1.11）
 if(!S.glow){S.glow=document.createElement('canvas');S.glow.width=S.glow.height=100}const gc=S.glow.getContext('2d');gc.globalCompositeOperation='copy';gc.imageSmoothingEnabled=true;gc.drawImage(S.trail,0,0,100,100);
 c.save();c.globalCompositeOperation='lighter';c.imageSmoothingEnabled=true;c.globalAlpha=.85;c.drawImage(S.glow,130,270,820,820);c.globalAlpha=1;c.drawImage(S.trail,130,270,820,820);c.restore();
 if(idle){c.save();c.font='26px '+REEL_SANS;c.fillStyle='rgba(235,230,218,.62)';c.textAlign='center';c.fillText(shpJa()?'見本：音を鳴らすと、その音の線がここに描かれます':'Sample: play a sound and its own line is drawn here',REEL_W/2,1170);c.restore()}}
// ── 塩の模様（クラドニ図形） ──
function shpSaltInit(){const N=24000,p=new Float32Array(N*2);for(let i=0;i<N*2;i++)p[i]=Math.random();const m=[];for(let n=1;n<16;n++)for(let k=0;k<n;k++)for(const s of [1,-1])m.push([n*n+k*k,n,k,s]);m.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
 const R=360,cv=document.createElement('canvas');cv.width=cv.height=R;return {N,p,G:256,cache:new Map(),modes:m,cur:null,cand:null,candT:0,R,cv,cx:cv.getContext('2d'),img:cv.getContext('2d').createImageData(R,R),cnt:new Uint16Array(R*R),hz:0}}
function shpSaltField(S,md){const key=md.join(',');let f=S.cache.get(key);if(f)return f;const G=S.G,az=new Float32Array(G*G),gx=new Float32Array(G*G),gy=new Float32Array(G*G),n=md[1],m=md[2],s=md[3];let mx=1e-9;
 for(let y=0;y<G;y++)for(let x=0;x<G;x++){const u=x/(G-1),q=y/(G-1),z=Math.abs(Math.cos(n*Math.PI*u)*Math.cos(m*Math.PI*q)+s*Math.cos(m*Math.PI*u)*Math.cos(n*Math.PI*q));az[y*G+x]=z;if(z>mx)mx=z}
 for(let i=0;i<G*G;i++)az[i]/=mx;for(let y=0;y<G;y++)for(let x=0;x<G;x++){const i=y*G+x;gx[i]=(az[y*G+Math.min(G-1,x+1)]-az[y*G+Math.max(0,x-1)])*G/2;gy[i]=(az[Math.min(G-1,y+1)*G+x]-az[Math.max(0,y-1)*G+x])*G/2}
 f={az,gx,gy};if(S.cache.size>40)S.cache.clear();S.cache.set(key,f);return f}
// 声の高さ→形（v1.19・2026-12-18 オーナー「音変わってるのに塩の形変わってないことが多い」）
// 前は「同じ候補がしばらく続いたら替える＋15% 以内は替えない」で、揺れる鳴き声では候補が毎回替わり、形がほとんど替わらなかった。
// いまは：直近 5 コマの高さの中央値を、基準の高さ（H.fr）からの半音の差にして、半音 1 つ＝形 1 つずらす。
// いまの形から 0.6 半音以上離れ、いまの形を hold 秒以上見せていたら替える（ちらつき防止）。動画（make_shapes2 の ModePick）と同じ決め方。
function shpPickMode(S,list,midKey,t,hold){const H=SHP;if(!S.ul){const u=[];[...list].sort((a,b)=>a[0]-b[0]).forEach(q=>{if(!u.length||Math.abs(q[0]-u[u.length-1][0])>1e-6)u.push(q)});S.ul=u;let bi=0,bd=1e9;u.forEach((q,i)=>{const d=Math.abs(q[0]-midKey);if(d<bd){bd=d;bi=i}});S.base=bi;S.hist=[]}
 S.hist.push(H.f);if(S.hist.length>5)S.hist.shift();const fs=[...S.hist].sort((a,b)=>a-b)[S.hist.length>>1],st=12*Math.log2(Math.max(30,fs)/H.fr);
 if(!S.cur||(Math.abs(st-S.curSt)>=.6&&t-(S.since||0)>=hold)){const i=Math.max(0,Math.min(S.ul.length-1,S.base+Math.round(st))),nm=S.ul[i];if(nm!==S.cur){S.cur=nm;S.hz=fs;S.kick=t}S.curSt=st;S.since=t}}
function shpSaltUpdate(v){const S=SHP.salt||(SHP.salt=shpSaltInit()),H=SHP;if(H.on&&H.fr){shpPickMode(S,S.modes,110,v.t,.25);if(!S.hz)S.hz=H.f}
 if(S.cur){const F=shpSaltField(S,S.cur),G=S.G,p=S.p,amp=Math.max(H.on?Math.min(1.3,H.amp+.15):.03*H.amp,S.kick&&v.t-S.kick<.5?.9:0),k=Math.sqrt(Math.min(2,Math.max(.3,v.dt*30)));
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
// 景色が歪む（v1.08・オーナー 2026-12-06「画面がサイケに歪む感じ」）：景色の写真を、声で動く流れ（二重のドメインワープ）で液体のように歪ませる。
// 声の強さ＝歪みの大きさ、声の高さ＝うねりの細かさと色のずれ、声の立ち上がり＝中心から広がる波紋。RGB を少しずらし、色相を場所ごとにゆらす。
// WebGL で 540×960 に描いて引き伸ばす。WebGL が使えない端末では、横の帯をずらす簡易版。
const SHP_WARP_FS=`precision mediump float;varying vec2 vUv;uniform sampler2D img;uniform float t,k,st,cs,hs,z,asp,ia;uniform vec4 rip[4];
vec3 hue(vec3 c,float a){const vec3 w=vec3(.57735);float ca=cos(a);return c*ca+cross(w,c)*sin(a)+w*dot(w,c)*(1.-ca);}
void main(){vec2 u=vec2(vUv.x,(1.-vUv.y)*asp);float T=6.2831853;
 vec2 q=vec2(sin(T*k*u.y+2.*t)+.6*sin(T*1.7*k*u.x-3.*t+1.3),sin(T*k*u.x-t+.7)+.6*sin(T*1.3*k*u.y+4.*t));vec2 u2=u+.12*q;
 vec2 d=st*vec2(sin(T*.9*k*u2.y+3.*t)+.35*sin(T*1.6*k*u2.x+5.*t),sin(T*.9*k*u2.x-2.*t+2.1)+.35*sin(T*1.7*k*u2.y-6.*t));
 vec2 cc=vec2(.5,.5*asp);for(int i=0;i<4;i++){float e=rip[i].x;if(e<0.||e>3.)continue;vec2 r=u-cc;float rr=length(r)+1e-4;d+=rip[i].y*.03*exp(-e*1.4)*sin(T*(rr*9.-e*1.6))*exp(-pow((rr-e*.32)/.18,2.))*r/rr;}
 vec2 p=u+d;vec2 g=vec2((p.x-.5)/z+.5,((p.y/asp)-.5)/z+.5);vec2 dd=vec2(d.x,d.y/asp)*cs;
 vec2 tl=vec2(1.)-abs(mod(vec2(g),2.)-1.);vec2 ga=1.-abs(mod(g+dd,2.)-1.),gb=1.-abs(mod(g-dd,2.)-1.);
 vec3 col=vec3(texture2D(img,ga).r,texture2D(img,tl).g,texture2D(img,gb).b);col=hue(col,hs*sin(T*(1.1*u.x+.7*u.y)+2.*t));
 float l=dot(col,vec3(.299,.587,.114));col=mix(vec3(l),col,1.12+.2*ia);vec2 vv=(vUv-.5)/.6;col*=clamp(1.1-.5*dot(vv,vv),.5,1.);gl_FragColor=vec4(col,1.);}`;
function shpWarpGL(){const H=SHP;if(H.wgl!==undefined)return H.wgl;H.wgl=null;try{const cv=document.createElement('canvas');cv.width=540;cv.height=960;const gl=cv.getContext('webgl',{preserveDrawingBuffer:true,premultipliedAlpha:false});if(!gl)return null;
 const sh=(ty,src)=>{const o=gl.createShader(ty);gl.shaderSource(o,src);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(o));return o};
 const pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,'attribute vec2 a;varying vec2 vUv;void main(){vUv=a*.5+.5;gl_Position=vec4(a,0.,1.);}'));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,SHP_WARP_FS));gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw new Error('link');gl.useProgram(pr);
 const bf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,bf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);const al=gl.getAttribLocation(pr,'a');gl.enableVertexAttribArray(al);gl.vertexAttribPointer(al,2,gl.FLOAT,false,0,0);
 const tx=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tx);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 const U={};for(const n of ['t','k','st','cs','hs','z','asp','ia','rip'])U[n]=gl.getUniformLocation(pr,n);
 const tc=document.createElement('canvas');tc.width=720;tc.height=1280;H.wgl={cv,gl,U,tc,tcx:tc.getContext('2d'),src:null}}catch(e){H.wgl=null}return H.wgl}
function shpScene(c,v){const H=SHP,sc=shpScenePick();const dt=Math.min(.1,v.dt||0);
 if(!H.wp)H.wp={amp:0,p:.5,t:0,rip:[],last:0};const W=H.wp;const r=H.on?Math.min(1.2,H.amp):0;
 if(H.on&&H.fr){const q=Math.log(H.f/H.fr)/Math.log(4)+.5;W.p+=(Math.max(0,Math.min(1,q))-W.p)*.06}
 W.amp+=(r-W.amp)*(r>W.amp?.18:.04);W.t+=dt;if(H.on&&r-W.last>.25&&(!W.rip.length||W.t-W.rip[W.rip.length-1][0]>.45))W.rip.push([W.t,Math.min(1,r)]);W.last=r;W.rip=W.rip.filter(q=>W.t-q[0]<3).slice(-4);
 c.save();c.globalCompositeOperation='source-over';c.globalAlpha=1;c.fillStyle='#0b0d0b';c.fillRect(0,0,REEL_W,REEL_H);
 const G=sc?shpWarpGL():null;
 if(G){if(G.src!==sc.img){G.tcx.fillStyle='#000';G.tcx.fillRect(0,0,720,1280);window.__reelImg.cover(G.tcx,sc.img,0,0,720,1280,1.12);const gl=G.gl;gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,G.tc);G.src=sc.img}
  const gl=G.gl,U=G.U,om=2*Math.PI/14;gl.viewport(0,0,540,960);gl.uniform1f(U.t,W.t*om);gl.uniform1f(U.k,.7+1.1*W.p);gl.uniform1f(U.st,.016+.04*W.amp);gl.uniform1f(U.cs,.10+.22*W.amp);
  gl.uniform1f(U.hs,(5+16*W.amp+6*W.p)*Math.PI/90);gl.uniform1f(U.z,1+.03*(1-Math.cos(om*W.t))/2);gl.uniform1f(U.asp,REEL_H/REEL_W);gl.uniform1f(U.ia,W.amp);
  const rp=new Float32Array(16).fill(-1);W.rip.forEach((q,i)=>{rp[i*4]=W.t-q[0];rp[i*4+1]=q[1]});gl.uniform4fv(U.rip,rp);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
  c.imageSmoothingEnabled=true;c.drawImage(G.cv,0,0,REEL_W,REEL_H)}
 else if(sc){// WebGL なし：横の帯を声でずらす
  const N=64,hh=REEL_H/N,amp=(14+70*W.amp),k=.7+1.1*W.p;for(let i=0;i<N;i++){const y=i*hh,dx=amp*Math.sin(i/N*6.283*k*2+W.t*.9)+amp*.4*Math.sin(i/N*6.283*k*5-W.t*1.7);c.save();c.beginPath();c.rect(0,y,REEL_W,hh+1);c.clip();window.__reelImg.cover(c,sc.img,dx,0,REEL_W,REEL_H,1.12);c.restore()}}
 c.restore();
 // 小さなクレジットだけ（下の端）
 const n=typeof reelNowPlaying==='function'?reelNowPlaying()[0]:null,rec=n?((n.r.author||'')+' · '+(n.r.license||'')):'';
 c.save();c.globalCompositeOperation='source-over';c.globalAlpha=1;const g=c.createLinearGradient(0,REEL_H-260,0,REEL_H);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,REEL_H-260,REEL_W,260);
 c.font='20px '+REEL_MONO;c.fillStyle='rgba(235,228,214,.8)';const y0=REEL_SAFE.y1-70;
 const L1=(shpJa()?'音：':'Sound: ')+(n?(n.r.jp||n.en||'')+(rec?' — '+rec:''):''),L2=(sc&&sc.credit?(shpJa()?'景色：':'Scene: ')+sc.credit+' · ':'')+(shpJa()?'歪みは音から計算':'Warp computed from the sound');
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
function shpWater(c,v){const S=SHP.water||(SHP.water=shpWaterInit()),H=SHP,G=S.G;const before=S.cur;if(H.on&&H.fr)shpPickMode(S,S.modes,24,v.t,.25);if(S.cur!==before&&before){S.prev=before;S.mix=0}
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
window.__shapes={styles:SHAPE_STYLES,draw:()=>reelDraw(),state:()=>({sceneIdx:shpSceneIdx,pick:(()=>{try{const p=shpScenePick();return p?('img'+(p.credit?' credit':'')):'none'}catch(e){return 'err '+e.message}})(),lit:SHP.lit,warp:SHP.wp?{amp:SHP.wp.amp,gl:!!SHP.wgl}:null,scenes:SHP_SCENES.length,f:SHP.f,fr:SHP.fr,on:SHP.on,salt:SHP.salt&&SHP.salt.cur,water:SHP.water&&SHP.water.cur})};
/*</ae-shapes>*/
