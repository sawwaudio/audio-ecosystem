// v1.06 利用規約のテスト。python3 -m http.server 8765 で配信して実行する。
// 確認：terms.html（必要な条項・消費者契約法に合わせた責任の制限の書き方・英語版・390px・エラー0）／各ページからのリンク／アプリの足元のリンク（英語・ストア版でも出る）／
// 購入の前の「お申し込みの前に」と同意のチェックに利用規約のリンク／特商法の表記に SEMI-PRO の価格／英語表示で日本語が残らない。
const {chromium}=require('playwright');const fs=require('fs'),path=require('path');(async()=>{
const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};const errs=[];
const watch=pg=>{pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));pg.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('CONSOLE '+m.text())})};
const overflow=pg=>pg.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
// 1. terms.html
{const cx=await b.newContext({viewport:{width:390,height:844}});const pg=await cx.newPage();watch(pg);await pg.goto('http://localhost:8765/terms.html');
 const t=await pg.evaluate(()=>({title:document.title,h2:[...document.querySelectorAll('h2')].map(h=>h.textContent),text:document.body.innerText,links:[...document.querySelectorAll('a')].map(a=>a.getAttribute('href'))}));
 R.h2=t.h2;ok('terms_title',/^利用規約/.test(t.title));
 const need=['適用','プランと料金','書き出した物の権利','禁止事項','健康と安全','データの保存','保証しないこと','責任の制限','規約の変更','準拠法'];ok('terms_sections',need.every(k=>t.h2.some(h=>h.includes(k))));
 ok('liability_carveout',/故意または重大な過失による場合[^。]*適用しません/.test(t.text)&&/消費者契約法/.test(t.text)&&/1,000円/.test(t.text));
 ok('no_health_claims',/医療機器ではなく/.test(t.text)&&/聴力/.test(t.text));
 ok('english',t.h2.some(h=>/Terms of Use \(English\)/.test(h))&&/Japanese version prevails/.test(t.text));
 ok('no_address_or_phone',!/〒|\d{2,4}-\d{2,4}-\d{3,4}/.test(t.text));
 const missing=[];for(const h of t.links)if(h&&!/^(mailto:|#|\.\/$)/.test(h)){const r=await pg.request.get('http://localhost:8765/'+h);if(r.status()!==200)missing.push(h)}R.badLinks=missing;ok('terms_links',missing.length===0);
 ok('terms_390',(await overflow(pg))<=0);
 for(const p of ['legal.html','privacy.html','app.html','recording-program.html','ai-policy.html']){await pg.goto('http://localhost:8765/'+p);ok('link_from_'+p,await pg.evaluate(()=>!!document.querySelector('a[href="terms.html"]')))}
 await pg.goto('http://localhost:8765/legal.html');const lg=await pg.evaluate(()=>document.body.innerText);ok('legal_semi_price',/SEMI-PRO：月額 5\.00 米ドル/.test(lg)&&/US\$50\.00/.test(lg)&&/PRO：月額 9\.99/.test(lg));ok('legal_390',(await overflow(pg))<=0);
 await cx.close()}
// 2. アプリ：足元・お申し込みの前に・英語
{const cx=await b.newContext({viewport:{width:390,height:844}});const pg=await cx.newPage();watch(pg);await require('./photo_fixture')(pg);
 await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{localStorage.clear()});await pg.reload();await pg.waitForTimeout(1200);
 ok('version',/v1\.0[6-9]|v1\.[1-9]/.test(await pg.evaluate(()=>document.querySelector('meta[name=app-version]').content)));/* v1.29: 版は meta app-version */
 R.foot=await pg.evaluate(()=>{const a=document.getElementById('footTerms');return a&&{href:a.getAttribute('href'),text:a.textContent,hidden:a.hidden}});ok('foot_link',R.foot&&R.foot.href==='terms.html'&&R.foot.text==='利用規約'&&!R.foot.hidden);
 R.pre=await pg.evaluate(()=>{const t=document.querySelector('#subTerms .subTermsAgree');return t&&{text:t.textContent,href:t.querySelector('a')?.getAttribute('href')}});ok('presale_terms_link',R.pre&&R.pre.href==='terms.html'&&/利用規約に同意したものとします/.test(R.pre.text));
 await pg.selectOption('#langSelect','en');await pg.waitForTimeout(400);
 R.en=await pg.evaluate(()=>({foot:document.getElementById('footTerms').textContent,un:(()=>{document.querySelectorAll('details').forEach(d=>d.open=true);return __i18n.untranslated()})()}));
 R.un=R.en.un.filter(x=>!['日本語','@aria-label=表示言語を日本語に切り替える','リトルスター / CC BY-SA 4.0'].includes(x)).slice(0,10);ok('en_foot',R.en.foot==='Terms of Use');ok('en_no_japanese',R.un.length===0);
 ok('app_390',(await overflow(pg))<=0);await cx.close()}
// 3. ストア版（購入の欄なし）でも利用規約のリンクは出る
{const cx=await b.newContext({viewport:{width:390,height:844}});const pg=await cx.newPage();watch(pg);await require('./photo_fixture')(pg);
 await pg.goto('http://localhost:8765/index.html?app=ios');await pg.waitForTimeout(1200);
 R.ios=await pg.evaluate(()=>({terms:!document.getElementById('footTerms').hidden,legal:document.getElementById('footLegal').hidden}));ok('store_shell_terms',R.ios.terms&&R.ios.legal);
 await pg.evaluate(()=>{try{sessionStorage.clear()}catch(e){}});await cx.close()}
// 4. 販売中：同意のチェックの文に利用規約のリンク（test_legal_v059 と同じ LIVE の設定）
{const src=fs.readFileSync(path.join(__dirname,'test_legal_v059.js'),'utf8');const LEGAL_OK=eval('('+src.match(/const LEGAL_OK=(\{.*?\});/s)[1]+')');
 const cx=await b.newContext({viewport:{width:390,height:844}});const pg=await cx.newPage();watch(pg);await require('./photo_fixture')(pg);
 await pg.route('https://buy.stripe.com/**',r=>r.fulfill({status:200,contentType:'text/html',body:'<title>stripe</title>'}));
 await pg.goto('http://localhost:8765/index.html');await pg.evaluate(c=>{localStorage.clear();localStorage.setItem('saww.billingTest',JSON.stringify(c))},{openUntil:'2000-01-01T00:00:00Z',status:'live',apiBase:'https://billing.test',publicKey:{kty:'EC',crv:'P-256',x:'x',y:'y'},paymentLink:'https://buy.stripe.com/test_x',legal:LEGAL_OK});await pg.reload();await pg.waitForTimeout(1200);
 R.agree=await pg.evaluate(()=>{const l=document.querySelector('label.subAgree');return l&&{text:l.textContent,href:l.querySelector('a.termsLink')?.getAttribute('href')}});
 ok('agree_label_terms',R.agree&&R.agree.href==='terms.html'&&/利用規約に同意します/.test(R.agree.text));
 await pg.evaluate(()=>localStorage.clear());await cx.close()}
R.errs=errs;ok('no_console_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})().catch(e=>{console.error(e);process.exit(1)});
