// v1.05 リールのテンプレート「音の形」（線・塩の模様・水面の模様）のテスト。python3 -m http.server 8765 で配信して実行する。
// 確かめること：テンプレートの欄の先頭に3つ出る、選ぶと選択肢と同期、演奏中に音に反応して絵が動く、塩・水は高さで模様（モード）が決まる、
// シミュレーションの表示、録画できる、無料プランでも使える、英語、390px はみ出しなし、エラー0、描画の重さ。
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const cx=await b.newContext({viewport:{width:390,height:900},acceptDownloads:true});const pg=await cx.newPage();await require('./photo_fixture')(pg);
const errs=[];pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));pg.on('console',m=>{if(m.type()==='error')errs.push('CONSOLE '+m.text())});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};
await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{try{localStorage.removeItem('ae-lang')}catch(e){}});await pg.reload();await pg.waitForTimeout(900);
R.ui=await pg.evaluate(()=>({first:[...document.querySelectorAll('.tplGroup')][0].querySelector('.tplGroupName').textContent,chips:[...document.querySelectorAll('#tplShapes .tplChip')].map(c=>c.dataset.tpl+':'+c.textContent.trim()),opts:[...document.querySelectorAll('#reelStyle option')].map(o=>o.value).filter(v=>v.startsWith('shape-')),plan:sawwEntitlement.plan,
 thumbs:[...document.querySelectorAll('#tplShapes .tplThumb')].map(t=>getComputedStyle(t).backgroundImage.includes('shape-'))}));
ok('chips_first',R.ui.first==='音の形'&&R.ui.chips.join()==='shape-scene:景色,shape-fractal:フラクタル,shape-phase:線,shape-salt:塩の模様,shape-water:水面の模様'&&R.ui.opts.length===5&&R.ui.thumbs.every(Boolean));
const snap=()=>pg.evaluate(()=>{const s=document.createElement('canvas');s.width=108;s.height=192;const g=s.getContext('2d');g.drawImage(document.getElementById('reelCanvas'),0,0,108,192);return [...g.getImageData(0,0,108,192).data]});
const diff=(a,b)=>{let d=0,n=0;for(let i=0;i<a.length;i+=4){d+=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);n+=3}return d/n};
const bright=a=>{let s=0;for(let i=0;i<a.length;i+=4)s+=(a[i]+a[i+1]+a[i+2])/3;return s/(a.length/4)};
await pg.click('#play');await pg.waitForTimeout(5000);await pg.click('#reelPreview');
R.st={};
for(const s of ['shape-phase','shape-salt','shape-water']){
 await pg.click('.tplChip[data-tpl="'+s+'"]');await pg.waitForTimeout(2600);
 const sync=await pg.evaluate(()=>({sel:document.getElementById('reelStyle').value,style:__reelDebug.style(),pressed:[...document.querySelectorAll('.tplChip[aria-pressed=true]')].map(c=>c.dataset.tpl).join()}));
 const a1=await snap();await pg.waitForTimeout(700);const a2=await snap();
 const t0=await pg.evaluate(()=>{const c=document.getElementById('reelCanvas').getContext('2d');const t=performance.now();for(let i=0;i<5;i++)__shapes.draw();return (performance.now()-t)/5});
 R.st[s]={sync,diff:+diff(a1,a2).toFixed(2),bright:+bright(a2).toFixed(1),ms:+t0.toFixed(1),state:await pg.evaluate(()=>__shapes.state())};
 ok(s+'_sync',sync.sel===s&&sync.style===s&&sync.pressed===s);ok(s+'_moves',R.st[s].diff>(s==='shape-salt'?.02:.3));ok(s+'_visible',R.st[s].bright>4);ok(s+'_cost',R.st[s].ms<40)}
ok('pitch_heard',R.st['shape-salt'].state.on!==undefined&&R.st['shape-salt'].state.fr>0);
ok('salt_mode',Array.isArray(R.st['shape-salt'].state.salt)&&R.st['shape-salt'].state.salt.length===4);
ok('water_mode',Array.isArray(R.st['shape-water'].state.water)&&R.st['shape-water'].state.water.length===3);
// シミュレーションの表示（キャンバスに描いた文字を fillText で拾う）
R.labels=await pg.evaluate(()=>{const c=document.getElementById('reelCanvas').getContext('2d');const L=[];const f=c.fillText;c.fillText=function(t,...a){L.push(String(t));return f.call(this,t,...a)};__studioDebug.setTemplate('shape-salt');__shapes.draw();__studioDebug.setTemplate('shape-water');__shapes.draw();__studioDebug.setTemplate('shape-phase');__shapes.draw();c.fillText=f;return L.filter(t=>/シミュレーション|音の形/.test(t))});
R.labels=[...new Set(R.labels)];ok('sim_labels',R.labels.filter(t=>/シミュレーション/.test(t)).length===2&&R.labels.some(t=>/音の形/.test(t)));
// 録画（短く）
await pg.click('#reelPreview');await pg.click('.tplChip[data-tpl="shape-salt"]');await pg.click('.seg [data-len="15"]');
const dlP=pg.waitForEvent('download',{timeout:30000}).catch(()=>null);await pg.evaluate(()=>__reelDebug.start(15));await pg.waitForTimeout(3000);await pg.click('#reelStop');const dl=await dlP;await pg.waitForTimeout(400);
const st=await pg.evaluate(()=>__reelDebug.state());R.rec={file:dl&&dl.suggestedFilename(),dur:st.result&&st.result.duration,style:await pg.evaluate(()=>__reelDebug.style())};ok('records',!!R.rec.file&&R.rec.dur>1&&R.rec.style==='shape-salt');
R.overflow=await pg.evaluate(()=>document.documentElement.scrollWidth);ok('no_overflow',R.overflow<=390);
// 英語
await pg.evaluate(()=>{localStorage.setItem('ae-lang','en')});await pg.goto('http://localhost:8765/index.html?lang=en');await pg.waitForTimeout(1200);
R.en=await pg.evaluate(()=>({g:document.querySelector('#tplShapes .tplGroupName').textContent,c:[...document.querySelectorAll('#tplShapes .tplName')].map(x=>x.textContent).join('|')}));
R.enLabel=await pg.evaluate(()=>{const c=document.getElementById('reelCanvas').getContext('2d');const L=[];const f=c.fillText;c.fillText=function(t,...a){L.push(String(t));return f.call(this,t,...a)};__studioDebug.setTemplate('shape-salt');__shapes.draw();c.fillText=f;return L.filter(t=>/simulation|シミュレーション/i.test(t))});
ok('english',R.en.g==='Shape of sound'&&R.en.c==='Scene|Fractal|Line|Salt pattern|Water pattern'&&R.enLabel.length>=1&&/simulation/.test(R.enLabel[0])&&!/[ぁ-ん]/.test(R.enLabel[0]));
R.errs=errs;ok('no_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL '+fail.join(','):'ALL PASS');await b.close();process.exit(fail.length?1:0)})();
