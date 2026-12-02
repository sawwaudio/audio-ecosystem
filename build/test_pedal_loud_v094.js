// v0.94 ペダルを重ねて急に大きくなった時の注意。python3 -m http.server 8765 で配信して実行する。
// 注意書きがいつも見える／英語／静かな時は知らせない／急に大きくなると知らせる（音そのものは変えない＝ペダルの値が変わらない）／続けて出さない／390px／エラー0。
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};const errs=[];
const pg=await b.newPage({viewport:{width:390,height:900}});pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>{if(m.type()==='error'&&!/net::|Failed to load|favicon|404/.test(m.text()))errs.push(m.text())});
await pg.goto('http://localhost:8765/index.html?lang=ja');await pg.waitForTimeout(1200);
await pg.evaluate(()=>{document.getElementById('pedalSection').open=true});
R.note=await pg.evaluate(()=>{const n=document.querySelector('#pedalSection .pdLoudNote');const r=n.getBoundingClientRect();return {txt:n.textContent,vis:r.height>0,loudHidden:document.getElementById('pdLoud').hidden,sum:document.querySelector('#pedalSection summary .micro').textContent}});
ok('note_visible',R.note.vis&&R.note.txt.includes('急に音が大きくなる')&&R.note.txt.includes('自動では抑えていません')&&R.note.loudHidden&&R.note.sum.startsWith('100種類'));
// 静かな状態でペダルを1台オン → 知らせない
await pg.evaluate(()=>{for(const id of [...__pedals.state().chain.map(e=>e.id)])__pedals.remove(id);__pedals.add('utility');__pedals.setVal('utility','gain',-18);__pedals.setOn('utility',true)});
await pg.click('#play');await pg.waitForTimeout(5000);
ok('quiet_no_notice',await pg.evaluate(()=>document.getElementById('pdLoud').hidden));
// 一気に +30dB 持ち上げる → 知らせる。ペダルの値は変えない
await pg.evaluate(()=>__pedals.setVal('utility','gain',12));await pg.waitForTimeout(1500);
R.loud=await pg.evaluate(()=>({hidden:document.getElementById('pdLoud').hidden,txt:document.getElementById('pdLoud').textContent,gain:__pedals.state().chain[0].v.gain,on:__pedals.state().chain[0].on}));
ok('loud_notice',!R.loud.hidden&&R.loud.txt.includes('急に大きく')&&R.loud.gain===12&&R.loud.on);
// 下げてもう一度上げても、20秒以内は続けて出さない
await pg.evaluate(()=>{document.getElementById('pdLoud').hidden=true;__pedals.setVal('utility','gain',-18)});await pg.waitForTimeout(3000);await pg.evaluate(()=>__pedals.setVal('utility','gain',12));await pg.waitForTimeout(1500);
ok('no_repeat',await pg.evaluate(()=>document.getElementById('pdLoud').hidden));
// 英語
await pg.selectOption('#langSelect','en');await pg.waitForTimeout(500);
R.en=await pg.evaluate(()=>document.querySelector('#pedalSection .pdLoudNote').textContent);ok('english',R.en.includes('suddenly get much louder')&&!/[぀-ヿ一-鿿]/.test(R.en));
ok('overflow',await pg.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0);
await pg.evaluate(()=>document.getElementById('pedalSection').scrollIntoView());await pg.screenshot({path:'/tmp/pdloud.png'});
R.errs=errs;ok('no_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})();
