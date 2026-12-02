// v0.97 管理者を使いやすく・ページの一番下（Instagram・管理者）のテスト。python3 -m http.server 8765 で配信して実行する。
// 管理者でない時は「⚙ 管理」が出ない・一番下に Instagram（@saww_audio_ecosystem・新しいタブ）と「管理者」（?admin）／?admin で登録の画面／
// 管理者パスで入ると「⚙ 管理」→ 引き出し（状態・声と改善案・録音の審査）／改善案を「直した」・使用感を非表示（署名ヘッダー付き）／Esc で閉じる／英語／390px／エラー0
const {chromium}=require('playwright');const {webcrypto:wc}=require('crypto');(async()=>{
const APP='http://localhost:8765/index.html?lang=ja';const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};const errs=[];
const b64u=b=>Buffer.from(b).toString('base64url');
const sk=await wc.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify']);const sp=await wc.subtle.exportKey('jwk',sk.publicKey);
const kp=await wc.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify']);const pub=await wc.subtle.exportKey('jwk',kp.publicKey);
const CFG={status:'live',apiBase:'https://billing.test',publicKey:{kty:'EC',crv:'P-256',x:pub.x,y:pub.y},paymentLink:'',portalLink:'',studioPublicKey:{kty:'EC',crv:'P-256',x:sp.x,y:sp.y}};
const b=await chromium.launch();
async function page(url=APP){const cx=await b.newContext({viewport:{width:390,height:844},locale:'ja-JP'});const pg=await cx.newPage();pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>{if(m.type()==='error'&&!/net::|Failed to load|favicon|40[134]|503/.test(m.text()))errs.push(m.text())});
 const calls=[];const st={ideas:[{id:'idea000001',name:'A',text:'ルーパーのボタンを大きく',at:1764300000,status:'new',note:''}],voices:[{id:'voice00001',name:'森の人',text:'雨の音が好き',at:1764300000}]};
 await pg.route('https://billing.test/**',async r=>{const q=r.request(),u=new URL(q.url()),h=q.headers();calls.push({m:q.method(),p:u.pathname,admin:h['x-saww-admin']||'',body:q.postData()||''});const J=(o,s=200)=>r.fulfill({status:s,contentType:'application/json',headers:{'Access-Control-Allow-Origin':'*'},body:JSON.stringify(o)});
  if(q.method()==='OPTIONS')return r.fulfill({status:204,headers:{'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'*'}});
  if(u.pathname==='/')return J({ok:true});
  if(u.pathname==='/admin/voices'){if(!h['x-saww-admin'])return J({ok:false},401);return J({ok:true,...st})}
  if(u.pathname.startsWith('/admin/ideas/')){const b=JSON.parse(q.postData()||'{}');st.ideas[0].status=b.status;st.ideas[0].note=b.note||'';return J({ok:true,idea:st.ideas[0]})}
  if(u.pathname.endsWith('/hide')){const b=JSON.parse(q.postData()||'{}');st.voices[0].hidden=b.hidden;return J({ok:true})}
  if(u.pathname==='/voices')return J({ok:true,items:[],done:[],ideas:{received:0,done:0}});
  if(u.pathname.startsWith('/admin/recordings'))return J({ok:true,autoCredit:false,limit:5,items:[],monthApproved:0});
  return r.fulfill({status:404,body:''})});
 await pg.goto(APP);await pg.evaluate(c=>{localStorage.clear();localStorage.setItem('saww.billingTest',JSON.stringify(c))},CFG);await pg.goto(url);await pg.waitForTimeout(1500);return {cx,pg,calls}}
// 1. ふつうの人
{const {cx,pg}=await page();R.foot=await pg.evaluate(()=>{const ig=document.getElementById('footIg'),ad=document.getElementById('footAdmin'),f=document.getElementById('siteFoot');return {ig:ig.href,tgt:ig.target,rel:ig.rel,txt:ig.textContent,ad:ad.getAttribute('href'),last:f.getBoundingClientRect().top>document.getElementById('siteSection').getBoundingClientRect().top,fab:!!document.getElementById('adminFab')}});
 ok('footer',R.foot.ig==='https://www.instagram.com/saww_audio_ecosystem/'&&R.foot.tgt==='_blank'&&/noopener/.test(R.foot.rel)&&R.foot.txt.includes('@saww_audio_ecosystem')&&R.foot.ad==='?admin#planAccount'&&R.foot.last);ok('no_fab_for_users',!R.foot.fab);await cx.close()}
// 2. ?admin で登録の画面
{const {cx,pg}=await page('http://localhost:8765/index.html?lang=ja&admin');await pg.waitForTimeout(800);R.setup=await pg.evaluate(()=>!!document.getElementById('deviceSetup'));ok('admin_param_setup',R.setup);await cx.close()}
// 3. 管理者
{const t=Math.floor(Date.now()/1000),body=b64u(JSON.stringify({role:'studio-admin',aud:'http://localhost:8765/',iat:t,exp:t+600})),pass=body+'.'+b64u(await wc.subtle.sign({name:'ECDSA',hash:'SHA-256'},sk.privateKey,Buffer.from(body)));
 const {cx,pg,calls}=await page();await pg.evaluate(p=>{location.hash='saww-admin='+p;location.reload()},pass);await pg.waitForTimeout(2200);
 R.fab=await pg.evaluate(()=>{const f=document.getElementById('adminFab');return f&&{txt:f.textContent,pos:getComputedStyle(f).position,foot:document.getElementById('footAdmin').textContent}});
 ok('fab',R.fab&&R.fab.txt.includes('管理')&&R.fab.pos==='fixed'&&R.fab.foot==='管理を開く');
 await pg.click('#adminFab');await pg.waitForTimeout(500);
 R.drawer=await pg.evaluate(()=>{const d=document.getElementById('adminDrawer');return d&&{tabs:[...d.querySelectorAll('.admTabs button')].map(b=>b.textContent),status:!!d.querySelector('#adminPanel'),modal:d.getAttribute('aria-modal')}});
 ok('drawer',R.drawer&&R.drawer.tabs.length===3&&R.drawer.status&&R.drawer.modal==='true');
 await pg.click('.admTabs button[data-tab="voices"]');await pg.waitForTimeout(800);
 await pg.screenshot({path:'/tmp/adm.png'});R.voices=await pg.evaluate(()=>({items:document.querySelectorAll('#admVoices .admItem').length,msg:document.querySelector('#admVoices [role="status"]').textContent}));
 ok('voices_list',R.voices.items===2&&R.voices.msg.includes('新着 1'));
 pg.once('dialog',d=>d.accept('ボタンを大きくしました'));await pg.click('#admVoices .admItem[data-status="new"] button[data-act="done"]');await pg.waitForTimeout(900);
 const post=calls.find(c=>c.p==='/admin/ideas/idea000001');R.post=post&&{admin:post.admin.slice(0,5),body:post.body};
 ok('idea_done',R.post&&R.post.admin==='pass.'&&/"status":"done"/.test(R.post.body)&&/大きくしました/.test(R.post.body)&&await pg.evaluate(()=>!!document.querySelector('#admVoices .admItem[data-status="done"]')));
 await pg.evaluate(()=>[...document.querySelectorAll('#admVoices .admItem>button')].find(b=>/非表示/.test(b.textContent)).click());await pg.waitForTimeout(900);
 ok('voice_hide',calls.some(c=>c.p==='/admin/voices/voice00001/hide'&&c.admin.startsWith('pass.'))&&await pg.evaluate(()=>!!document.querySelector('#admVoices .admItem[data-hidden="true"]')));
 await pg.click('.admTabs button[data-tab="rec"]');await pg.waitForTimeout(500);ok('rec_tab',await pg.evaluate(()=>!!document.querySelector('#adminDrawer #adminRec')));
 R.overflow=await pg.evaluate(()=>{const s=document.querySelector('.admSheet');return s.scrollWidth-s.clientWidth});ok('drawer_fits',R.overflow<=0);
 await pg.keyboard.press('Escape');await pg.waitForTimeout(200);ok('esc_close',await pg.evaluate(()=>!document.getElementById('adminDrawer')));
 await pg.selectOption('#langSelect','en');await pg.waitForTimeout(500);R.en=await pg.evaluate(()=>({fab:document.getElementById('adminFab').textContent,ig:document.querySelector('.footIgText').textContent}));
 ok('english',/Admin/.test(R.en.fab)&&R.en.ig==='See new nature-sound videos on Instagram');
 ok('overflow',await pg.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0);await cx.close()}
R.errs=errs;ok('no_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})().catch(e=>{console.error(e);process.exit(1)});
