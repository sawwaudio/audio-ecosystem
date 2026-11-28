// v0.93 みんなの声の画面のテスト。課金サーバーは偽物（route・メモリ）。python3 -m http.server 8765 で配信して実行する。
// サーバーが答えない間は欄を出さない／一覧が横に並ぶ（横スクロール）／名前と本文は文字として出す（HTML を解釈しない）／使用感を送るとすぐ載る／改善案は載らない／リンク入りは送る前に止める／
// サーバーの断り（limit）の案内／声から直したこと／英語／390px ではみ出さない／コンソールエラー0。
const {chromium}=require('playwright');(async()=>{
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};const errs=[];
const CFG={status:'live',apiBase:'https://billing.test',publicKey:null,paymentLink:'',portalLink:''};
const b=await chromium.launch();
async function page({down=false}={}){const cx=await b.newContext({viewport:{width:390,height:900},locale:'ja-JP'});const pg=await cx.newPage();pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>{if(m.type()==='error'&&!/net::|Failed to load|favicon|404|503/.test(m.text()))errs.push(m.text())});
 const st={items:[{id:'a1',name:'森の人',text:'雨の音にディレイ。\n夜にちょうどいい。',at:1764300000},{id:'a2',name:'<b>x</b>',text:'<img src=x onerror=alert(1)>タグは文字のまま',at:1764200000},...[3,4,5,6].map(i=>({id:'a'+i,name:'user'+i,text:'とても良いアプリです '+i,at:1764100000-i}))],done:[{note:'ルーパーのボタンを大きくしました',at:1764300000,ver:'v0.93'}],ideas:{received:3,done:1}},posts=[];let limit=false;
 await pg.route('https://billing.test/**',async r=>{const q=r.request(),u=new URL(q.url()),m=q.method();const J=(o,s=200)=>r.fulfill({status:s,contentType:'application/json',headers:{'Access-Control-Allow-Origin':'*'},body:JSON.stringify(o)});
  if(m==='OPTIONS')return r.fulfill({status:204,headers:{'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET, POST','Access-Control-Allow-Headers':'Content-Type'}});
  if(u.pathname!=='/voices'||down)return r.fulfill({status:404,body:'not found'});
  if(m==='GET')return J({ok:true,...st});
  const body=JSON.parse(q.postData()||'{}');posts.push(body);if(limit)return J({ok:false,error:'limit'},429);
  if(body.kind==='voice'){const it={id:'n'+posts.length,name:body.name,text:body.text,at:1764400000};st.items.unshift(it);return J({ok:true,kind:'voice',id:it.id,item:it})}return J({ok:true,kind:'idea',id:'i'+posts.length})});
 await pg.goto('http://localhost:8765/index.html?lang=ja');await pg.evaluate(c=>{localStorage.clear();localStorage.setItem('saww.billingTest',JSON.stringify(c))},CFG);await pg.reload();await pg.waitForTimeout(1200);await pg.evaluate(()=>window.scrollTo(0,document.body.scrollHeight));await pg.waitForTimeout(800);
 return {pg,cx,posts,setLimit:v=>{limit=v}}}
// 最初は読み込まない（下まで来たら読み込む）
{const cx=await b.newContext({viewport:{width:390,height:900}});const p2=await cx.newPage();const hits=[];await p2.route('https://billing.test/**',r=>{hits.push(r.request().url());r.fulfill({status:404,body:''})});await p2.goto('http://localhost:8765/index.html?lang=ja');await p2.evaluate(c=>{localStorage.setItem('saww.billingTest',JSON.stringify(c))},CFG);await p2.reload();await p2.waitForTimeout(1500);ok('lazy',hits.length===0);await cx.close()}
// サーバーが答えない
// 最初は読み込まない（下まで来たら読み込む）
{const cx=await b.newContext({viewport:{width:390,height:900}});const p2=await cx.newPage();const hits=[];await p2.route('https://billing.test/**',r=>{hits.push(r.request().url());r.fulfill({status:404,body:''})});await p2.goto('http://localhost:8765/index.html?lang=ja');await p2.evaluate(c=>{localStorage.setItem('saww.billingTest',JSON.stringify(c))},CFG);await p2.reload();await p2.waitForTimeout(1500);ok('lazy',hits.length===0);await cx.close()}
{const {pg,cx}=await page({down:true});ok('hidden_when_down',await pg.evaluate(()=>document.getElementById('voicesSection').hidden));await cx.close()}
const {pg,posts,setLimit}=await page();
R.list=await pg.evaluate(()=>{const s=document.getElementById('voicesSection'),tr=document.getElementById('voicesTrack');const cards=[...tr.querySelectorAll('.voiceCard')];
 return {shown:!s.hidden,n:cards.length,first:cards[0].querySelector('.voiceName').textContent,nl:cards[0].querySelector('.voiceText').textContent.includes('\n'),xss:!tr.querySelector('img,b')&&cards[1].querySelector('.voiceName').textContent==='<b>x</b>',
  scroll:tr.scrollWidth>tr.clientWidth,row:new Set(cards.map(c=>Math.round(c.getBoundingClientRect().top))).size===1,done:document.getElementById('voicesDoneList').textContent.includes('ルーパーのボタン'),bottom:s.previousElementSibling&&s.previousElementSibling.id==='siteSection'&&s.nextElementSibling.id==='voicesSentinel'}});
