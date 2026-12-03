// デスクトップ版のテスト（Linux の Xvfb で Electron を動かす）。python3 -m http.server 8765 でアプリ本体（リポジトリの直下）を配信して、xvfb-run -a node test_main.js
// 確かめること：窓が開く・題名／UA に SawwDesktop・__shell が desktop・購入の欄は出る（直接配布は自前の決済でよい）・外のリンクは新しい窓にならない・DAW がメニューから開く・つながらない時は offline.html・エラー0
const {_electron:electron}=require('playwright');const path=require('path');
setTimeout(()=>{console.log('TIMEOUT');process.exit(2)},100000);
(async()=>{const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k);console.error('step',k,!!c,JSON.stringify(R[k]||''))};
const launch=url=>electron.launch({executablePath:require('electron'),args:['--no-sandbox',path.join(__dirname)],env:{...process.env,SAWW_URL:url,ELECTRON_DISABLE_SECURITY_WARNINGS:'1'}});
// 窓を閉じると終了する（Mac 以外）。終了したかも確かめる
const quit=async a=>{const p=a.process();const done=new Promise(r=>p.once('exit',c=>r(c)));await a.evaluate(({BrowserWindow})=>BrowserWindow.getAllWindows().forEach(w=>w.close())).catch(()=>{});const c=await Promise.race([done,new Promise(r=>setTimeout(()=>r('stuck'),6000))]);if(c==='stuck')p.kill('SIGKILL');R.quit=(R.quit||[]).concat(c);ok('quit',c!=='stuck')};
let app=await launch('http://localhost:8765/');const errs=[];
const w=await app.firstWindow();w.on('pageerror',e=>errs.push(e.message));await w.waitForLoadState('domcontentloaded');await w.waitForTimeout(2500);
R.basic=await w.evaluate(()=>({title:document.title,ua:/SawwDesktop\//.test(navigator.userAgent),shell:window.__shell&&__shell.name,noPurchase:window.__shell&&__shell.noPurchase,url:location.search,plans:!!document.getElementById('plansSection')}));
ok('basic',/saww audio ecosystem v1\.00/.test(R.basic.title)&&R.basic.ua&&R.basic.shell==='desktop'&&R.basic.noPurchase===false&&/app=desktop/.test(R.basic.url));
// 外のリンク：新しい窓を作らない
const n0=app.windows().length;await w.evaluate(()=>window.open('https://example.com/','_blank'));await w.waitForTimeout(800);ok('external',app.windows().length===n0&&/localhost:8765/.test(w.url()));
// メニュー：DAW を開く
await app.evaluate(({Menu})=>{const m=Menu.getApplicationMenu();for(const top of m.items)for(const it of (top.submenu?top.submenu.items:[]))if(/DAW/.test(it.label))it.click()});await w.waitForTimeout(900);
ok('menuDaw',await w.evaluate(()=>!document.getElementById('daw').hidden));
// 許可：マイクはアプリ本体だけ
R.perm=await w.evaluate(async()=>{try{const s=await Promise.race([navigator.mediaDevices.getUserMedia({audio:true}),new Promise((_,j)=>setTimeout(()=>j({name:'Timeout'}),4000))]);s.getTracks().forEach(t=>t.stop());return 'granted'}catch(e){return e.name}});
R.permState=await w.evaluate(async()=>{try{return (await navigator.permissions.query({name:'microphone'})).state}catch(e){return 'err'}});
R.p=[R.perm,R.permState];ok('p',R.perm!=='NotAllowedError'&&R.permState!=='denied');
R.errs=errs;ok('errs',errs.length===0);await quit(app);
// つながらない
app=await launch('http://localhost:8799/');await app.firstWindow();await new Promise(r=>setTimeout(r,3000));const w2=app.windows()[app.windows().length-1];
R.offline=await w2.evaluate(()=>({h:document.querySelector('h1')&&document.querySelector('h1').textContent,url:location.href}));ok('offline',/offline\.html/.test(R.offline.url)&&R.offline.h);await quit(app);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL '+fail.join(','):'ALL PASS');process.exit(fail.length?1:0)})();
