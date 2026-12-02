// v0.88 ペダルとルーパーの AudioWorklet（index.html では文字列として埋め込み、Blob の URL で読み込む）。
// saww-fx：type ごとに処理を変える。micro（短いループ：速さ・逆再生・つかむ）、memory（過去の音を拾って鳴らす記憶のやまびこ）、glitch（音の立ち上がりでつかむ・崩す）、swell（音の出だしをゆっくり膨らませる）、mel（音の高さを聞き取り、テープ楽器の音色で鳴らし直す）
// saww-cap：入ってきた音をそのまま主スレッドへ送る（ルーパーの録音）
class SawwFx extends AudioWorkletProcessor{
 static get parameterDescriptors(){return [{name:'hold',defaultValue:0,minValue:0,maxValue:1,automationRate:'k-rate'}]}
 constructor(o){super();const p=(o&&o.processorOptions)||{};this.t=p.type;this.c=Object.assign({},p.cfg||{});this.port.onmessage=e=>{Object.assign(this.c,e.data)};const sr=sampleRate;this.sr=sr;this.seed=12345;
  if(this.t==='micro'||this.t==='memory'||this.t==='glitch'){this.N=Math.floor(sr*(p.bufSec||8));this.b=[new Float32Array(this.N),new Float32Array(this.N)];this.w=0;this.u=[0,.5];this.r=[0,0];this.heldW=-1;this.gate=0;this.env=0;this.slow=0;this.until=0;this.spd=1;this.n=0}
  if(this.t==='memory'){this.g=[{pos:0,t:0,len:1,rate:1},{pos:0,t:0,len:1,rate:1},{pos:0,t:0,len:1,rate:1}];this.first=true}
  if(this.t==='swell'){this.env=0;this.g=0;this.quiet=0;this.on=false}
  if(this.t==='mel')this.melInit();
  if(this.t==='fshift'){this.hz=[0,0].map(()=>({x1:[0,0,0,0],x2:[0,0,0,0],y1:[0,0,0,0],y2:[0,0,0,0],u1:[0,0,0,0],u2:[0,0,0,0],v1:[0,0,0,0],v2:[0,0,0,0],d:0}));this.ph=0}
  if(this.t==='envf'){this.ev=[0,0];this.sv=[[0,0],[0,0]]}
  if(this.t==='gate'){this.ev=0;this.g=0;this.hold=0}
  if(this.t==='trans'){this.f=0;this.s=0}
  if(this.t==='fdn')this.fdnInit()
  if(this.t==='crush'){this.acc=0;this.hold=[0,0]}
  if(this.t==='tstop'){this.N=Math.floor(sr*(p.bufSec||12));this.b=[new Float32Array(this.N),new Float32Array(this.N)];this.w=0;this.r=0;this.s=1;this.eng=false}}
 rnd(){this.seed=(this.seed*1664525+1013904223)>>>0;return this.seed/4294967296}
 rd(ch,pos){const N=this.N;pos=((pos%N)+N)%N;const i=Math.floor(pos),f=pos-i,b=this.b[ch];return b[i]*(1-f)+b[(i+1)%N]*f}
 process(inputs,outputs,params){const inp=inputs[0]||[],out=outputs[0];const n=out[0].length,chs=out.length;const ins=[inp[0]||new Float32Array(n),inp[1]||inp[0]||new Float32Array(n)];
  if(this.t==='micro'||this.t==='glitch')this.micro(ins,out,n,chs,params.hold[0]);else if(this.t==='memory')this.memory(ins,out,n,chs);else if(this.t==='swell')this.swell(ins,out,n,chs);else if(this.t==='mel')this.mel(ins,out,n,chs);else if(this.t==='fshift')this.fshift(ins,out,n,chs);else if(this.t==='envf')this.envf(ins,out,n,chs);else if(this.t==='gate')this.gatep(ins,out,n,chs);else if(this.t==='trans')this.trans(ins,out,n,chs);else if(this.t==='fdn')this.fdn(ins,out,n,chs);else if(this.t==='crush')this.crush(ins,out,n,chs);else if(this.t==='tstop')this.tstop(ins,out,n,chs,params.hold[0]);return true}
 // 窓の長さ L のループを2つの読み出しで交互に（sin² で重ねる）。つかんでいない間は書き続ける。u は「書き込み位置からどれだけ後ろか」を窓の中の割合で表す
 micro(ins,out,n,chs,holdP){const c=this.c,sr=this.sr,N=this.N;let L=Math.max(256,Math.min(N-512,Math.floor((c.len||1)*sr))),fb=c.fb||0;
  for(let i=0;i<n;i++){let hold=holdP>.5,s=c.speed==null?1:c.speed;
   if(this.t==='glitch'){const x=Math.abs(ins[0][i])+Math.abs(ins[1][i]);this.env=Math.max(x,this.env*.999);this.slow=this.slow*.9995+x*.0005;const now=this.n;
    if(now>this.until&&this.env>(c.thr||.02)&&this.env>this.slow*(c.ratio||4)){this.until=now+Math.floor((c.sustain||1)*sr);this.heldW=this.w;const pick=[1,-1,2,.5][Math.floor(this.rnd()*4)];this.spd=c.mode===1?pick:1;L=Math.max(256,Math.floor((c.len||.2)*sr))}
    hold=now<this.until;s=this.spd;this.gate+=((hold?1:0)-this.gate)*.004;this.n++}
   let y0=0,y1=0;
   for(let h=0;h<2;h++){let u=this.u[h];const d=64+u*L,pos=(hold&&this.heldW>=0?this.heldW:this.w)-d;const g=Math.sin(Math.PI*u)**2;y0+=this.rd(0,pos)*g;y1+=this.rd(1,pos)*g;
    u+=(hold?-s:(1-s))/L;if(u>=1)u-=1;if(u<0)u+=1;this.u[h]=u}
   if(this.t==='glitch'){y0*=this.gate;y1*=this.gate}
   if(!hold){this.b[0][this.w]=ins[0][i]+fb*y0;this.b[1][this.w]=ins[1][i]+fb*y1;this.w=(this.w+1)%N;this.heldW=-1}else if(this.heldW<0)this.heldW=this.w;
   out[0][i]=y0;if(chs>1)out[1][i]=y1}}
 // 記憶のやまびこ：ずっと録り続け、3つの読み出しが過去のどこかを小さな粒で鳴らす（粒ごとに場所を選び直す）
 memory(ins,out,n,chs){const c=this.c,sr=this.sr,N=this.N,spread=Math.min(N-sr,Math.max(sr*.3,(c.spread||6)*sr)),G=Math.max(256,Math.floor((c.size||.4)*sr)),fb=c.fb||0;
  if(this.first){this.first=false;this.g.forEach((g,k)=>{g.len=G;g.t=Math.floor(G*k/3);g.pos=this.w-G*2-this.rnd()*spread;g.rate=1})}
  for(let i=0;i<n;i++){let y0=0,y1=0;
   for(const g of this.g){if(g.t>=g.len){g.t=0;g.len=G;g.pos=this.w-G*2-this.rnd()*spread;const m=c.mode||0;if(m===3){const R=[1,2,.5,1.5,.75,-1];g.rate=this.rnd()<(c.scatter||0)?R[1+Math.floor(this.rnd()*5)]:1;g.len=Math.max(128,Math.floor(G*(.6+this.rnd()*.8)))}else g.rate=m===1&&this.rnd()<.5?-1:m===2&&this.rnd()<.35?2:1;if(g.rate<0)g.pos+=g.len}
    const w=Math.sin(Math.PI*g.t/g.len)**2,p=g.pos+g.t*g.rate;y0+=this.rd(0,p)*w;y1+=this.rd(1,p)*w;g.t++}
   y0*=.66;y1*=.66;this.b[0][this.w]=ins[0][i]+fb*y0;this.b[1][this.w]=ins[1][i]+fb*y1;this.w=(this.w+1)%N;out[0][i]=y0;if(chs>1)out[1][i]=y1}}
 // 音の出だしをゆっくり膨らませる（弓で弾いたような立ち上がり）
 swell(ins,out,n,chs){const c=this.c,sr=this.sr,thr=Math.pow(10,(c.sens==null?-40:c.sens)/20),rise=1/Math.max(1,(c.rise||1)*sr);
  for(let i=0;i<n;i++){const x=Math.max(Math.abs(ins[0][i]),Math.abs(ins[1][i]));this.env=x>this.env?this.env+(x-this.env)*.02:this.env*.9995;
   if(this.env>thr){this.quiet=0;if(!this.on){this.on=true;this.g=0}}else if(this.env<thr*.5){this.quiet++;if(this.quiet>sr*.12){this.on=false}}
   this.g=this.on?Math.min(1,this.g+rise):Math.max(0,this.g-.002);const k=this.g*this.g;out[0][i]=ins[0][i]*k;if(chs>1)out[1][i]=ins[1][i]*k}}
 // ── テープ合奏（音の高さを聞き取って、音色を差し替える） ──
 melInit(){const sr=this.sr;this.F=2048;this.H=512;this.fbuf=new Float32Array(this.F);this.fi=0;this.hop=0;this.win=new Float32Array(this.F);for(let i=0;i<this.F;i++)this.win[i]=.5-.5*Math.cos(2*Math.PI*i/(this.F-1));
  this.lo=43;this.hi=108;this.notes=[];for(let m=this.lo;m<=this.hi;m++){const f=440*Math.pow(2,(m-69)/12);this.notes.push({m,f,k:2*Math.cos(2*Math.PI*f/sr),tgt:0,env:0,ph:Math.random()})}
  const T=[[1,.35,.12,.05,.02,0,0,0],[1,.5,.33,.25,.2,.16,.14,.12],[1,.7,.5,.35,.25,.18,.12,.08],[1,0,.45,0,.25,0,.15,0],[1,.55,.2,.35,.1,.12,.05,.04],[1,.8,.6,.5,.35,.3,.2,.15],[1,.9,.8,.6,.5,.4,.3,.2],[1,.6,.4,.3,.2,.15,.1,.08],[1,.8,0,.5,0,.3,0,.2],[1,.3,.15,.08,.05,.03,.02,.01]];
  this.tabs=T.map(h=>{const t=new Float32Array(2048);let mx=0;for(let i=0;i<2048;i++){let s=0;for(let k=0;k<h.length;k++)s+=h[k]*Math.sin(2*Math.PI*(k+1)*i/2048);t[i]=s;mx=Math.max(mx,Math.abs(s))}for(let i=0;i<2048;i++)t[i]/=mx;return t});this.vib=0;this.noise=0}
 melAnalyse(){const F=this.F,x=new Float32Array(F);let e=0;for(let i=0;i<F;i++){const v=this.fbuf[(this.fi+i)%F]*this.win[i];x[i]=v;e+=v*v}const c=this.c,gate=Math.pow(10,((c.sens==null?-45:c.sens))/10)*F;
  const P=this.notes.map(nt=>{let s1=0,s2=0;const k=nt.k;for(let i=0;i<F;i++){const s0=x[i]+k*s1-s2;s2=s1;s1=s0}return s1*s1+s2*s2-k*s1*s2});
  let tot=0;for(const p of P)tot+=p;for(const nt of this.notes)nt.tgt=0;if(e<gate||tot<=0)return;
  const cand=[];for(let j=1;j<P.length-1;j++){const r=P[j]/tot;if(r>.06&&P[j]>=P[j-1]&&P[j]>=P[j+1])cand.push([r,j])}cand.sort((a,b)=>b[0]-a[0]);
  for(const [r,j] of cand.slice(0,c.voices||4))this.notes[j].tgt=Math.min(1,Math.sqrt(r)*1.4)}
 mel(ins,out,n,chs){const c=this.c,sr=this.sr,tab=this.tabs[c.voice||0],oct=Math.pow(2,c.oct||0),atk=1-Math.exp(-1/(sr*Math.max(.005,c.attack||.15))),rel=1-Math.exp(-1/(sr*Math.max(.02,c.release||.8)));
  for(let i=0;i<n;i++){this.fbuf[this.fi]=(ins[0][i]+ins[1][i])*.5;this.fi=(this.fi+1)%this.F;if(++this.hop>=this.H){this.hop=0;this.melAnalyse()}
   this.vib+=2*Math.PI*.35/sr;const wob=1+.0025*Math.sin(this.vib)+.0012*Math.sin(this.vib*7.3);let y=0;
   for(const nt of this.notes){nt.env+=(nt.tgt-nt.env)*(nt.tgt>nt.env?atk:rel);if(nt.env<1e-4)continue;nt.ph+=nt.f*oct*wob/sr;if(nt.ph>=1)nt.ph-=Math.floor(nt.ph);const p=nt.ph*2048,i0=p|0;y+=(tab[i0]+(tab[(i0+1)&2047]-tab[i0])*(p-i0))*nt.env}
   y*=.25;out[0][i]=y;if(chs>1)out[1][i]=y}}
 // 周波数シフター：IIR のヒルベルト変換（2系統の全域通過の組）で 90° ずれた2つの信号を作り、cos・sin を掛けて足す
 fshift(ins,out,n,chs){const c=this.c,sr=this.sr,A=[.6923878,.9360654322959,.988229522686,.9987488452737].map(x=>x*x),B=[.4021921162426,.856171088242,.9722909545651,.9952884791278].map(x=>x*x),w=2*Math.PI*(c.shift||0)/sr;
  for(let i=0;i<n;i++){this.ph+=w;if(this.ph>Math.PI)this.ph-=2*Math.PI;else if(this.ph<-Math.PI)this.ph+=2*Math.PI;const co=Math.cos(this.ph),si=Math.sin(this.ph);
   for(let ch=0;ch<2;ch++){const st=this.hz[ch];let x=ins[ch][i],a=x,b=x;for(let k=0;k<4;k++){const ya=A[k]*(a+st.y2[k])-st.x2[k];st.x2[k]=st.x1[k];st.x1[k]=a;st.y2[k]=st.y1[k];st.y1[k]=ya;a=ya;const yb=B[k]*(b+st.v2[k])-st.u2[k];st.u2[k]=st.u1[k];st.u1[k]=b;st.v2[k]=st.v1[k];st.v1[k]=yb;b=yb}
    const I=st.d;st.d=a;const y=I*co+b*si;if(ch<chs)out[ch][i]=y}}}
 // エンベロープフィルター：音の大きさで、くせの強いフィルターの位置を動かす（状態変数フィルター）
 envf(ins,out,n,chs){const c=this.c,sr=this.sr,base=c.base||250,range=c.range||3,q=1/Math.max(.6,c.reso||4),rel=1-Math.exp(-1/(sr*.12)),atk=1-Math.exp(-1/(sr*.003)),sens=c.sens==null?1:c.sens,dir=c.dir||0;
  for(let ch=0;ch<2;ch++){const x=ins[ch],o=out[Math.min(ch,chs-1)],s=this.sv[ch];if(ch>=chs)continue;for(let i=0;i<n;i++){const a=Math.abs(x[i]);this.ev[ch]+=(a-this.ev[ch])*(a>this.ev[ch]?atk:rel);const e=Math.min(1,this.ev[ch]*sens*8),oct=dir?range*(1-e):range*e;
   const fc=Math.min(sr*.2,base*Math.pow(2,oct)),f=2*Math.sin(Math.PI*fc/sr);const lp=s[1]+f*s[0],hp=x[i]-lp-q*s[0],bp=f*hp+s[0];s[0]=bp;s[1]=lp;o[i]=bp}}}
 // ゲート：小さい音を消す（開いてからしばらくは閉じない）
 gatep(ins,out,n,chs){const c=this.c,sr=this.sr,thr=Math.pow(10,(c.thr==null?-45:c.thr)/20),holdN=(c.hold||.05)*sr,rel=1-Math.exp(-1/(sr*Math.max(.005,c.release||.08))),atk=1-Math.exp(-1/(sr*.001));
  for(let i=0;i<n;i++){const a=Math.max(Math.abs(ins[0][i]),Math.abs(ins[1][i]));this.ev=Math.max(a,this.ev*.9995);if(this.ev>thr)this.hold=holdN;else if(this.hold>0)this.hold--;const tg=c.ratio>1?(this.ev>thr?1:Math.pow(Math.max(1e-6,this.ev)/thr,c.ratio-1)):(this.hold>0?1:0);this.g+=(tg-this.g)*(tg>this.g?atk:rel);out[0][i]=ins[0][i]*this.g;if(chs>1)out[1][i]=ins[1][i]*this.g}}
 // テープストップ：押した瞬間から、読み出しの速さを 1→0 へ落とす（録り続けるので、離すと 0→1 へ戻る）
 tstop(ins,out,n,chs,h){const c=this.c,sr=this.sr,N=this.N,down=1/Math.max(1,(c.stop||1)*sr),up=1/Math.max(1,(c.start||.5)*sr);
  for(let i=0;i<n;i++){this.b[0][this.w]=ins[0][i];this.b[1][this.w]=ins[1][i];
   if(h>.5){if(!this.eng){this.eng=true;this.r=this.w;this.s=1}this.s=Math.max(0,this.s-down)}else if(this.eng){this.s=Math.min(1,this.s+up);if(this.s>=1)this.eng=false}
   let y0=0,y1=0;if(this.eng){const k=this.s*this.s;this.r+=k;y0=this.rd(0,this.r);y1=this.rd(1,this.r)}else{y0=ins[0][i];y1=ins[1][i]}
   this.w=(this.w+1)%N;out[0][i]=y0;if(chs>1)out[1][i]=y1}}
 // トランジェント：速い包絡と遅い包絡の差で、出だしを強め（弱め）、余韻を伸ばす（縮める）
 trans(ins,out,n,chs){const c=this.c,sr=this.sr,fa=1-Math.exp(-1/(sr*.0008)),fr=1-Math.exp(-1/(sr*.02)),sa=1-Math.exp(-1/(sr*.025)),sr2=1-Math.exp(-1/(sr*.25)),A=(c.attack||0),S=(c.sustain||0);
  for(let i=0;i<n;i++){const x=Math.max(Math.abs(ins[0][i]),Math.abs(ins[1][i]));this.f+=(x-this.f)*(x>this.f?fa:fr);this.s+=(x-this.s)*(x>this.s?sa:sr2);const r=(this.f+1e-5)/(this.s+1e-5);
   let g=Math.pow(Math.min(8,Math.max(.125,r)),A*1.2)*Math.pow(Math.min(8,Math.max(.125,1/r)),S*1.2);g=Math.min(6,Math.max(.05,g));out[0][i]=ins[0][i]*g;if(chs>1)out[1][i]=ins[1][i]*g}}
 // v0.96 なめらかな残響（FDN：8本の遅延線を、ハウスホルダー行列で混ぜて戻す）。雑音の素を畳み込む残響より、
 // 響きが時間とともに自然に密になり、高い音から消え（遅延線ごとのローパス）、遅延線の長さをゆっくり揺らすので金属的な鳴りが出にくい。
 // 入口：プリディレイ → 4段のオールパス（拡散）。森の響き（early>0）は、木や地面に当たった最初の反射（0〜130ms の不規則な数本）を足す。
 // 設定：decay（RT60 秒）・size（0.3〜2：部屋の大きさ）・damp（Hz：響きの中のローパス）・mod（0〜1）・pre（ms）・early（0〜1）・width（0〜1）・diff（0〜1：拡散）
 fdnInit(){const sr=this.sr;this.L=[.0297,.0371,.0411,.0437,.0530,.0593,.0679,.0793];this.fb=this.L.map(l=>new Float32Array(Math.ceil(l*2.05*sr)+64));this.fw=0;this.lp=new Float32Array(8);this.ph=this.L.map((_,i)=>i*.77);this.rt=[.31,.47,.53,.67,.71,.83,.97,1.13];
  this.PN=Math.ceil(sr*.4);this.pb=[new Float32Array(this.PN),new Float32Array(this.PN)];this.pw=0;
  this.apL=[142,107,379,277].map(x=>Math.round(x*sr/29761));this.ap=[0,1].map(()=>this.apL.map(l=>({b:new Float32Array(l),i:0})));
  let s=777;const r=()=>{s=(s*16807)%2147483647;return s/2147483647};this.er=[];for(let k=0;k<11;k++)this.er.push({t:Math.round(sr*(.006+r()*.124)),g:(.75-k*.045)*(r()<.5?-1:1),ch:k%2})}
 fdn(ins,out,n,chs){const c=this.c,sr=this.sr,size=Math.min(2,Math.max(.3,c.size||1)),rt=Math.max(.2,c.decay||3),a=1-Math.exp(-2*Math.PI*Math.min(18000,Math.max(300,c.damp||6000))/sr),
  md=(c.mod==null?.4:c.mod)*10,pre=Math.min(this.PN-2,Math.round((c.pre||0)*sr/1000)),er=c.early||0,wd=c.width==null?1:c.width,dg=.45+.25*(c.diff==null?.7:c.diff);
  // freeze：いまの響きを止めずに鳴らし続ける（減衰なし・ローパスなし・入口を閉じる。行列は直交なので力が保たれる）
  const fz=!!c.freeze;
  const N=8,len=this.L.map(l=>l*size*sr),g=len.map(l=>fz?1:Math.pow(10,-3*l/(rt*sr))),inc=this.rt.map(x=>2*Math.PI*x/sr),fb=this.fb;
  for(let i=0;i<n;i++){const xl=fz?0:ins[0][i],xr=fz?0:ins[1][i];this.pb[0][this.pw]=xl;this.pb[1][this.pw]=xr;
   let il=this.pb[0][(this.pw-pre+this.PN)%this.PN],ir=this.pb[1][(this.pw-pre+this.PN)%this.PN];
   // 最初の反射（森の響き）
   let el=0,erR=0;if(er>0){for(const e of this.er){const v=this.pb[e.ch][(this.pw-pre-e.t+this.PN*2)%this.PN]*e.g;if(e.ch)erR+=v;else el+=v}el*=er*.35;erR*=er*.35}
   this.pw=(this.pw+1)%this.PN;
   // 拡散
   for(let ch=0;ch<2;ch++){let x=ch?ir:il;for(const A of this.ap[ch]){const d=A.b[A.i],y=d-dg*x;A.b[A.i]=x+dg*y;A.i=(A.i+1)%A.b.length;x=y}if(ch)ir=x;else il=x}
   const s=this.sv||(this.sv=new Float32Array(8));let sum=0;
   for(let k=0;k<N;k++){const B=fb[k],M=B.length;this.ph[k]+=inc[k];if(this.ph[k]>6.283185307)this.ph[k]-=6.283185307;let pos=this.fw-len[k]-md*(1+Math.sin(this.ph[k]));pos=((pos%M)+M)%M;const j=Math.floor(pos),f=pos-j,v=B[j]*(1-f)+B[(j+1)%M]*f;
    this.lp[k]+=(fz?1:a)*(v-this.lp[k]);s[k]=this.lp[k]*g[k];sum+=s[k]}
   const h=sum*2/N;for(let k=0;k<N;k++){const B=fb[k];B[this.fw%B.length]=s[k]-h+((k&1)?ir:il)*.5}
   this.fw++;if(this.fw>1e9)this.fw=0;
   const oL=(s[0]-s[2]+s[4]-s[6])*.5+el,oR=(s[1]-s[3]+s[5]-s[7])*.5+erR,m=(oL+oR)*.5,sd=(oL-oR)*.5*wd;out[0][i]=m+sd;if(chs>1)out[1][i]=m-sd}}
 // デシメーター：サンプルレートを下げて（同じ値を保つ）、ビット数を減らす
 crush(ins,out,n,chs){const c=this.c,step=Math.max(1,this.sr/Math.max(200,c.rate||8000)),q=Math.pow(2,(c.bits||8)-1);
  for(let i=0;i<n;i++){this.acc+=1;if(this.acc>=step){this.acc-=step;this.hold[0]=Math.round(ins[0][i]*q)/q;this.hold[1]=Math.round(ins[1][i]*q)/q}out[0][i]=this.hold[0];if(chs>1)out[1][i]=this.hold[1]}}
}
registerProcessor('saww-fx',SawwFx);
class SawwCap extends AudioWorkletProcessor{constructor(){super();this.on=false;this.buf=null;this.port.onmessage=e=>{if(e.data&&'on' in e.data){this.on=e.data.on;if(!this.on){this.flush();this.port.postMessage({done:true})}}};this.L=[];this.R=[];this.k=0}
 flush(){if(!this.k)return;const l=new Float32Array(this.k),r=new Float32Array(this.k);let o=0;for(let j=0;j<this.L.length;j++){l.set(this.L[j],o);r.set(this.R[j],o);o+=this.L[j].length}this.port.postMessage({l,r},[l.buffer,r.buffer]);this.L=[];this.R=[];this.k=0}
 process(inputs){const i=inputs[0];if(this.on&&i&&i[0]){this.L.push(i[0].slice(0));this.R.push((i[1]||i[0]).slice(0));this.k+=i[0].length;if(this.k>=4096)this.flush()}return true}}
registerProcessor('saww-cap',SawwCap);
