# v1.23 DAWW：書き出しの音量の目標（LUFS）。目標どおり／ピークが −1 dBTP を超える時は手前で止める（リミッターなし＝波形は相似）／メニューで選べる
import json,os,sys,struct,math,subprocess
from playwright.sync_api import sync_playwright
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R={};fail=False
def ok(k,c,i=''):
  global fail;R[k]='PASS' if c else f'FAIL {i}';fail|=not c
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required']);d=p.devices['iPhone 13']
  cx=b.new_context(**{k:v for k,v in d.items() if k!='default_browser_type'},accept_downloads=True);pg=cx.new_page();errs=[]
  pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
  pg.goto('http://127.0.0.1:8765/daww/README.md');pg.evaluate("async()=>{await new Promise(r=>{const q=indexedDB.deleteDatabase('saww-daw');q.onsuccess=q.onerror=q.onblocked=()=>r()});localStorage.removeItem('saww.daw.last')}")
  pg.goto('http://127.0.0.1:8765/?open=daw');pg.wait_for_function("document.documentElement.classList.contains('dawOpen')",timeout=15000);pg.wait_for_timeout(800)
  pg.evaluate("()=>{window.exportGate=async()=>true}")
  pg.evaluate("""async()=>{const rec=JSON.parse(document.getElementById('ae-recordings').textContent);await __daw.add({t:'rec',id:rec[0].id},0,0);const c=__daw.state().clips[0];c.len=Math.min(c.len,8)}""")
  # 書き出した WAV を DAWW のエンジン（saww-core）で測る
  def export():
    with pg.expect_download(timeout=90000) as dl: pg.click('#dawExport')
    raw=open(dl.value.path(),'rb').read();pg.wait_for_timeout(200)
    m=pg.evaluate("""async b64=>{const C=window.sawwCore||await new Promise(r=>{const s=document.createElement('script');s.src='/daww/sdk/saww-core.js';s.onload=()=>r(window.sawwCore);document.head.append(s)});
      const bytes=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));const ac=new OfflineAudioContext(2,1,48000);const buf=await ac.decodeAudioData(bytes.buffer.slice(0));
      const m=C.createMeter(buf.sampleRate,buf.numberOfChannels);m.push([...Array(buf.numberOfChannels)].map((_,i)=>buf.getChannelData(i)),buf.length);const r=m.finish();
      const L=buf.getChannelData(0);return {I:r.integrated,TP:r.truePeakDb,s:[L[48000],L[60000],L[72000]],st:document.getElementById('dawStatus').textContent}}""",__import__('base64').b64encode(raw).decode())
    return m
  base=export()
  # メニューから −23 を選ぶ（iPhone）
  pg.locator('#dawProjMenu,.dawProjBtn,[aria-label="プロジェクトの操作"]').first.tap();pg.wait_for_timeout(300)
  pg.locator('.dawMenu button',has_text='−23 LUFS').tap();pg.wait_for_timeout(300)
  ok('menu sets the export loudness',pg.evaluate("__daw.state().lt")==-23)
  q=export();ok('−23 LUFS export lands on target (±0.3)',abs(q['I']+23)<=.3 and q['TP']<=-1+.05,(round(q['I'],2),round(q['TP'],2),q['st']))
  g=10**((q['I']-base['I'])/20);sim=all(abs(a*g-b2)<=max(2e-4,abs(a*g)*.01) for a,b2 in zip(base['s'],q['s']))
  ok('only one gain is applied (waveform is a scaled copy, no limiter)',sim,(base['s'],q['s'],g))
  # 大きすぎる目標：ピークで止めて正直に知らせる
  pg.evaluate("__daw.setLt(-6)");q=export()
  ok('when the target would clip: stops at −1 dBTP and says so',abs(q['TP']+1)<=.1 and q['I']<-6 and ('届きません' in q['st'] or 'Short of' in q['st']),(round(q['I'],2),round(q['TP'],2),q['st']))
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
