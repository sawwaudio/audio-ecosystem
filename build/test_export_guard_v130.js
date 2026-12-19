// 2026-12-19 書き出しの守りの回帰テスト。python3 -m http.server 8765 で本体を配信して実行する。
// オーナー（2026-12-19「音源を持ち出しても良い。ただ勝手に曲を作って書き出されたら困る」「強化してね」）：
// ・BILL.turnstileSiteKey がある時は、書き出しの前に人による操作かを確かめる（Cloudflare Turnstile。テストでは偽物の部品）
// ・確認が済まない・やめた・1日の上限：書き出さない。PRO の証明は消さない
// ・リール動画（無料）も確認を通す（/export/human）。確認のサーバーが届かない時は止めない
// ・音声（WAV・AIFF）の保存では、ファイルの情報欄に書き出しの番号を書き込む（音は変えない）
// ・turnstileSiteKey がない間は従来どおり（test_export_gate_v074.js）
const {chromium}=require('playwright');const {webcrypto:wc}=require('crypto');const fs=require('fs');(async()=>{
const APP='http://localhost:8765/index.html?lang=ja';const R={},fail=[];const ok=(k,c)=>{R[k]=!!c;if(!c)fail.push(k)};const errs=[];
const kp=await wc.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify']);const pub=await wc.subtle.exportKey('jwk',kp.publicKey);
const b64u=b=>Buffer.from(b).toString('base64url');
const sign=async payload=>{const h=b64u(JSON.stringify({alg:'ES256',typ:'JWT',kid:'test'})),p=b64u(JSON.stringify(payload));const s=await wc.subtle.sign({name:'ECDSA',hash:'SHA-256'},kp.privateKey,Buffer.from(h+'.'+p));return h+'.'+p+'.'+b64u(s)};
const WHEN='2027-02-01T00:00:00Z',T=Math.floor(Date.parse(WHEN)/1000),XID='0a1b2c3d4e5f60718293';
const proTok=()=>sign({sub:'cus_t',plan:'pro',cap:['export','sampler'],st:'active',pe:T+30*86400,iat:T,exp:T+30*86400});
const ticket=()=>sign({typ:'export',sub:'cus_t',plan:'pro',kind:'audio',xid:XID,iat:T,exp:T+300});
const CFG={status:'live',apiBase:'https://billing.test',turnstileSiteKey:'0x4AAAAAAAtest',publicKey:{kty:'EC',crv:'P-256',x:pub.x,y:pub.y},paymentLink:'https://buy.stripe.com/test_pro',portalLink:'https://billing.stripe.com/p/login/test'};
// 偽の Turnstile：human=pass（すぐ通る）・fail（失敗）・wait（押されるまで待つ＝やめるボタンを試す）
const TS=mode=>`window.turnstile={render(el,o){window.__tsOpts=o;const d=document.createElement('div');d.className='fakeTs';el.append(d);${mode==='pass'?"setTimeout(()=>o.callback('human-ok'),50)":mode==='fail'?"setTimeout(()=>o['error-callback'](),50)":''};return 'w1'},remove(){}}`;
const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
async function page({human='pass',server='ok',tok=true}={}){const cx=await b.newContext({viewport:{width:390,height:844},locale:'ja-JP',acceptDownloads:true});const pg=await cx.newPage();
 pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));const calls=[];
 await pg.route('https://challenges.cloudflare.com/**',r=>r.fulfill({status:200,contentType:'text/javascript',body:TS(human)}));
 await pg.route('https://billing.test/**',async r=>{const u=new URL(r.request().url());let body={};try{body=JSON.parse(r.request().postData()||'{}')}catch(e){}calls.push({path:u.pathname,body});
  if(u.pathname==='/export/authorize'){if(body.turnstile!=='human-ok')return r.fulfill({status:403,contentType:'application/json',body:'{"ok":false,"plan":"pro","error":"human"}'});
   if(server==='limit')return r.fulfill({status:429,contentType:'application/json',body:'{"ok":false,"plan":"pro","error":"limit"}'});
   return r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true,plan:'pro',ticket:await ticket(),xid:XID})})}
  if(u.pathname==='/export/human'){if(server==='down')return r.fulfill({status:503,body:''});if(server==='limit')return r.fulfill({status:429,contentType:'application/json',body:'{"ok":false,"error":"limit"}'});
   return r.fulfill({status:body.turnstile==='human-ok'?200:403,contentType:'application/json',body:JSON.stringify(body.turnstile==='human-ok'?{ok:true,xid:XID}:{ok:false,error:'human'})})}
  return r.fulfill({status:503,body:''})});
 await pg.clock.install({time:new Date(WHEN)});
 await pg.goto(APP,{waitUntil:'domcontentloaded'});const t=tok?await proTok():null;
 await pg.evaluate(([c,t])=>{localStorage.clear();localStorage.setItem('saww.billingTest',JSON.stringify(c));if(t)localStorage.setItem('saww.pro',t)},[CFG,t]);
 await pg.reload({waitUntil:'domcontentloaded'});await pg.waitForTimeout(1500);const dls=[];pg.on('download',d=>dls.push(d));return {cx,pg,calls,dls}}
