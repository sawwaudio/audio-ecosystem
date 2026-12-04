// v1.04 プランごとのペダル・DAW のテスト（オーナー 2026-12-04）。python3 -m http.server 8765 で本体を配信して実行する。
// 無料＝マルチリバーブ・マルチコーラス／SEMI-PRO＝＋デジタルディレイ・フェイザー・トレモロ／PRO＝すべて。DAW は PRO。年末の無料開放（open）はすべて。
// ロック画面の画像（Media Session）が角まで背景のある正方形であること。
const {chromium}=require('playwright');const {webcrypto:wc}=require('crypto');(async()=>{
const APP='http://localhost:8765/index.html?lang=ja';const R={},fail=[];const ok=(k,c)=>{R[k]=!!c;if(!c)fail.push(k)};const errs=[];
const kp=await wc.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify']);const pub=await wc.subtle.exportKey('jwk',kp.publicKey);
const kp2=await wc.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify']);
const b64u=b=>Buffer.from(b).toString('base64url');
const sign=async(payload,key=kp.privateKey)=>{const h=b64u(JSON.stringify({alg:'ES256',typ:'JWT',kid:'test'})),p=b64u(JSON.stringify(payload));const s=await wc.subtle.sign({name:'ECDSA',hash:'SHA-256'},key,Buffer.from(h+'.'+p));return h+'.'+p+'.'+b64u(s)};
const AFTER='2027-02-01T00:00:00Z',OPEN='2026-11-20T00:00:00Z';
const token=(plan,when=AFTER,days=30,extra={})=>{const t=Math.floor(Date.parse(when)/1000);return sign({sub:'cus_t',plan,...(plan==='pro'?{cap:['export','sampler']}:plan==='semi'?{cap:[]}:{}),st:'active',pe:t+days*86400,iat:t,exp:t+days*86400,...extra})};
const ticket=async(when,key)=>{const t=Math.floor(Date.parse(when)/1000);return sign({typ:'export',sub:'cus_t',plan:'pro',kind:'preset',iat:t,exp:t+300},key)};
const CFG={status:'live',apiBase:'https://billing.test',publicKey:{kty:'EC',crv:'P-256',x:pub.x,y:pub.y},paymentLink:'https://buy.stripe.com/test_pro',annualPaymentLink:'https://buy.stripe.com/test_year',portalLink:'https://billing.stripe.com/p/login/test',semiPaymentLink:'https://buy.stripe.com/test_semi',semiAnnualPaymentLink:'https://buy.stripe.com/test_semi_year'};
const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
// server: 'ok'（許可）・'free'（解約済み）・'semi'・'down'（届かない）・'forged'（別の鍵の許可）
async function page({cfg=CFG,tok=null,when=AFTER,server='down'}={}){const cx=await b.newContext({viewport:{width:390,height:844},locale:'ja-JP',acceptDownloads:true});const pg=await cx.newPage();
 pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));const calls=[];
 await pg.route('https://billing.test/**',async r=>{const u=new URL(r.request().url());calls.push(u.pathname);
  if(u.pathname==='/export/authorize'){if(server==='ok')return r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true,plan:'pro',ticket:await ticket(when)})});
   if(server==='forged')return r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true,plan:'pro',ticket:await ticket(when,kp2.privateKey)})});
   if(server==='free')return r.fulfill({status:403,contentType:'application/json',body:JSON.stringify({ok:false,plan:'free',status:'canceled'})});
   if(server==='semi')return r.fulfill({status:403,contentType:'application/json',body:JSON.stringify({ok:false,plan:'semi',token:await token('semi',when)})})}
  return r.fulfill({status:503,body:''})});
 await pg.clock.install({time:new Date(when)});
 await pg.goto(APP,{waitUntil:'domcontentloaded'});await pg.evaluate(([c,t])=>{localStorage.clear();localStorage.setItem('saww.billingTest',JSON.stringify(c));if(t)localStorage.setItem('saww.pro',t)},[cfg,tok]);
 await pg.reload({waitUntil:'domcontentloaded'});await pg.waitForTimeout(1500);const dls=[];pg.on('download',d=>dls.push(d.suggestedFilename()));return {cx,pg,calls,dls}}

const T=pg=>pg.evaluate(async()=>{const P=window.__pedals;const r={plan:sawwEntitlement.plan};
 for(const id of ['reverb','reverb2','chorus','digitaldelay','phaser','tremolo','analog','shimmer'])r[id]=P.allowed(id);
 P.allOff&&P.allOff();const before=P.preset?JSON.stringify(P.preset()):'';r.addAnalog=P.add('analog');r.addReverb=P.add('reverb');
 const sec=document.getElementById('pedalSection');r.secLocked=sec.classList.contains('proLocked');
 document.getElementById('dawOpen').click();await new Promise(x=>setTimeout(x,500));r.daw=!document.getElementById('daw')||document.getElementById('daw').hidden?false:true;r.dawNote=!document.getElementById('dawLockNote').hidden;
 if(r.daw&&window.__daw)__daw.close();
 r.art=navigator.mediaSession&&navigator.mediaSession.metadata?navigator.mediaSession.metadata.artwork.map(a=>a.src.split('/').pop()):[];return r});
const out={};
{const {cx,pg}=await page({});out.free=await T(pg);if(process.env.SHOT){await pg.setViewportSize({width:390,height:900});await pg.evaluate(()=>{const d=document.getElementById('pedalSection');d.open=true;const c=document.getElementById('pdCatalog');if(c.hidden)document.getElementById('pdAdd').click();document.querySelector('.pdCatItem[data-pedal="digitaldelay"]').scrollIntoView({block:'center'})});await pg.waitForTimeout(400);await pg.screenshot({path:'/tmp/tier_free.png'})}await cx.close()}
{const {cx,pg}=await page({tok:await token('semi')});out.semi=await T(pg);await cx.close()}
{const {cx,pg}=await page({tok:await token('pro')});out.pro=await T(pg);await cx.close()}
{const {cx,pg}=await page({when:OPEN});out.open=await T(pg);await cx.close()}
R.out=out;const f=out.free,s=out.semi,p=out.pro,o=out.open;
ok('free_plan',f.plan==='free');ok('free_tiers',f.reverb&&f.reverb2&&f.chorus&&!f.digitaldelay&&!f.phaser&&!f.tremolo&&!f.analog&&!f.shimmer);ok('free_add',f.addAnalog===false&&f.addReverb===true&&!f.secLocked);ok('free_daw',!f.daw&&f.dawNote);
ok('semi_tiers',s.plan==='semi'&&s.reverb&&s.chorus&&s.digitaldelay&&s.phaser&&s.tremolo&&!s.analog&&!s.shimmer);ok('semi_daw',!s.daw);
ok('pro_all',p.plan==='pro'&&p.analog&&p.shimmer&&p.daw);ok('open_all',o.plan==='open'&&o.analog&&o.shimmer&&o.daw);
ok('artwork',f.art.join()==='artwork-96.png,artwork-192.png,artwork-256.png,artwork-512.png');
const fs=require('fs'),{execFileSync}=require('child_process');const corner=execFileSync('python3',['-c',"from PIL import Image;im=Image.open('assets/app/artwork-512.png');print(im.mode,im.getpixel((0,0)))"]).toString().trim();R.corner=corner;ok('art_opaque',/^RGB /.test(corner));
R.errs=errs;ok('errs',errs.length===0);await b.close();console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL '+fail.join(','):'ALL PASS');process.exit(fail.length?1:0)})();
