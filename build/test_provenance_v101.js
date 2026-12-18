// v1.01 実録音の証明のテスト。python3 -m http.server 8765 で配信して実行する。
// 確認：全素材のクレジット（#creditsAttribution）に、各録音の録音地・録音日（台帳のまま）・原本の SHA-256（台帳と一致）・録った人のリンク（公開 URL の #by=、台帳の録音者に戻る）が入る。
// DAW の書き出しのクレジットにも同じ行が入る。#by= のリンクを開くと、その録音者で絞り込まれる。英語表示で日本語が残らない・390px・エラー0。
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};const fs=require('fs');
const cx=await b.newContext({viewport:{width:390,height:844},acceptDownloads:true});const pg=await cx.newPage();await require('./photo_fixture')(pg);
const errs=[];pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));pg.on('console',m=>{if(m.type()==='error')errs.push('CONSOLE '+m.text())});
const wait=ms=>pg.waitForTimeout(ms);
await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{try{localStorage.removeItem('ae-lang');localStorage.removeItem('saww.daw.last');indexedDB.deleteDatabase('saww-daw')}catch(e){}});await pg.reload();await wait(900);
ok('version',(m=>m&&(+m[1])*100+(+m[2])>=101)(/v(\d+)\.(\d+)/.exec(await pg.evaluate(()=>document.querySelector('meta[name=app-version]').content))/* v1.29: PR #19 からタイトルは「SAE」、版は <meta name="app-version"> */));
// 1. 全素材のクレジット
await pg.evaluate(()=>{document.getElementById('creditsPanel').open=true});
const dl=pg.waitForEvent('download');await pg.click('#creditsAttribution');const d=await dl;const lib=fs.readFileSync(await d.path(),'utf8');
const led=await pg.evaluate(()=>{const ids=new Set(__reviewDebug.ids());return JSON.parse(document.getElementById('ae-recordings').textContent).filter(r=>ids.has(r.id))}).then(a=>a.map(r=>({id:r.id,jp:r.jp,author:r.author,location:r.location,date:r.date,h:r.sha256||(r.embeddedOriginalBytes?r.embeddedSha256:''),e:r.embeddedSha256})));
ok('head',lib.includes('実録音の証明 / Provenance')&&lib.includes('SHA-256 of the original file'));
const locN=(lib.match(/^   録音地 \/ Location: /mg)||[]).length,dateN=(lib.match(/^   録音日 \/ Recorded on: /mg)||[]).length,shaN=(lib.match(/^   (原本ファイルの SHA-256 \/ Original file SHA-256|SAE 内の音源ファイルの SHA-256 \/ SHA-256 of the file in SAE): [0-9a-f]{64}$/mg)||[]).length;
R.counts={recordings:led.length,locN,dateN,shaN};ok('every_recording',locN===led.length&&dateN===led.length&&shaN===led.length);
// 台帳の SHA-256 と一致（その録音の項目の中で）
const blocks=lib.split(/\r\n(?=\d+\. )/);let shaOk=0,byOk=0,bad=[];
for(const r of led){const cand=blocks.filter(x=>/^\d+\. /.test(x)&&x.replace(/^\d+\. /,'').startsWith(r.jp)&&x.includes(r.author));if(!cand.length){bad.push(r.id);continue}
 if(cand.some(x=>x.includes(r.h||r.e)))shaOk++;else bad.push(r.id+':sha');
 if(cand.some(x=>x.includes('https://sawwaudio.github.io/audio-ecosystem/#by='+encodeURIComponent(r.author))))byOk++;else bad.push(r.id+':by')}
R.bad=bad.slice(0,10);ok('sha_matches_ledger',shaOk===led.length);ok('by_links',byOk===led.length);
ok('not_stated_en',!lib.includes('録音地 / Location: 原本に記載なし\r')||lib.includes('原本に記載なし / Not stated in source'));
// 2. #by= のリンクを開くと、その録音者で絞り込まれる
const a=led.find(r=>led.filter(x=>x.author===r.author).length>1).author;
await pg.goto('http://localhost:8765/index.html#by='+encodeURIComponent(a));await wait(1200);
R.byFilter=await pg.evaluate(a=>({chip:!!document.querySelector('.byChip'),author:a}),a);ok('by_filter',R.byFilter.chip);
// 3. DAW の書き出し
await pg.goto('http://localhost:8765/index.html');await wait(900);await pg.click('#play');await wait(600);
await pg.evaluate(()=>document.getElementById('dawOpen').click());await wait(600);
const rid=await pg.evaluate(async()=>{const ids=new Set(__reviewDebug.ids());const r=JSON.parse(document.getElementById('ae-recordings').textContent).filter(x=>ids.has(x.id)).find(x=>/^(CC0|CC BY \d|Public)/i.test(x.license)&&x.location&&x.location!=='原本に記載なし');await __daw.add({t:'rec',id:r.id},0,0);return r.id});
const dls=[];pg.on('download',x=>dls.push(x));await pg.evaluate(()=>document.getElementById('dawExport').click());for(let i=0;i<60&&dls.length<2;i++)await wait(500);
const tx=dls.find(x=>/_credits\.txt$/.test(x.suggestedFilename()));const ctext=tx?fs.readFileSync(await tx.path(),'utf8'):'';
const rr=led.find(r=>r.id===rid);R.daw={rid,names:dls.map(x=>x.suggestedFilename())};
ok('daw_credits',ctext.includes('録音地 / Location: '+rr.location)&&ctext.includes(rr.h||rr.e)&&ctext.includes('#by='+encodeURIComponent(rr.author))&&ctext.includes('実録音の証明 / Provenance'));
await pg.evaluate(()=>document.getElementById('dawClose')?.click());await wait(300);
// 4. 英語・390px
await pg.selectOption('#langSelect','en');await wait(400);
const un=await pg.evaluate(()=>__i18n.untranslated());R.untranslated=un.filter(x=>!['日本語','@aria-label=表示言語を日本語に切り替える','リトルスター / CC BY-SA 4.0'].includes(x)).slice(0,10);
ok('en_no_japanese',R.untranslated.length===0);
ok('overflow',await pg.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0);
R.errs=errs;ok('no_console_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})().catch(e=>{console.error(e);process.exit(1)});
