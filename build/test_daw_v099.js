// v0.99 DAW のテスト。python3 -m http.server 8765 で配信して実行する。
// 入口／開く・閉じる／音を置く（自然・楽器）／再生で鳴る（メーター）／移動・分割・複製・削除・元に戻す／ループ／録音でクリップ／保存して開き直し／書き出し（WAV 24bit）／英語／390px／エラー0
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};
for(const vp of [{width:1280,height:800},{width:390,height:844}]){
const cx=await b.newContext({viewport:vp,acceptDownloads:true});const pg=await cx.newPage();await require('./photo_fixture')(pg);
const errs=[];pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));pg.on('console',m=>{if(m.type()==='error')errs.push('CONSOLE '+m.text())});
const wait=ms=>pg.waitForTimeout(ms);const W=vp.width;const tag=k=>k+'_'+W;
await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{try{localStorage.removeItem('ae-lang');localStorage.removeItem('saww.daw.last');indexedDB.deleteDatabase('saww-daw')}catch(e){}});await pg.reload();await wait(900);
ok(tag('launcher'),await pg.evaluate(()=>!!document.querySelector('#studioGroup #dawLauncher #dawOpen')));
await pg.click('#play');await wait(800);
await pg.evaluate(()=>document.getElementById('dawOpen').click());await wait(600);
R[tag('open')]=await pg.evaluate(()=>{const d=document.getElementById('daw');return {vis:!d.hidden,tracks:document.querySelectorAll('#dawHeads .dawHead').length,items:document.querySelectorAll('#dawList .dawItem').length,cv:document.getElementById('dawCanvas').width}});
ok(tag('open'),R[tag('open')].vis&&R[tag('open')].tracks===4&&R[tag('open')].items>50&&R[tag('open')].cv>50);
// 音を置く
const ids=await pg.evaluate(async()=>{const st=__daw.state();const rec=JSON.parse(document.getElementById('ae-recordings').textContent);const r=rec.find(x=>x.id)||rec[0];const ins=JSON.parse(document.getElementById('ae-instruments').textContent);const m=ins.find(x=>x.kind==='kalimba')||ins[0];
 const a=await __daw.add({t:'rec',id:r.id},0,0);const c=await __daw.add({t:'inst',id:m.id},1,2);return {a,c,n:__daw.state().clips.length}});
