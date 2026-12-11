// v1.16 リールの最後のクレジットに、CC0・PD の録音の「録った人」も出す（動画を作る人 → 録る人）。http.server 8765 で実行。
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const cx=await b.newContext({viewport:{width:390,height:900},acceptDownloads:true});const pg=await cx.newPage();await require('./photo_fixture')(pg);
const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
const R={},fail=[];const ok=(k,c)=>{R[k]=c;if(!c)fail.push(k)};const W=t=>pg.waitForTimeout(t);
await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{try{localStorage.clear()}catch(e){}});await pg.reload();await W(800);
await pg.click('#play');await W(2500);
const dl=pg.waitForEvent('download',{timeout:40000});await pg.evaluate(()=>__reelDebug.start(6));await W(800);
const picked=await pg.evaluate(()=>{const ok=['APPROVED','LEGACY'],R=JSON.parse(document.getElementById('ae-recordings').textContent).filter(x=>ok.includes(x.verificationStatus));
 const free=R.find(x=>/^(CC0|Public domain)/i.test(x.license||'')&&x.author),by=R.find(x=>/^CC BY\b/.test(x.license||'')&&!/BY-SA/.test(x.license));
 __reelDebug.note('recording',free.id);__reelDebug.note('recording',by.id);return {free,by}});
await dl;await W(400);const e=await pg.evaluate(()=>__reelDebug.end());const L=e.endLines||[];R.lines=L.slice(0,8);
const fi=L.findIndex(l=>l==='録った人 / Recorded by '+picked.free.author+' · '+picked.free.license),bi=L.findIndex(l=>l==='"'+picked.by.title+'" — '+picked.by.author+' · '+picked.by.license);
ok('free_named',fi>=0);ok('free_species',fi>0&&L[fi-1].startsWith(picked.free.jp));ok('by_still',bi>=0);
// 帰属表示が必要なもの（CC BY）を先に並べる
const firstFree=L.findIndex(l=>l.startsWith('録った人 / Recorded by '));const lastBy=Math.max(...L.map((l,i)=>/ · CC BY/.test(l)&&!l.startsWith('録った人')?i:-1));ok('by_first',firstFree>lastBy);
// 説明欄（クレジットの文書）には全部の録音者が残る
const r=await pg.evaluate(()=>__reelDebug.state().result);ok('caption_has',r.text.includes(picked.free.author)&&r.text.includes(picked.by.author));
await pg.evaluate(()=>__i18n.set('en'));await W(300);ok('en_no_ja',await pg.evaluate(()=>!/[ぁ-んァ-ン]/.test(document.getElementById('reelSection').querySelector('.stepTitle').textContent)));await pg.evaluate(()=>__i18n.set('ja'));
ok('no_overflow',await pg.evaluate(()=>document.documentElement.scrollWidth<=390));ok('no_errors',errs.length===0);R.errs=errs;
console.log(JSON.stringify(R));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})();
