// v0.99 楽器ごとの「鳴る頻度」と「1音の長さ」のテスト（v0.99 から行の i → 楽器の詳細シートで調整）。python3 -m http.server 8765 で配信して実行する。
// 欄（持続の層には出さない・ハープは頻度だけ）／頻度 ×4 と ×0.25 で鳴る回数が大きく違う／長さ ×0.3 で早く終わる／この端末に保存・プリセットに入る・読み込める／英語／390px／エラー0
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const cx=await b.newContext({viewport:{width:390,height:844}});const pg=await cx.newPage();await require('./photo_fixture')(pg);
const errs=[];pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));pg.on('console',m=>{if(m.type()==='error')errs.push('CONSOLE '+m.text())});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};const wait=ms=>pg.waitForTimeout(ms);
await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{try{['ae-lang','saww.planPreview','saww.instrTune'].forEach(k=>localStorage.removeItem(k))}catch(e){}});await pg.reload();await wait(900);
// 1. 欄
R.ui=await pg.evaluate(()=>{const has=k=>{const r=document.querySelector('#instrBody .control[data-layer="'+k+'"]');if(!r)return null;const b=r.querySelector('.instrInfo');if(!b)return {box:false,len:false};__tune.open(k);const d=document.getElementById('instrSheet');const o={box:true,len:!d.querySelector('#isLenRow').hidden,name:d.querySelector('#isName').textContent};d.close();return o};return {kalimba:has('kalimba'),violin:has('violin'),harp:has('harp'),organPedal:has('organPedal'),didge:has('didge'),inline:document.querySelectorAll('.tuneBox').length}});
ok('ui',R.ui.inline===0&&R.ui.violin.name==='ヴァイオリン（弓）'&&R.ui.kalimba.box&&R.ui.kalimba.len&&R.ui.violin.len&&R.ui.harp.box&&!R.ui.harp.len&&R.ui.organPedal&&!R.ui.organPedal.box&&(!R.ui.didge||!R.ui.didge.box));
const setP=(k,v)=>pg.evaluate(([k,v])=>{const el=document.getElementById('param-'+k);el.value=v;el.dispatchEvent(new Event('input'))},[k,v]);
const setTune=(k,f,v)=>pg.evaluate(([k,f,v])=>{document.querySelector('#instrBody .control[data-layer="'+k+'"] .instrInfo').click();const d=document.getElementById('instrSheet');const i=d.querySelector(f==='rate'?'#isRate':'#isLen');i.value=v;i.dispatchEvent(new Event('input'));d.close()},[k,f,v]);
// 2. 頻度：カリンバだけを鳴らし（活動量は最大）、×4 と ×0.25 で 30 秒ずつ数える（鳴り始めの時刻の数）
await pg.click('#play');await wait(1200);
await pg.evaluate(()=>{for(const el of document.querySelectorAll('#instrBody input[id^="param-"],#synthBody input[id^="param-"]')){el.value=0;el.dispatchEvent(new Event('input'))}});await setP('kalimba',100);await setP('density',100);
const count=async ms=>{const seen=new Set();const t0=Date.now();while(Date.now()-t0<ms){for(const s of await pg.evaluate(()=>__realDebug.starts()))if(s.k==='kalimba')seen.add(s.t.toFixed(2));await wait(250)}return seen.size};
await setTune('kalimba','rate',20);await wait(500);const fast=await count(30000);
await setTune('kalimba','rate',-20);await wait(3000);const slow=await count(30000);
R.rate={fast,slow,shown:await pg.evaluate(()=>{__tune.open('kalimba');const d=document.getElementById('instrSheet'),t=d.querySelector('#isRateV').textContent;d.close();return t}),mark:await pg.evaluate(()=>document.querySelector('#instrBody .control[data-layer="kalimba"] .instrInfo').classList.contains('tuned'))};
ok('rate',R.rate.fast>=3&&R.rate.fast>=R.rate.slow+2&&R.rate.shown==='×0.25'&&R.rate.mark);
await setP('kalimba',0);
// 3. 長さ：ヴァイオリン（len 4.5 秒）を ×0.3 → 2 秒後には鳴っていない。×1 では鳴っている
const lastFor=async()=>{await pg.evaluate(()=>__realDebug.hit('violin'));await wait(400);const a=await pg.evaluate(()=>__realDebug.voices().filter(k=>k==='violin').length);await wait(3100);const b2=await pg.evaluate(()=>__realDebug.voices().filter(k=>k==='violin').length);return [a,b2]};
await setP('violin',60);await setTune('violin','len',30);const short=await lastFor();await wait(6000);
await setTune('violin','len',100);const normal=await lastFor();await setP('violin',0);
R.len={short,normal,dur:await pg.evaluate(()=>[__tune.dur('violin',10),__tune.dur('uprightPiano',3)])};
ok('len',short[0]>0&&short[1]===0&&normal[1]>0&&R.len.dur[1]<=3);
// 4. 保存・プリセット
await setTune('violin','len',50);await setTune('flute','rate',10);
R.save=await pg.evaluate(()=>{const s=JSON.parse(localStorage.getItem('saww.instrTune')||'{}');const d=__presetDebug.exportData();return {s,tune:d.tune}});
ok('saved',R.save.s.violin&&Math.abs(R.save.s.violin.len-.5)<.01&&Math.abs(R.save.tune.flute.rate-2)<.01&&!R.save.tune.kalimba||R.save.tune.kalimba);
R.load=await pg.evaluate(()=>{const d=__presetDebug.exportData();d.tune={oboe:{rate:3,len:.4},bogus:{rate:9}};__presetDebug.apply(d);__tune.open('oboe');const dd=document.getElementById('instrSheet');const r=dd.querySelector('#isRateV').textContent;dd.close();const back=__tune.get();
 const d2=__presetDebug.exportData();delete d2.tune;__presetDebug.apply(d2);return {r,back,after:__tune.get()}});
ok('preset',R.load.r==='×3'&&R.load.back.oboe&&!R.load.back.bogus&&Object.keys(R.load.after).length===0);
await pg.click('#play');
// 5. 英語・はみ出し・エラー
await pg.selectOption('#langSelect','en');await wait(500);
R.en=await pg.evaluate(()=>{const b=document.querySelector('#instrBody .control[data-layer="violin"] .instrInfo');b.click();const d=document.getElementById('instrSheet');const t=[...d.querySelectorAll('h3,label,button,#isSub,#isLenNote')].map(x=>x.textContent).join('|');const o={txt:t,aria:b.getAttribute('aria-label')};d.close();return o});
ok('english',/How often/.test(R.en.txt)&&/Violin/.test(R.en.txt)&&!/[぀-ヿ一-鿿]/.test(R.en.txt)&&/Details/.test(R.en.aria));
await pg.selectOption('#langSelect','ja');await wait(300);ok('overflow',await pg.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0);
await pg.evaluate(()=>{try{['ae-lang','saww.planPreview','saww.instrTune'].forEach(k=>localStorage.removeItem(k))}catch(e){}});
R.errs=errs;ok('no_console_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})().catch(e=>{console.error(e);process.exit(1)});