// 書き出しの判定を通ったら、音声ファイルとして保存する（どの書き出し口も a.click() で保存する。その共通の出口を試す）
const exportWav=(pg,kind='audio')=>pg.evaluate(async kind=>{const ok=await exportGate(kind,m=>{document.getElementById('message').textContent=m});if(!ok)return {ok,msg:document.getElementById('message').textContent};
 const n=800,ab=new ArrayBuffer(44+n*2),v=new DataView(ab),w=(o,s)=>{for(let i=0;i<4;i++)v.setUint8(o+i,s.charCodeAt(i))};
 w(0,'RIFF');v.setUint32(4,36+n*2,true);w(8,'WAVE');w(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,8000,true);v.setUint32(28,16000,true);v.setUint16(32,2,true);v.setUint16(34,16,true);w(36,'data');v.setUint32(40,n*2,true);
 for(let i=0;i<n;i++)v.setInt16(44+i*2,Math.round(8000*Math.sin(i/5)),true);
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([ab],{type:'audio/wav'}));a.download='saww-test.wav';document.body.append(a);a.click();a.remove();return {ok,len:ab.byteLength}},kind);
const info=buf=>{const s=buf.toString('latin1');const i=s.indexOf('ISRC');return i<0?'':s.slice(i+8,i+8+buf.readUInt32LE(i+4)).replace(/\0+$/,'')};
// 1. PRO・人の操作：確認が出て、許可に確認の結果が付き、保存した WAV に番号が入る（音は同じ）
{const {cx,pg,calls,dls}=await page();R.dialogShown=await pg.evaluate(()=>{exportGate('audio');return new Promise(r=>setTimeout(()=>r(!!document.querySelector('dialog.humanCheck .fakeTs')),20))});
 await pg.waitForTimeout(500);R.pass=await exportWav(pg);await pg.waitForTimeout(1200);
 const au=calls.filter(c=>c.path==='/export/authorize');ok('pro_human_dialog',R.dialogShown);
 ok('pro_human_sent',R.pass.ok&&au.length>=1&&au.every(c=>c.body.turnstile==='human-ok'&&c.body.kind==='audio'));
 const f=dls.find(d=>/saww-test\.wav$/.test(d.suggestedFilename()));const buf=f?fs.readFileSync(await f.path()):Buffer.alloc(0);R.stamp=info(buf);
 ok('wav_stamped',new RegExp('#'+XID).test(R.stamp)&&/not permitted/.test(R.stamp)&&buf.readUInt32LE(4)===buf.length-8&&buf.length>R.pass.len&&buf.readInt16LE(44+2*7)===Math.round(8000*Math.sin(7/5)));
 ok('one_download',dls.filter(d=>/saww-test\.wav$/.test(d.suggestedFilename())).length===1);
 R.planAfter=await pg.evaluate(()=>sawwEntitlement.plan);ok('dialog_closed',await pg.evaluate(()=>!document.querySelector('dialog.humanCheck')));await cx.close()}
// 2. 確認に失敗：書き出さない・PRO のまま・案内が出る
{const {cx,pg,calls,dls}=await page({human:'fail'});R.fail=await exportWav(pg);await pg.waitForTimeout(600);
 ok('fail_blocks',!R.fail.ok&&/人による操作/.test(R.fail.msg)&&dls.length===0&&!calls.some(c=>c.path==='/export/authorize'));
 ok('fail_keeps_pro',await pg.evaluate(()=>sawwEntitlement.plan==='pro'&&!!localStorage.getItem('saww.pro')));await cx.close()}
