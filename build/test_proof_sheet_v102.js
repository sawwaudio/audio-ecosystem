// v1.02 音の詳細の「実録音の証明」のテスト。python3 -m http.server 8765 で配信して実行する。
// 確認：SHA-256 が台帳の値（原本 or SAE 内と書き分け）と一致して出る／コピーできる／SAE に原本がある録音は照合ボタンで「一致」／原本が無い録音には照合ボタンが出ない／英語表示で日本語が残らない／390px で横にはみ出さない／エラー0。
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};
const cx=await b.newContext({viewport:{width:390,height:844},permissions:['clipboard-read','clipboard-write']});const pg=await cx.newPage();await require('./photo_fixture')(pg);
const errs=[];pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));pg.on('console',m=>{if(m.type()==='error')errs.push('CONSOLE '+m.text())});
const wait=ms=>pg.waitForTimeout(ms);
await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{try{localStorage.removeItem('ae-lang')}catch(e){}});await pg.reload();await wait(900);
ok('version',(m=>m&&(+m[1])*100+(+m[2])>=102)(/v(\d+)\.(\d+)/.exec(await pg.evaluate(()=>document.querySelector('meta[name=app-version]').content))/* v1.29: PR #19 からタイトルは「SAE」、版は <meta name="app-version"> */));
const pick=await pg.evaluate(()=>{const ids=new Set(__reviewDebug.ids());const recs=JSON.parse(document.getElementById('ae-recordings').textContent).filter(r=>ids.has(r.id));const man=JSON.parse(document.getElementById('ae-audio-manifest').textContent).recordings;
 const H=r=>r.sha256?[r.sha256,true]:r.embeddedOriginalBytes&&r.embeddedSha256?[r.embeddedSha256,true]:[r.embeddedSha256,false];
 const withOrig=recs.find(r=>{const [h,o]=H(r);return o&&man[r.id]?.original?.sha256===h&&(man[r.id].original.bytes||0)<3e6});
 const noOrig=recs.find(r=>!man[r.id]?.original);const excerpt=recs.find(r=>!H(r)[1]);
 return {withOrig:withOrig&&{id:withOrig.id,h:H(withOrig)[0]},noOrig:noOrig&&{id:noOrig.id,h:H(noOrig)[0],orig:H(noOrig)[1]},excerpt:excerpt&&{id:excerpt.id,h:H(excerpt)[0]}}});
R.pick=pick;ok('picked',pick.withOrig&&pick.noOrig);
const open=async id=>{await pg.evaluate(id=>window.__studioDebug.open(id),id);await wait(300)};
const read=()=>pg.evaluate(()=>{const b=document.getElementById('sheetProof');return {hidden:b.hidden,text:b.textContent,hash:document.getElementById('sheetProofHash')?.textContent,verify:!!document.getElementById('sheetProofVerify')}});
// 1. 原本のある録音
await open(pick.withOrig.id);let s=await read();R.withOrig=s;
ok('hash_shown',!s.hidden&&s.hash===pick.withOrig.h&&s.text.includes('実録音の証明')&&s.text.includes('出典にある原本ファイル'));
await pg.click('#sheetProofCopy');await wait(200);ok('copy',(await pg.evaluate(()=>navigator.clipboard.readText()))===pick.withOrig.h);
ok('verify_button',s.verify);await pg.click('#sheetProofVerify');await pg.waitForFunction(()=>/一致しました|一致しませんでした|照合できませんでした/.test(document.getElementById('sheetProofResult').textContent),null,{timeout:30000});
R.verify=await pg.textContent('#sheetProofResult');ok('verify_match',R.verify.startsWith('一致しました'));
ok('overflow_sheet',await pg.evaluate(()=>{const d=document.getElementById('tileSheet');return d.scrollWidth<=d.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth}));
await pg.evaluate(()=>document.getElementById('sheetClose').click());
// 2. 原本が SAE に無い録音：照合ボタンなし
await open(pick.noOrig.id);s=await read();R.noOrig=s;ok('no_verify_without_original',!s.hidden&&s.hash===pick.noOrig.h&&!s.verify);
await pg.evaluate(()=>document.getElementById('sheetClose').click());
// 3. 抜き出し（原本のバイトでない）録音：「SAE の中にある音源ファイル」と書き分ける
if(pick.excerpt){await open(pick.excerpt.id);s=await read();ok('excerpt_label',s.hash===pick.excerpt.h&&s.text.includes('SAE の中にある音源ファイル')&&!s.text.includes('出典にある原本ファイル'));await pg.evaluate(()=>document.getElementById('sheetClose').click())}
// 4. 英語
await pg.selectOption('#langSelect','en');await wait(400);await open(pick.withOrig.id);s=await read();R.en=s.text.slice(0,200);
ok('english',/Proof of a real recording/.test(s.text)&&!/[぀-ヿ一-鿿]/.test(s.text));
const un=await pg.evaluate(()=>__i18n.untranslated());R.untranslated=un.filter(x=>!['日本語','@aria-label=表示言語を日本語に切り替える','リトルスター / CC BY-SA 4.0'].includes(x)).slice(0,10);ok('en_no_japanese',R.untranslated.length===0);
ok('overflow',await pg.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0);
R.errs=errs;ok('no_console_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})().catch(e=>{console.error(e);process.exit(1)});