ok(tag('add'),ids.n===2);
// 再生 → メーターが動く
await pg.evaluate(()=>{__daw.state().bpm=120;__daw.play()});await wait(2200);
R[tag('play')]=await pg.evaluate(()=>({active:__daw.active(),pos:__daw.pos(),meter:[...document.querySelectorAll('.dawMeter b')].map(b=>parseFloat(b.style.width)||0)}));
ok(tag('play'),R[tag('play')].active&&R[tag('play')].pos>2&&Math.max(...R[tag('play')].meter)>5);
await pg.evaluate(()=>__daw.stop());
// 編集：分割・複製・削除・元に戻す
R[tag('edit')]=await pg.evaluate(()=>{const st=()=>__daw.state();const a=st().clips[0];__daw.select([a.id]);st().playhead=a.start+.5;__daw.split();const n1=st().clips.length;__daw.select([st().clips[0].id]);__daw.dup();const n2=st().clips.length;__daw.del();const n3=st().clips.length;__daw.undo();const n4=st().clips.length;__daw.undo();__daw.undo();const n5=st().clips.length;__daw.redo();return [n1,n2,n3,n4,n5,st().clips.length]});
ok(tag('edit'),JSON.stringify(R[tag('edit')])==='[3,4,3,4,2,3]');
// ループ：1小節（4拍）を回すと、位置が範囲の中に戻る
await pg.evaluate(()=>{const s=__daw.state();s.loop={on:true,a:0,b:2};s.playhead=0;__daw.play()});await wait(2600);
R[tag('loop')]=await pg.evaluate(()=>__daw.pos());ok(tag('loop'),R[tag('loop')]>=0&&R[tag('loop')]<2);await pg.evaluate(()=>{__daw.stop();__daw.state().loop.on=false});
// 録音：いま鳴っている SAE の音を 1.5 秒録ってクリップに
const before=await pg.evaluate(()=>__daw.state().clips.length);
await pg.evaluate(()=>__daw.record());await wait(1700);await pg.evaluate(()=>__daw.recStop());await wait(900);
R[tag('rec')]=await pg.evaluate(()=>{const s=__daw.state();const c=s.clips[s.clips.length-1];return {n:s.clips.length,t:c.src.t,len:c.len}});
ok(tag('rec'),R[tag('rec')].n===before+1&&R[tag('rec')].t==='take'&&R[tag('rec')].len>1);
// 保存して開き直す
await pg.evaluate(()=>__daw.save());await wait(400);const nBefore=await pg.evaluate(()=>__daw.state().clips.length);
await pg.reload();await wait(900);await pg.evaluate(()=>document.getElementById('dawOpen').click());await wait(1200);
R[tag('persist')]=await pg.evaluate(()=>__daw.state().clips.length);ok(tag('persist'),R[tag('persist')]===nBefore);
// 書き出し
const dls=[];pg.on('download',d=>dls.push(d));await pg.click('#dawExport');for(let i=0;i<60&&dls.length<2;i++)await wait(500);
const fs=require('fs');const got=[];for(const d of dls){const buf=fs.readFileSync(await d.path());got.push({name:d.suggestedFilename(),buf})}const wv=got.find(g=>g.buf.slice(0,4).toString()==='RIFF'),tx=got.find(g=>g.buf.slice(0,4).toString()!=='RIFF');
R[tag('export')]={names:got.map(g=>g.name),bits:wv&&wv.buf.readUInt16LE(34),sr:wv&&wv.buf.readUInt32LE(24),bytes:wv&&wv.buf.length,credits:tx&&/CC/.test(tx.buf.toString())};
ok(tag('export'),wv&&R[tag('export')].bits===24&&[44100,48000,88200,96000].includes(R[tag('export')].sr)/* v1.16: 聴いているレートで書き出す */&&R[tag('export')].bytes>100000&&R[tag('export')].credits&&R[tag('export')].names.some(n=>/\.wav$/.test(n)));
// はみ出し・英語
R[tag('fit')]=await pg.evaluate(()=>{const d=document.getElementById('daw');const out=[...d.querySelectorAll('button:not(.dawItem),select,input,output')].filter(e=>{const r=e.getBoundingClientRect();if(!(r.width&&(r.right>innerWidth+1||r.left<-1)))return false;/* v1.28: 横スクロールの帯（.dawTabs など）の中は、帯そのものが画面に収まっていればよい */for(let p=e.parentElement;p&&p!==d.parentElement;p=p.parentElement){const o=getComputedStyle(p).overflowX;if(o==='auto'||o==='scroll'){const q=p.getBoundingClientRect();return q.right>innerWidth+1||q.left<-1}}return true}).map(e=>(e.id||e.textContent)+':'+Math.round(e.getBoundingClientRect().left)+'-'+Math.round(e.getBoundingClientRect().right)).slice(0,8);return out});
ok(tag('fit'),R[tag('fit')].length===0);
await pg.evaluate(()=>__daw.close());await pg.selectOption('#langSelect','en');await wait(400);await pg.evaluate(()=>document.getElementById('dawOpen').click());await wait(500);
R[tag('en')]=await pg.evaluate(()=>{const d=document.getElementById('daw');const t=[...d.querySelectorAll('button:not(.dawItem),label span,.dawTabs button,#dawInspector p,#dawHint')].map(x=>x.textContent).join('|')+'|'+document.getElementById('dawLauncher').textContent;return t.match(/[぀-ヿ一-鿿]+/g)||[]});
ok(tag('en'),R[tag('en')].length===0);
await pg.evaluate(()=>__daw.close());R[tag('errs')]=errs;ok(tag('errs'),errs.length===0);await cx.close()}
await b.close();console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL '+fail.join(','):'ALL PASS');process.exit(fail.length?1:0)})();
