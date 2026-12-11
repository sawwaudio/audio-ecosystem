# SAE の DAW「DAWW へ送る」→ /daww/ が開き、受け取り箱に届き、DAWW で読むと SHA-256 が合う（無劣化）か
# python3 -m http.server 8765 をリポジトリ直下で別に立てておく
import json,os,sys
from playwright.sync_api import sync_playwright
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R={};fail=False
def ok(k,c,i=''):
  global fail;R[k]='PASS' if c else f'FAIL {i}';fail|=not c
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required']);cx=b.new_context();pg=cx.new_page();errs=[]
  hook=lambda pp:(pp.on('pageerror',lambda e:errs.append(str(e))),pp.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None))
  hook(pg);cx.on('page',hook)
  pg.goto('http://127.0.0.1:8765/index.html');pg.evaluate("()=>{try{indexedDB.deleteDatabase('saww-daw');indexedDB.deleteDatabase('saww-materials')}catch(e){}}");pg.reload();pg.wait_for_timeout(900)
  pg.click('#play');pg.wait_for_timeout(800)
  pg.evaluate("()=>{window.exportGate=async()=>true}")  # 課金の判定は test_export_gate_v074.js の担当
  pg.evaluate("()=>document.getElementById('dawOpen').click()");pg.wait_for_timeout(600)
  pg.evaluate("""async()=>{const rec=JSON.parse(document.getElementById('ae-recordings').textContent);const r=rec.find(x=>x.id)||rec[0];await __daw.add({t:'rec',id:r.id},0,0);const c=__daw.state().clips[0];c.len=Math.min(c.len,3)}""")
  with cx.expect_page(timeout=20000) as pi: pg.click('#dawToDaww')
  dw=pi.value;dw.wait_for_function('window.__daww',timeout=20000)
  pg.wait_for_function("()=>/DAWW へ送りました|Sent to DAWW|送れません|Could not/.test(document.body.innerText)",timeout=60000)
  st=pg.evaluate("()=>{const m=document.body.innerText.match(/(DAWW へ送(りました|れませんでした)[^\\n]*)/);return m?m[1]:''}")
  ok('SAE says sent',st.startswith('DAWW へ送りました'),st)
  ok('DAWW opened at daww/',dw.url.endswith('/daww/'),dw.url)
  dw.wait_for_function("()=>document.querySelectorAll('#inbox .item, #inbox [data-id], #inbox > div').length && !/ここに届きます/.test(document.querySelector('#inbox').textContent)",timeout=15000)
  got=dw.evaluate("""async()=>{const it=(await listMaterials())[0];const id=await __daww.addAsset(it.blob,it.name);const a=__daww.doc().assets[id];
    return {name:it.name,from:a.material&&a.material.from,verified:a.material&&a.material.verified,format:a.format,bits:a.bits,sources:a.material&&a.material.sources.length,proc:a.material&&a.material.processing.map(x=>x.op)}}""")
  ok('arrives in DAWW inbox, verified lossless',got['verified'] is True and got['from']['app']=='SAE',json.dumps(got,ensure_ascii=False))
  ok('32-bit float, rights and provenance attached',got['format']=='float' and got['bits']==32 and got['sources']>=1 and got['proc']==['mix'],json.dumps(got,ensure_ascii=False))
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
