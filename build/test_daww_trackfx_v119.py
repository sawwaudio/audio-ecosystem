# v1.19 DAWW：トラックのエフェクト（SAE のペダル）。書き出しに同じ音で入る・オフ（バイパス）なら素通しと同じ・iPhone で操作できる
import json,os,sys,struct
from playwright.sync_api import sync_playwright
SR=96000;CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R={};fail=False
def ok(k,c,i=''):
  global fail;R[k]='PASS' if c else f'FAIL {i}';fail|=not c
def pcm(b):
  o=12;fmt=None;data=None
  while o+8<=len(b):
    cid=b[o:o+4];n=struct.unpack('<I',b[o+4:o+8])[0]
    if cid==b'fmt ':fmt=struct.unpack('<HHIIHH',b[o+8:o+24])
    if cid==b'data':data=b[o+8:o+8+n]
    o+=8+n+(n&1)
  if fmt[0]==3:return fmt,[x[0] for x in struct.iter_unpack('<f',data)]
  return fmt,[int.from_bytes(data[i:i+3],'little',signed=True)/8388608 for i in range(0,len(data)-2,3)]
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required']);d=p.devices['iPhone 13']
  cx=b.new_context(**{k:v for k,v in d.items() if k!='default_browser_type'},accept_downloads=True);pg=cx.new_page();errs=[]
  pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
  pg.goto('http://127.0.0.1:8765/daww/README.md');pg.evaluate("async()=>{await new Promise(r=>{const q=indexedDB.deleteDatabase('saww-daw');q.onsuccess=q.onerror=q.onblocked=()=>r()});localStorage.removeItem('saww.daw.last')}")
  pg.goto('http://127.0.0.1:8765/?open=daw');pg.wait_for_function("document.documentElement.classList.contains('dawOpen')",timeout=15000);pg.wait_for_timeout(800)
  pg.evaluate("()=>{window.exportGate=async()=>true}")
  pg.evaluate("""async()=>{const rec=JSON.parse(document.getElementById('ae-recordings').textContent);await __daw.add({t:'rec',id:rec[0].id},0,0);const c=__daw.state().clips[0];c.len=Math.min(c.len,.5);c.fo=.02;__daw.state().loop={on:true,a:0,b:8}}""")
  cat=pg.evaluate('__daw.fxCatalog()');ok('effects catalog from SAE pedals (most of 112)',len(cat)>=80 and 'reverb' in cat and 'compressor' in cat and 'freeze' not in cat,len(cat))
  def export():
    with pg.expect_download(timeout=90000) as dl: pg.click('#dawExport')
    f,x=pcm(open(dl.value.path(),'rb').read());global SR;SR=f[2]*f[1];return x
  base=export()
  # iPhone：FX ボタン → 足す
  pg.locator('.dawHead').first.locator('.dawTB.f').tap();pg.wait_for_timeout(300)
  pg.select_option('.dawFxAdd','reverb');pg.wait_for_timeout(500)
  ui=pg.evaluate("()=>({cards:document.querySelectorAll('.dawFx').length,knobs:document.querySelectorAll('.dawFx input[type=range]').length,fx:__daw.state().tracks[0].fx})")
  ok('iPhone: FX button → add reverb with its knobs',ui['cards']==1 and ui['knobs']>=3 and ui['fx'][0]['id']=='reverb',ui)
  pg.screenshot(path='/tmp/fx_iphone.png')
  wet=export()
  import math
  diff=math.sqrt(sum((x-y)**2 for x,y in zip(base,wet))/len(base));k=int(SR*.9);tail=max(abs(x) for x in wet[k:]);btail=max(abs(x) for x in base[k:])
  ok('reverb is in the export (sound changes, tail after the clip)',diff>1e-3 and tail>btail*4+1e-3,f'rms diff {diff:.4f} tail {tail:.4f} vs {btail:.4f}')
  # オフ＝素通し（ディザーの ±2 LSB 以内）
  pg.locator('.dawFxOn').first.tap();pg.wait_for_timeout(300)
  off=export();md=max(abs(x-y) for x,y in zip(base,off))
  ok('effect off = untouched (within dither)',md<=3/8388608 and len(off)==len(base),f'{md*8388608:.1f} LSB')
  # コンプを足すと山が下がる
  pg.locator('.dawFxOn').first.tap();pg.select_option('.dawFxAdd','compressor');pg.wait_for_timeout(400)
  ok('two effects in order (reverb → compressor)',pg.evaluate("__daw.state().tracks[0].fx.map(e=>e.id).join('>')")=='reverb>compressor')
  pg.locator('.dawFx').nth(1).locator('button',has_text='↑').tap();pg.wait_for_timeout(300)
  ok('reorder with ↑',pg.evaluate("__daw.state().tracks[0].fx.map(e=>e.id).join('>')")=='compressor>reverb')
  # 元に戻す
  pg.evaluate("__daw.undo()");pg.wait_for_timeout(300);ok('undo restores the chain',pg.evaluate("__daw.state().tracks[0].fx.map(e=>e.id).join('>')")=='reverb>compressor')
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
