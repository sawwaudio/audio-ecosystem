// v1.02 ロゴ「鳴らす鳥」を使ったシェア画像（OG 1200×630）と SNS のプロフィール画像（800×800）を作る。
// node build/make_brand_images.js（python3 -m http.server 8765 を起動しておく）
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const b=await chromium.launch();const ROOT=path.join(__dirname,'..');const svg=fs.readFileSync(path.join(ROOT,'assets/app/saww-mark.svg'),'utf8').replace('<svg ','<svg class="mk" ');
const shot=async(w,h,html,out)=>{const pg=await b.newPage({viewport:{width:w,height:h}});await pg.setContent(html);await pg.waitForTimeout(300);await pg.screenshot({path:path.join(ROOT,out)});await pg.close()};
const base=`<style>html,body{margin:0}body{background:#13201a;color:#f4efe3;font-family:Inter,"Noto Sans CJK JP",sans-serif}.mk{color:#e8c37a;--bg:#13201a}</style>`;
await shot(1200,630,base+`<div style="width:1200px;height:630px;box-sizing:border-box;padding:84px 96px;display:flex;align-items:center;gap:64px;background:radial-gradient(120% 90% at 18% 50%,#1b2e24 0%,#13201a 60%)">
<div style="width:300px;height:300px;flex:none;border-radius:66px;background:#13201a;box-shadow:0 0 0 2px rgba(232,195,122,.25);display:grid;place-items:center">${svg.replace('class="mk"','class="mk" width="300" height="300"')}</div>
<div style="display:flex;flex-direction:column;gap:22px"><div style="font:700 92px/1 Inter,sans-serif;letter-spacing:-.02em">saww</div><div style="font:600 26px/1 Inter,sans-serif;letter-spacing:.2em;color:#e8c37a">AUDIO ECOSYSTEM</div>
<div style="font:500 38px/1.45 'Noto Sans CJK JP',sans-serif;margin-top:18px">自然の音を、楽器のように鳴らす。</div><div style="font:400 24px/1.4 Inter,sans-serif;color:rgba(244,239,227,.72)">Play real nature recordings like instruments.</div></div></div>`,'assets/brand/g/og.png');
await shot(800,800,base+`<div style="width:800px;height:800px;display:grid;place-items:center;background:#13201a">${svg.replace('class="mk"','class="mk" width="720" height="720"')}</div>`,'assets/brand/g/profile-800.png');
await shot(800,800,base.replace('#13201a}','#f4efe3}')+`<div style="width:800px;height:800px;display:grid;place-items:center;background:#f4efe3">${svg.replace('class="mk"','class="mk" width="720" height="720" style="color:#1d3a2c;--bg:#f4efe3"')}</div>`,'assets/brand/g/profile-800-light.png');
await b.close();console.log('ok')})();