// 3. やめる：書き出さない
{const {cx,pg,dls}=await page({human:'wait'});const p=exportWav(pg);await pg.waitForTimeout(400);await pg.click('dialog.humanCheck button');R.cancel=await p;await pg.waitForTimeout(400);
 ok('cancel_blocks',!R.cancel.ok&&dls.length===0&&await pg.evaluate(()=>!document.querySelector('dialog.humanCheck')));await cx.close()}
// 4. 1日の上限：書き出さない・案内が出る・PRO のまま
{const {cx,pg,dls}=await page({server:'limit'});R.limit=await exportWav(pg);await pg.waitForTimeout(500);
 ok('limit_blocks',!R.limit.ok&&/上限/.test(R.limit.msg)&&dls.length===0&&await pg.evaluate(()=>sawwEntitlement.plan==='pro'));await cx.close()}
// 5. 無料のリール動画：確認を通して /export/human へ・確認のサーバーが届かない時は止めない
{const {cx,pg,calls}=await page({tok:false});R.reel=await pg.evaluate(()=>exportGate('video'));
 const h=calls.find(c=>c.path==='/export/human');ok('reel_human',R.reel&&h&&h.body.turnstile==='human-ok'&&h.body.kind==='video'&&/^[a-z0-9]{12,40}$/.test(h.body.ref));await cx.close()}
{const {cx,pg}=await page({tok:false,server:'down'});ok('reel_server_down_ok',await pg.evaluate(()=>exportGate('video')));await cx.close()}
// 6. 鍵がない時：確認を出さず、Turnstile も読み込まない（従来どおり）。番号の代わりに端末の ID を書き込む
{const {cx,pg,calls,dls}=await page();await pg.evaluate(c=>{c.turnstileSiteKey='';localStorage.setItem('saww.billingTest',JSON.stringify(c))},CFG);
 await pg.unroute('https://billing.test/**');await pg.route('https://billing.test/**',async r=>{calls.push({path:new URL(r.request().url()).pathname});r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true,plan:'pro',ticket:await ticket()})})});
 let tsLoaded=false;await pg.route('https://challenges.cloudflare.com/**',r=>{tsLoaded=true;r.abort()});
 await pg.reload({waitUntil:'domcontentloaded'});await pg.waitForTimeout(1500);R.nokey=await exportWav(pg);await pg.waitForTimeout(1200);
 const f=dls.find(d=>/saww-test\.wav$/.test(d.suggestedFilename()));R.nokeyStamp=f?info(fs.readFileSync(await f.path())):'';
 ok('no_key_unchanged',R.nokey.ok&&!tsLoaded&&calls.some(c=>c.path==='/export/authorize')&&new RegExp('#'+XID).test(R.nokeyStamp));
 ok('video_no_key_no_call',await pg.evaluate(()=>exportGate('video'))&&!calls.some(c=>c.path==='/export/human'));await cx.close()}
// 7. AIFF にも番号が入る（ANNO）・音声以外の保存は変えない
{const {cx,pg}=await page();R.aiff=await pg.evaluate(()=>{const u=new Uint8Array(54),v=new DataView(u.buffer),w=(o,s)=>{for(let i=0;i<4;i++)u[o+i]=s.charCodeAt(i)};w(0,'FORM');v.setUint32(4,46);w(8,'AIFF');w(12,'COMM');v.setUint32(16,18);w(38,'SSND');v.setUint32(42,8);
  const out=sawwStampAudio(u.buffer,'x.aiff'),dv=new DataView(out.buffer),s=new TextDecoder('latin1').decode(out);return {size:dv.getUint32(4),len:out.length,anno:s.indexOf('ANNO')===54,text:/saww audio ecosystem export/.test(s),same:sawwStampAudio(new TextEncoder().encode('{"a":1}').buffer,'x.json').length===7}});
 ok('aiff_stamped',R.aiff.size===R.aiff.len-8&&R.aiff.anno&&R.aiff.text&&R.aiff.same);await cx.close()}
ok('no_page_errors',errs.length===0);R.errs=errs;
await b.close();console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');process.exit(fail.length?1:0)})();
