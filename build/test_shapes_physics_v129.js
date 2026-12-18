// v1.29 塩・水面を物理どおりに（オーナー 2026-12-19「実際に聞こえてる音の周波数と対応してない」「物理通りにやってくれ」）。python3 -m http.server 8765 で配信して実行する。
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required','--mute-audio']});
const pg=await b.newPage({viewport:{width:390,height:844}});const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>{if(m.type()==='error'&&!/net::|Failed to load resource|ERR_/.test(m.text()))errs.push(m.text())});
await pg.route(/^https:\/\//,r=>r.abort());
const R={};const fails=[];const ok=(k,v)=>{R[k+'_ok']=!!v;if(!v)fails.push(k)};
await pg.goto('http://localhost:8765/index.html');await pg.waitForTimeout(1200);
// 1. 板と皿の数（動画の道具 make_shapes2 と同じ）
R.c=await pg.evaluate(()=>{const P=__shapes.phys,SHP_SALT_HZ=P.C,shpWaterKa=P.ka,SHP_JP=P.JP,shpSaltInit=P.saltInit,shpSaltField=P.saltField,shpSaltUpdate=P.saltUpdate,shpWaterInit=P.waterInit,shpWaterField=P.waterField,shpListen=P.listen,SHP=P.shp;return ({C:SHP_SALT_HZ,ka:[150,600,2500,8000].map(h=>+shpWaterKa(h).toFixed(1))})});
ok('plate_const',Math.abs(R.c.C-41.65)<.05);ok('water_ka',JSON.stringify(R.c.ka)===JSON.stringify([7.1,18.3,47.5,103.1]));
// 2. 塩：純音を鳴らすと、いちばん強く鳴る形は φ(中央)²/|f_nm²−f²+i f f_nm/Q|² が最大の形（中央で動く形だけ）。高いほど細かい
const exp=f=>{const C=41.6549,Q=50;let best=null,bv=-1;for(let n=0;n<=18;n++)for(let k=0;k<=n;k++)for(const s of (n===k?[1]:[1,-1])){if(!n&&!k)continue;const c0=Math.cos(n*Math.PI/2)*Math.cos(k*Math.PI/2)*(1+s);if(Math.abs(c0)<1e-6)continue;const fn=C*(n*n+k*k),re=fn*fn-f*f,im=f*fn/Q,v=c0*c0/(re*re+im*im);if(v>bv){bv=v;best=[n,k,s].join(',')}}return best};
R.salt=await pg.evaluate(async(tones)=>{const P=__shapes.phys;let A=P.audio();if(!A.analyser){document.getElementById('play').click();await new Promise(r=>setTimeout(r,1500));document.getElementById('play').click();await new Promise(r=>setTimeout(r,800));A=P.audio()}
 const ac=A.ctx;if(ac.state!=='running')await ac.resume();const out=[];
 for(const hz of tones){const g=ac.createGain();g.gain.value=.3;g.connect(A.analyser);const o=ac.createOscillator();o.frequency.value=hz;o.connect(g);o.start();await new Promise(r=>setTimeout(r,450));
  P.shp.salt=null;const S=P.saltInit();P.shp.salt=S;for(let i=0;i<8;i++){P.listen();P.saltUpdate({t:i*.2,dt:.033});await new Promise(r=>setTimeout(r,30))}
  out.push({hz,dom:S.dom,shown:Math.round(S.hz)});o.stop();g.disconnect();await new Promise(r=>setTimeout(r,250))}return out},[333.2,1000,2500,5000]);
R.salt.forEach(q=>q.expect=exp(q.hz));
ok('salt_mode_is_physical',R.salt.every(q=>q.dom===q.expect));
ok('salt_center_driven',R.salt.every(q=>{const [n,m,s]=q.dom.split(',').map(Number);return Math.abs(Math.cos(n*Math.PI/2)*Math.cos(m*Math.PI/2)*(1+s))>1e-6}));
ok('salt_finer_when_higher',R.salt.every((q,i,a)=>{if(!i)return true;const t=x=>x.dom.split(',').slice(0,2).map(Number).reduce((s,v)=>s+v*v,0);return t(q)>=t(a[i-1])}));
ok('salt_shows_heard_hz',R.salt.every(q=>Math.abs(12*Math.log2(q.shown/q.hz))<.5));
// 3. 水面：ka<15 は皿の固有の形（J_n'(j)=0 の j が ka に近い）、それより上は格子。高いほど細かい
R.water=await pg.evaluate(()=>{const P=__shapes.phys,SHP_SALT_HZ=P.C,shpWaterKa=P.ka,SHP_JP=P.JP,shpSaltInit=P.saltInit,shpSaltField=P.saltField,shpSaltUpdate=P.saltUpdate,shpWaterInit=P.waterInit,shpWaterField=P.waterField,shpListen=P.listen,SHP=P.shp;const S=shpWaterInit();return [150,400,2500].map(hz=>{const ka=shpWaterKa(hz),F=shpWaterField(S,Math.round(20*ka));const G=S.G;let zc=0;for(let y=0;y<G;y++)for(let x=1;x<G;x++){const i=y*G+x;if(S.Rr[i]>1||S.Rr[i-1]>1)continue;if((F[i]>0)!==(F[i-1]>0))zc++}
 let near=SHP_JP[0];for(const q of SHP_JP)if(Math.abs(q[0]-ka)<Math.abs(near[0]-ka))near=q;return {hz,ka:+ka.toFixed(2),zc,near}})});
ok('water_dish_mode',Math.abs(R.water[0].near[0]-R.water[0].ka)<1.2);
ok('water_finer_when_higher',R.water[0].zc<R.water[1].zc&&R.water[1].zc<R.water[2].zc);
// 4. 高さの測り方：440 Hz の音（倍音つき）を鳴らすと、SHP.f が 440 Hz の近く（半音の 1/2 以内）。1760 Hz に替えると形が替わる
R.pitch=await pg.evaluate(async()=>{const P=__shapes.phys,SHP_SALT_HZ=P.C,shpWaterKa=P.ka,SHP_JP=P.JP,shpSaltInit=P.saltInit,shpSaltField=P.saltField,shpSaltUpdate=P.saltUpdate,shpWaterInit=P.waterInit,shpWaterField=P.waterField,shpListen=P.listen,SHP=P.shp;let A=P.audio();if(!A.analyser){document.getElementById('play').click();await new Promise(r=>setTimeout(r,1500));document.getElementById('play').click();await new Promise(r=>setTimeout(r,800));A=P.audio()}const ac=A.ctx,analyser=A.analyser;if(ac.state!=='running')await ac.resume();
 const mk=hz=>{const g=ac.createGain();g.gain.value=.25;g.connect(analyser);const os=[1,2,3].map((k,i)=>{const o=ac.createOscillator();o.frequency.value=hz*k;const gg=ac.createGain();gg.gain.value=[1,.6,.4][i];o.connect(gg).connect(g);o.start();return o});return ()=>{os.forEach(o=>o.stop());g.disconnect()}};
 const res=[];for(const hz of [440,1760]){const stop=mk(hz);await new Promise(r=>setTimeout(r,400));const fs=[];for(let i=0;i<10;i++){shpListen();if(SHP.on)fs.push(SHP.f);await new Promise(r=>setTimeout(r,30))}
  const S=SHP.salt||(SHP.salt=shpSaltInit());for(let i=0;i<6;i++){shpListen();shpSaltUpdate({t:performance.now()/1000+i,dt:.033})}res.push({hz,f:fs.length?fs.sort((a,b)=>a-b)[fs.length>>1]:0,n:fs.length,salt:S.cur});stop();await new Promise(r=>setTimeout(r,200))}return res}).catch(e=>({err:e.message}));
ok('pitch_440',Array.isArray(R.pitch)&&Math.abs(12*Math.log2(R.pitch[0].f/440))<.5);
ok('pitch_1760',Array.isArray(R.pitch)&&Math.abs(12*Math.log2(R.pitch[1].f/1760))<.5);
ok('shape_follows_pitch',Array.isArray(R.pitch)&&R.pitch[0].salt!==R.pitch[1].salt);
// 5. 描画：塩・水面で、板と皿の大きさ、いま聞こえている Hz を出す。390px ではみ出さない。英語
await pg.goto('http://localhost:8765/index.html?lang=ja');await pg.waitForTimeout(1200);
R.labels=await pg.evaluate(()=>{const c=document.getElementById('reelCanvas').getContext('2d');const L=[];const f=c.fillText;c.fillText=function(t,...a){L.push(String(t));return f.call(this,t,...a)};
 for(const s of ['shape-salt','shape-water']){__studioDebug.setTemplate(s);for(let i=0;i<3;i++)__shapes.draw()}c.fillText=f;return [...new Set(L)]});
ok('spec_labels',R.labels.some(t=>/鋼板 24 cm/.test(t))&&R.labels.some(t=>/皿の半径 5 mm/.test(t)));
ok('no_overflow',await pg.evaluate(()=>document.documentElement.scrollWidth<=390));
await pg.evaluate(()=>{localStorage.setItem('ae-lang','en')});await pg.goto('http://localhost:8765/index.html?lang=en');await pg.waitForTimeout(1200);
R.en=await pg.evaluate(()=>{const c=document.getElementById('reelCanvas').getContext('2d');const L=[];const f=c.fillText;c.fillText=function(t,...a){L.push(String(t));return f.call(this,t,...a)};
 for(const s of ['shape-salt','shape-water']){__studioDebug.setTemplate(s);__shapes.phys.shp.salt=null;__shapes.phys.shp.water=null;for(let i=0;i<3;i++)__shapes.draw()}c.fillText=f;return [...new Set(L)]});
ok('english',R.en.some(t=>/Steel plate 24 cm/.test(t))&&R.en.some(t=>/5 mm dish/.test(t))&&!R.en.filter(t=>!/Full credits in caption/.test(t)).some(t=>/[ぁ-んァ-ン一-龥]/.test(t)));
R.errs=errs;ok('no_console_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fails.length?'FAIL: '+fails.join(', '):'ALL PASS');await b.close();process.exit(fails.length?1:0)})();
