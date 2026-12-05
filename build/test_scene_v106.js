// v1.06 リールのテンプレート「景色に重ねる」（shape-scene）。python3 -m http.server 8765 で配信して実行する。
// 確かめること：音の形の組の先頭にある、自分の画像を景色に使える、内蔵の景色（あれば）を使える、音が鳴ると景色が歪む、
// 大きな文字は出さずクレジットだけ（シミュレーションの断り付き）、録画できる、英語、エラー0、描画の重さ。
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const cx=await b.newContext({viewport:{width:390,height:900},acceptDownloads:true});const pg=await cx.newPage();await require('./photo_fixture')(pg);
const errs=[];pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));pg.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('CONSOLE '+m.text())});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};
await pg.goto('http://localhost:8765/index.html');await pg.waitForTimeout(900);
R.first=await pg.evaluate(()=>document.querySelector('#tplShapes .tplChip').dataset.tpl);ok('first',R.first==='shape-scene');
await pg.click('#play');await pg.waitForTimeout(4500);await pg.click('#reelPreview');
await pg.click('.tplChip[data-tpl="shape-scene"]');await pg.waitForTimeout(1500);
R.s0=await pg.evaluate(()=>__shapes.state());
await pg.setInputFiles('#reelImageFile',require('path').join(__dirname,'fixtures','scene_test.jpg'));await pg.waitForTimeout(2500);
R.s1=await pg.evaluate(()=>__shapes.state());ok('user_image',/^img/.test(R.s1.pick));
R.style=await pg.evaluate(()=>__reelDebug.style());ok('style',R.style==='shape-scene');
R.texts=await pg.evaluate(()=>{const c=document.getElementById('reelCanvas').getContext('2d');const L=[];const f=c.fillText;c.fillText=function(t,...a){L.push(String(t));return f.call(this,t,...a)};__shapes.draw();c.fillText=f;return L});
ok('credits_only',R.texts.length<=3&&R.texts.some(t=>/歪みは音から計算|Warp computed/.test(t)));
R.ms=await pg.evaluate(()=>{const t=performance.now();for(let i=0;i<5;i++)__shapes.draw();return (performance.now()-t)/5});ok('cost',R.ms<45);
R.warp=await pg.evaluate(()=>__shapes.state().warp);ok('warp',!!R.warp&&R.warp.amp>0.02);
await pg.click('.tplChip[data-tpl="shape-fractal"]');await pg.waitForTimeout(1500);
R.fr=await pg.evaluate(async()=>{const c=document.getElementById('reelCanvas');const g=()=>{const s=document.createElement('canvas');s.width=54;s.height=96;s.getContext('2d').drawImage(c,0,0,54,96);return [...s.getContext('2d').getImageData(0,0,54,96).data]};const a=g();await new Promise(r=>setTimeout(r,800));const b=g();let d=0;for(let i=0;i<a.length;i+=4)d+=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1]);const t=performance.now();for(let i=0;i<5;i++)__shapes.draw();return {diff:d/(a.length/2),ms:(performance.now()-t)/5,style:__reelDebug.style()}});
ok('fractal',R.fr.style==='shape-fractal'&&R.fr.diff>.2&&R.fr.ms<60);
await pg.click('.tplChip[data-tpl="shape-scene"]');await pg.waitForTimeout(600);
const dlP=pg.waitForEvent('download',{timeout:30000}).catch(()=>null);await pg.evaluate(()=>__reelDebug.start(15));await pg.waitForTimeout(3000);await pg.click('#reelStop');const dl=await dlP;
R.rec=!!(dl&&dl.suggestedFilename());ok('records',R.rec);
R.overflow=await pg.evaluate(()=>document.documentElement.scrollWidth);ok('no_overflow',R.overflow<=390);
await pg.goto('http://localhost:8765/index.html?lang=en');await pg.waitForTimeout(1200);
R.en=await pg.evaluate(()=>document.querySelector('#tplShapes .tplChip .tplName').textContent);ok('english',R.en==='Scene');
R.errs=errs;ok('no_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL '+fail.join(','):'ALL PASS');await b.close();process.exit(fail.length?1:0)})();
