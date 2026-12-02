// v0.96：生音の楽器9種と低音8種（VSCO-2-CE・VCSL、CC0）の回帰テスト。python3 -m http.server 8765 で配信して実行する。
// 台帳（CC0・固定コミット・SHA-256・音高）／欄の場所（低音・旋律・打楽器）と PRO の印／それぞれ実際に鳴る／低音は低い音域で鳴る／
// 長い持続音は len で切る／古いプリセットが読める／英語／390px／エラー0
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const cx=await b.newContext({viewport:{width:390,height:844}});const pg=await cx.newPage();await require('./photo_fixture')(pg);
const errs=[];pg.on('pageerror',e=>errs.push('PAGEERR '+e.message));pg.on('console',m=>{if(m.type()==='error')errs.push('CONSOLE '+m.text())});
const R={},fail=[];const ok=(k,c)=>{R[k+'_ok']=!!c;if(!c)fail.push(k)};const wait=ms=>pg.waitForTimeout(ms);
const LOW=['contrabass','contrabassPizz','cello','celloPizz','tuba','bassoon','bassRecorder'],MEL=['violin','violinPizz','flute','clarinet','oboe','horn','uprightPiano','handChimes','ocarina'],PERC=['bassDrum'],ALL=[...LOW,...MEL,...PERC];
await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{try{['ae-lang','saww.planPreview'].forEach(k=>localStorage.removeItem(k))}catch(e){}});await pg.reload();await wait(900);
// 1. 台帳
R.data=await pg.evaluate(ALL=>{const s=JSON.parse(document.getElementById('ae-instruments').textContent).filter(x=>x.added==='v0.96');const m=JSON.parse(document.getElementById('ae-audio-manifest').textContent).instruments;
 const by=k=>s.filter(x=>x.kind===k);return {n:s.length,kinds:ALL.every(k=>by(k).length>=4),cc0:s.every(x=>x.license==='CC0 1.0'&&/(440300901dfe9275fd84e0b7763af1f8443ae62e|c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e)/.test(x.url)&&/^[0-9a-f]{64}$/.test(x.sha256)),
  files:s.every(x=>m[x.id]&&m[x.id].pcm.lossless&&m[x.id].compat&&m[x.id].pcm.gain>0),bassLow:by('contrabass').every(x=>x.midi>=27&&x.midi<=41),pitched:s.filter(x=>x.kind!=='bassDrum').every(x=>x.pitched),drum:by('bassDrum').every(x=>!x.pitched),
  roles:by('tuba').every(x=>x.role==='bass')&&by('flute').every(x=>x.role==='melody')}},ALL);
ok('data',R.data.n===98&&R.data.kinds&&R.data.cc0&&R.data.files&&R.data.bassLow&&R.data.pitched&&R.data.drum&&R.data.roles);
// 2. 欄
R.panel=await pg.evaluate(()=>{const sec=[...document.querySelectorAll('#instrBody .layerSub')].map(s=>[...s.querySelectorAll('.control[data-layer]')].map(r=>r.dataset.layer));
 const chip=k=>!!document.querySelector('#instrBody .control[data-layer="'+k+'"] label .proChip');return {sec,pro:['contrabass','violin','bassDrum'].map(chip),label:document.querySelector('label[for="param-contrabass"]').firstChild.textContent,def:document.getElementById('param-violin').value}});
ok('sections',LOW.every(k=>R.panel.sec[0].includes(k))&&MEL.every(k=>R.panel.sec[1].includes(k))&&PERC.every(k=>R.panel.sec[2].includes(k))&&R.panel.pro.every(Boolean)&&R.panel.def==='0');
// 3. それぞれ鳴る
const setP=(k,v)=>pg.evaluate(([k,v])=>{const el=document.getElementById('param-'+k);el.value=v;el.dispatchEvent(new Event('input'))},[k,v]);
await pg.click('#play');await wait(1500);R.play={};
for(const k of ALL){await setP(k,70);let seen=false;for(let i=0;i<80&&!seen;i++){if(i%15===0)await pg.evaluate(k=>__realDebug.hit(k),k);await wait(100);seen=await pg.evaluate(k=>__realDebug.voices().includes(k),k)}R.play[k]=seen;await setP(k,0)}
ok('plays',Object.values(R.play).every(Boolean));
// 4. 長い持続音は len（ヴァイオリン 4.5秒±20%）で切れる：鳴り始めから 7 秒後には残っていない
await setP('violin',70);await pg.evaluate(()=>__realDebug.hit('violin'));await wait(800);const v0=await pg.evaluate(()=>__realDebug.voices().filter(k=>k==='violin').length);await setP('violin',0);await wait(7000);
R.len={start:v0,after:await pg.evaluate(()=>__realDebug.voices().filter(k=>k==='violin').length)};ok('len_cut',R.len.start>0&&R.len.after===0);
// 5. 古いプリセット（新しい楽器のキーが無い）を読める
R.oldPreset=await pg.evaluate(()=>{try{const cur=__presetDebug.exportData();for(const k of ['contrabass','violin','bassDrum','tuba','ocarina'])delete cur.p[k];__presetDebug.apply(cur);return true}catch(e){return String(e.message)}});
ok('old_preset',R.oldPreset===true);
// 6. 英語・はみ出し・エラー
await pg.selectOption('#langSelect','en');await wait(500);
R.en=await pg.evaluate(()=>{document.querySelectorAll('details').forEach(d=>d.open=true);return {un:__i18n.untranslated().filter(x=>/コントラバス|チェロ|チューバ|ファゴット|リコーダー|大太鼓|ヴァイオリン|フルート|クラリネット|オーボエ|ホルン|アップライト|チャイム|オカリナ/.test(x)),
 cb:document.querySelector('label[for="param-contrabass"]').firstChild.textContent,fl:document.querySelector('label[for="param-flute"]').firstChild.textContent}});
ok('english',R.en.un.length===0&&/Double bass/.test(R.en.cb)&&/Flute/.test(R.en.fl));
await pg.selectOption('#langSelect','ja');await wait(300);ok('overflow',await pg.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0);
await pg.evaluate(()=>{try{['ae-lang','saww.planPreview'].forEach(k=>localStorage.removeItem(k))}catch(e){}});
R.errs=errs;ok('no_console_errors',errs.length===0);
console.log(JSON.stringify(R,null,1));console.log(fail.length?'FAIL: '+fail.join(', '):'ALL PASS');await b.close();process.exit(fail.length?1:0)})().catch(e=>{console.error(e);process.exit(1)});
