// ペダルの音質の監査（テストではなく、測るための道具）。python3 -m http.server 8765 で配信して node build/audit_pedals.js [id...]
// 入力：自然の音に近い試験信号（ピンクノイズを風のようにゆらし、鳥のさえずりのような短い上昇音を重ねる）をステレオで。
// 測るもの（すべて既定値）：音量差 dB（オン÷素通し）、ピーク、DC、左右の相関（1=モノ）、オンオフの継ぎ目の段差（クリック）、入力が止まってからの残り、描画の速さ。
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const pg=await b.newPage();await pg.goto('http://localhost:8765/index.html?lang=ja');await pg.waitForTimeout(1200);
const only=process.argv.slice(2);// 「id:キー=値,キー=値」で、その台の既定のつまみを上書きして測る（例 reverb:type=4）
const res=await pg.evaluate(async only=>{const P=__pedals,sr=48000,SEC=7,out={};
 const sig=(()=>{const n=sr*5,L=new Float32Array(n),R=new Float32Array(n);let b0=0,b1=0,b2=0,c0=0,c1=0,c2=0;let seed=1;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647*2-1};
  for(let i=0;i<n;i++){const t=i/sr,env=.55+.45*Math.sin(2*Math.PI*.23*t)*Math.sin(2*Math.PI*.07*t+1);let w=rnd();b0=.99765*b0+w*.099;b1=.963*b1+w*.2965;b2=.57*b2+w*1.0526;let w2=rnd();c0=.99765*c0+w2*.099;c1=.963*c1+w2*.2965;c2=.57*c2+w2*1.0526;
   L[i]=(b0+b1+b2+w*.1848)*.05*env;R[i]=(c0+c1+c2+w2*.1848)*.05*env;
   const k=t%0.9;if(k<.12&&Math.floor(t/.9)%2===0){const f=2600+9000*k,a=Math.sin(Math.PI*k/.12)*.18;const ph=2*Math.PI*(2600*k+4500*k*k);L[i]+=a*Math.sin(ph);R[i]+=a*.8*Math.sin(ph+.3)}}
  return [L,R]})();
 const OV={};for(const a of only){const [id,kv]=a.split(':');if(kv){OV[a]={id,v:Object.fromEntries(kv.split(',').map(x=>{const [k,n]=x.split('=');return [k,+n]}))}}}
 const defs=(id,key)=>{const d=P.def[id],v={};for(const k of d.knobs)v[k.k]=k.def;if(d.steps)v[d.steps.k]=d.steps.def;return Object.assign(v,(OV[key]||{}).v||{})};
 const rms=(a,s,e)=>{let x=0;for(let i=s;i<e;i++)x+=a[i]*a[i];return Math.sqrt(x/Math.max(1,e-s))};
 const db=x=>20*Math.log10(Math.max(1e-9,x));
 async function render(id,toggle,key){const oc=new OfflineAudioContext(2,sr*SEC,sr);await P.ready(oc);const p=P.makePedal(oc,id,defs(id,key));const bf=oc.createBuffer(2,sig[0].length,sr);bf.copyToChannel(sig[0],0);bf.copyToChannel(sig[1],1);const s=oc.createBufferSource();s.buffer=bf;s.connect(p.input);p.output.connect(oc.destination);s.start(0);
  if(toggle){oc.suspend(1.5).then(()=>{p.setOn(true);oc.resume()});oc.suspend(3.5).then(()=>{p.setOn(false);oc.resume()})}else p.setOn(true);
  if(!toggle&&P.def[id].mode==='stutter')oc.suspend(1).then(()=>{p.fire&&p.fire();oc.resume()});
  const t0=performance.now();const r=await oc.startRendering();return {L:r.getChannelData(0),R:r.getChannelData(1),ms:performance.now()-t0}}
 const dryL=sig[0],dryR=sig[1];const dryRms=rms(dryL,sr*1,sr*4.5);
 const jobs=only.length?only.map(a=>[a.split(':')[0],a]):P.ids.filter(id=>!P.def[id].hidden).map(id=>[id,id]);
 for(const [id,key] of jobs){try{
  const a=await render(id,false,key);let pk=0,dc=0,fin=true;for(let i=0;i<a.L.length;i++){const x=a.L[i],y=a.R[i];if(!Number.isFinite(x)||!Number.isFinite(y)){fin=false;break}pk=Math.max(pk,Math.abs(x),Math.abs(y));if(i>sr&&i<sr*4.5)dc+=x+y}
  dc/=sr*3.5*2;const on=(rms(a.L,sr*1,sr*4.5)+rms(a.R,sr*1,sr*4.5))/2;let sxy=0,sxx=0,syy=0;for(let i=sr;i<sr*4.5;i++){sxy+=a.L[i]*a.R[i];sxx+=a.L[i]*a.L[i];syy+=a.R[i]*a.R[i]}
  const tail=rms(a.L,sr*5.3,sr*7);
  // 継ぎ目：オンオフの前後 30ms の、隣り合う標本の差の最大を、ふだんの差の最大と比べる
  const t=await render(id,true,key);const jump=(s,e)=>{let m=0;for(let i=s+1;i<e;i++)m=Math.max(m,Math.abs(t.L[i]-t.L[i-1]));return m};const base=Math.max(1e-6,jump(sr*0.5,sr*1.4),jump(sr*2,sr*3.4));
  const click=Math.max(jump(sr*1.5-60,sr*1.5+1440),jump(sr*3.5-60,sr*3.5+1440))/base;
  out[key]={cat:P.def[id].cat,lvl:+(db(on)-db(dryRms)).toFixed(1),pk:+pk.toFixed(2),dc:+dc.toFixed(4),corr:+(sxy/Math.sqrt(sxx*syy+1e-12)).toFixed(2),tail:+(db(tail)-db(dryRms)).toFixed(0),click:+click.toFixed(2),ms:Math.round(a.ms),fin}}catch(e){out[key]={err:String(e)}}}
 return out},only);
console.log(JSON.stringify(res));await b.close()})();