ok('list',R.list.shown&&R.list.n===6&&R.list.first==='森の人'&&R.list.nl&&R.list.scroll&&R.list.row&&R.list.bottom);ok('no_html',R.list.xss);ok('done_list',R.list.done);
// 横に流れる（動きを減らす設定でない時）
const s0=await pg.evaluate(()=>{const t=document.getElementById('voicesTrack');t.scrollIntoView();return t.scrollLeft});await pg.waitForTimeout(1500);R.drift=await pg.evaluate(()=>document.getElementById('voicesTrack').scrollLeft)-s0;ok('drifts',R.drift>3);
// 送る：使用感
await pg.evaluate(()=>{document.getElementById('voicesForm').open=true});
await pg.fill('#voiceName','そうた');await pg.fill('#voiceText','カセットのペダルが好き');R.count=await pg.textContent('#voiceCount');await pg.click('#voiceSend');await pg.waitForTimeout(400);
R.sent=await pg.evaluate(()=>({first:document.querySelector('#voicesTrack .voiceCard .voiceText').textContent,msg:document.getElementById('voiceMsg').textContent,cleared:document.getElementById('voiceText').value===''}));
ok('send_voice',posts[0]&&posts[0].kind==='voice'&&posts[0].name==='そうた'&&posts[0].hp===''&&R.sent.first==='カセットのペダルが好き'&&R.sent.msg.includes('載りました')&&R.sent.cleared&&R.count==='11 / 400');
// 送る：改善案（載らない）
await pg.click('.voiceKind[data-kind="idea"]');R.idea0=await pg.evaluate(()=>({btn:document.getElementById('voiceSend').textContent,hint:!document.getElementById('voiceHintIdea').hidden,pressed:document.querySelector('.voiceKind[data-kind="idea"]').getAttribute('aria-pressed')}));
await pg.fill('#voiceText','ルーパーの音量を細かくしたい');await pg.click('#voiceSend');await pg.waitForTimeout(400);
R.idea=await pg.evaluate(()=>({n:document.querySelectorAll('#voicesTrack .voiceCard').length,msg:document.getElementById('voiceMsg').textContent}));
ok('send_idea',posts[1]&&posts[1].kind==='idea'&&R.idea.n===7&&R.idea.msg.includes('開発に届きました')&&R.idea0.btn==='改善案を送る'&&R.idea0.hint&&R.idea0.pressed==='true');
// リンク入りは送らない
await pg.fill('#voiceText','くわしくは https://example.com へ');await pg.click('#voiceSend');await pg.waitForTimeout(200);
ok('link_blocked',posts.length===2&&(await pg.textContent('#voiceMsg')).includes('リンク'));
await pg.fill('#voiceText','あ');await pg.click('#voiceSend');ok('short_blocked',posts.length===2&&(await pg.textContent('#voiceMsg')).includes('4文字'));
// サーバーの断り
setLimit(true);await pg.fill('#voiceText','もう一度送ってみる');await pg.click('#voiceSend');await pg.waitForTimeout(400);ok('limit_msg',(await pg.textContent('#voiceMsg')).includes('上限'));
// 英語：欄の決まった文言に日本語が残らない（投稿の中身は除く）
await pg.selectOption('#langSelect','en');await pg.waitForTimeout(500);
R.en=await pg.evaluate(()=>{const s=document.getElementById('voicesSection');const jp=/[぀-ヿ一-鿿]/,left=[];const w=document.createTreeWalker(s,NodeFilter.SHOW_TEXT);let n;
 while(n=w.nextNode()){if(n.parentElement.closest('[data-i18n-skip]'))continue;const t=n.nodeValue.trim();if(t&&jp.test(t))left.push(t)}
 for(const e of s.querySelectorAll('[aria-label],[placeholder]'))for(const a of ['aria-label','placeholder']){const v=e.getAttribute(a);if(v&&jp.test(v))left.push('@'+v)}
 return {left:[...new Set(left)].slice(0,10),h:document.getElementById('voicesH').textContent,btn:document.getElementById('voiceSend').textContent}});
ok('english',R.en.left.length===0&&R.en.h==='Voices from players'&&R.en.btn==='Send idea');
ok('overflow',await pg.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0);
await pg.evaluate(()=>document.getElementById('voicesSection').scrollIntoView());await pg.screenshot({path:'/tmp/voices.png'});
R.errs=errs;ok('no_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})();
