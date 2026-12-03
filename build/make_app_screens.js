// v1.00 アプリ版：manifest・ストア掲載用のスクリーンショットを作る（python3 -m http.server 8765 で配信して実行）。
// 出力：assets/app/screen-wide.webp（1440×900・DAW）・screen-narrow.webp（780×1688＝390×844 の2倍・DAW）。PNG は store/screens/ に（-1 は最初の画面。写真は試験画像なので、ストア掲載には公開サイトで撮り直す）。
const {chromium}=require('playwright');const fs=require('fs');const {execFileSync}=require('child_process');
(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});fs.mkdirSync('store/screens',{recursive:true});
for(const [tag,vp,scale] of [['wide',{width:1440,height:900},1],['narrow',{width:390,height:844},2]]){
 const cx=await b.newContext({viewport:vp,deviceScaleFactor:scale});const pg=await cx.newPage();await require('./photo_fixture')(pg);
 await pg.goto('http://localhost:8765/index.html');await pg.evaluate(()=>{try{indexedDB.deleteDatabase('saww-daw');localStorage.removeItem('ae-lang')}catch(e){}});await pg.reload();await pg.waitForTimeout(1200);
 await pg.click('#play');await pg.waitForTimeout(3500);
 await pg.screenshot({path:`store/screens/${tag}-1.png`});
 await pg.evaluate(()=>document.getElementById('dawOpen').click());await pg.waitForTimeout(600);
 await pg.evaluate(async()=>{const rec=JSON.parse(document.getElementById('ae-recordings').textContent);const ins=JSON.parse(document.getElementById('ae-instruments').textContent);
  await __daw.add({t:'rec',id:rec[3].id},0,0);await __daw.add({t:'rec',id:rec[10].id},0,20);const k=ins.filter(x=>x.kind==='kalimba');for(let i=0;i<4;i++)await __daw.add({t:'inst',id:k[i%k.length].id},1,4+i*3);
  const v=ins.find(x=>x.kind==='violin');if(v)await __daw.add({t:'inst',id:v.id},2,8);const h=ins.find(x=>x.kind==='harp');if(h)await __daw.add({t:'inst',id:h.id},3,12);
  const s=__daw.state();s.clips[0].fi=2;s.clips[0].fo=3;s.loop={on:true,a:8,b:24};__daw.select([s.clips[2].id])});
 await pg.waitForTimeout(900);await pg.evaluate(()=>__daw.play());await pg.waitForTimeout(1800);
 await pg.screenshot({path:`store/screens/${tag}-2.png`});await pg.evaluate(()=>__daw.stop());await cx.close()}
await b.close();
for(const f of ['wide','narrow'])execFileSync('python3',['-c',`from PIL import Image;Image.open('store/screens/${f}-2.png').convert('RGB').save('assets/app/screen-${f}.webp',quality=82)`]);
console.log('ok')})();
