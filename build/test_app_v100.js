// v1.00 アプリ版のテスト。python3 -m http.server 8765 で配信して実行する。
// manifest（必須項目・アイコンとスクショの実在と大きさ）／index の manifest リンク／殻の判定（web・desktop・ios・play・msstore）と購入の欄の出し分け／
// ?open=daw で DAW が開く／足元のリンク／privacy.html・app.html（エラー0・390px）／頻度の割り算が1回だけ（v0.99 の重複の修正）
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};const ROOT=path.join(__dirname,'..');
// 1. manifest
const M=JSON.parse(fs.readFileSync(path.join(ROOT,'manifest.webmanifest'),'utf8'));const {execFileSync}=require('child_process');
const size=f=>execFileSync('python3',['-c',`from PIL import Image;print('%dx%d'%Image.open('${path.join(ROOT,f)}').size)`]).toString().trim();
R.manifest={name:M.name,start:M.start_url,display:M.display,icons:M.icons.map(i=>[i.sizes,size(i.src),i.purpose]),shots:M.screenshots.map(s=>[s.sizes,size(s.src),s.form_factor])};
ok('manifest',M.name&&M.short_name&&M.start_url&&M.scope&&M.display==='standalone'&&M.icons.every(i=>i.sizes===size(i.src))&&M.icons.some(i=>i.purpose==='maskable'&&i.sizes==='512x512')&&M.icons.some(i=>i.purpose==='any'&&i.sizes==='512x512')&&M.screenshots.every(s=>s.sizes===size(s.src))&&M.screenshots.some(s=>s.form_factor==='wide')&&M.screenshots.some(s=>s.form_factor==='narrow'));
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
ok('tuneOnce',html.split('/(window.__tune?__tune.rate(key):1)').length-1===1);
ok('manifestLink',/<link rel="manifest" href="manifest\.webmanifest">/.test(html));
const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const page=async(vp,url)=>{const cx=await b.newContext({viewport:vp});const pg=await cx.newPage();await require('./photo_fixture')(pg);const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
 await pg.addInitScript(()=>{try{localStorage.setItem('saww.billingTest',JSON.stringify({status:'live',apiBase:'http://localhost:9/',publicKey:{kty:'EC'},paymentLink:'https://buy.stripe.com/test_x',portalLink:'https://billing.stripe.com/p/login/test'}))}catch(e){}});
 await pg.goto('http://localhost:8765/'+url);await pg.waitForTimeout(1300);return {cx,pg,errs}};
// 2. 殻ごとの購入の欄
for(const s of ['web','desktop','msstore','ios','play']){const {cx,pg}=await page({width:1280,height:800},'index.html'+(s==='web'?'':'?app='+s));
 R['shell_'+s]=await pg.evaluate(()=>{const v=e=>!!e&&!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length);return {name:__shell.name,np:__shell.noPurchase,plans:v(document.getElementById('plansSection')),buyLinks:[...document.querySelectorAll('a[href*="buy.stripe.com"]')].filter(v).length,data:document.documentElement.dataset.shell,legal:v(document.getElementById('footLegal'))}});
 const r=R['shell_'+s],strict=['ios','play'].includes(s);ok('shell_'+s,r.name===s&&r.data===s&&r.np===strict&&(strict?!r.plans&&r.buyLinks===0&&!r.legal:r.plans&&r.legal));
 if(s==='ios'){await pg.goto('http://localhost:8765/index.html');await pg.waitForTimeout(600);ok('shellSticky',await pg.evaluate(()=>__shell.name==='ios'))}await cx.close()}
// 3. ?open=daw・足元
{const {cx,pg,errs}=await page({width:390,height:844},'index.html?open=daw');await pg.waitForTimeout(800);
 R.openDaw=await pg.evaluate(()=>!document.getElementById('daw').hidden);ok('openDaw',R.openDaw);await pg.evaluate(()=>__daw.close());
 R.foot=await pg.evaluate(()=>['footAppLink','footPrivacy','footLegal'].map(id=>{const a=document.getElementById(id);return a&&a.getAttribute('href')}));ok('foot',R.foot.join()==='app.html,privacy.html,legal.html');
 ok('footInstallHidden',await pg.evaluate(()=>document.getElementById('footInstall').hidden));
 await pg.selectOption('#langSelect','en');await pg.waitForTimeout(300);R.footEn=await pg.evaluate(()=>document.getElementById('footApp').textContent);ok('footEn',/Privacy policy/.test(R.footEn)&&!/[぀-ヿ一-鿿]/.test(R.footEn));
 R.idxErrs=errs.filter(e=>!/localhost:9|Failed to load resource/.test(e));ok('idxErrs',R.idxErrs.length===0);await cx.close()}
// 4. privacy.html・app.html
for(const f of ['privacy.html','app.html']){const {cx,pg,errs}=await page({width:390,height:844},f);
 R[f]=await pg.evaluate(()=>({h1:document.querySelector('h1').textContent,over:document.documentElement.scrollWidth-innerWidth,links:[...document.querySelectorAll('a')].map(a=>a.getAttribute('href')).filter(h=>/releases\/latest\/download/.test(h||''))}));
 ok(f,R[f].over<=0&&errs.length===0&&(f!=='app.html'||R[f].links.length===2));await cx.close()}
await b.close();console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL '+fail.join(','):'ALL PASS');process.exit(fail.length?1:0)})();
