# v1.21 DAWW：ワープ（音の高さを変えずにテンポを合わせる）。WSOLA の音質・長さ／iPhone で操作／BPM を変えても拍の長さのまま／書き出し
import json,os,sys,struct,math
from playwright.sync_api import sync_playwright
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R={};fail=False
def ok(k,c,i=''):
  global fail;R[k]='PASS' if c else f'FAIL {i}';fail|=not c
def pcm(b):
  o=12;fmt=None;data=None
  while o+8<=len(b):
    cid=b[o:o+4];n=struct.unpack('<I',b[o+4:o+8])[0]
    if cid==b'fmt ':fmt=struct.unpack('<HHIIHH',b[o+8:o+24])
    if cid==b'data':data=b[o+8:o+8+n]
    o+=8+n+(n&1)
  x=[v[0] for v in struct.iter_unpack('<f',data)] if fmt[0]==3 else [int.from_bytes(data[i:i+3],'little',signed=True)/8388608 for i in range(0,len(data)-2,3)]
  return fmt[2],x[0::2]
def freq(x,sr):
  z=[i for i in range(1,len(x)) if x[i-1]<0<=x[i]]
  return (len(z)-1)/((z[-1]-z[0])/sr) if len(z)>2 else 0
def env(x,sr,w=.05):
  n=int(sr*w);return [math.sqrt(sum(v*v for v in x[i:i+n])/n) for i in range(0,len(x)-n,n)]
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required']);d=p.devices['iPhone 13']
  cx=b.new_context(**{k:v for k,v in d.items() if k!='default_browser_type'},accept_downloads=True);pg=cx.new_page();errs=[]
  pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
  pg.goto('http://127.0.0.1:8765/daww/README.md');pg.evaluate("async()=>{await new Promise(r=>{const q=indexedDB.deleteDatabase('saww-daw');q.onsuccess=q.onerror=q.onblocked=()=>r()});localStorage.removeItem('saww.daw.last')}")
  pg.goto('http://127.0.0.1:8765/?open=daw');pg.wait_for_function("document.documentElement.classList.contains('dawOpen')",timeout=15000);pg.wait_for_timeout(800)
  pg.evaluate("()=>{window.exportGate=async()=>true}")
  # WSOLA：440 Hz の正弦波（48 kHz・2 秒）を 1.5 倍・0.7 倍に。高さそのまま・長さどおり・音量が途切れない
  sr=48000
  for F in (1.5,0.7):
    r=pg.evaluate("async F=>{const sr=48000,a=new Array(sr*2);for(let i=0;i<a.length;i++)a[i]=.5*Math.sin(2*Math.PI*440*i/sr);const t=performance.now();const y=await __daw.stretch(a,F,sr);return {y,ms:performance.now()-t}}",F)
    y=r['y'];f=freq(y[2000:-4000],sr);e=env(y[4000:-6000],sr);ratio=min(e)/max(e)
    ok(f'stretch ×{F}: length, pitch kept, no dropouts',abs(len(y)-2*sr*F)<=2 and abs(f-440)<1.5 and ratio>.9,(len(y),round(f,2),round(ratio,3),round(r['ms'])))
  # 10 秒のステレオの計算時間（iPhone で待たされないか）
  ms=pg.evaluate("async()=>{const sr=48000,a=new Array(sr*10);for(let i=0;i<a.length;i++)a[i]=Math.sin(i*.05)*Math.sin(i*.0003);const t=performance.now();await __daw.stretch(a,1.2,sr);return performance.now()-t}")
  ok('10 s of audio stretches fast (< 1.5 s here)',ms<1500,round(ms))
  # iPhone：クリップを選んで ⏱ → 素材のテンポ → 小節に合わせる
  pg.evaluate("""async()=>{const rec=JSON.parse(document.getElementById('ae-recordings').textContent);await __daw.add({t:'rec',id:rec[0].id},0,0);__daw.select([__daw.state().clips[0].id])}""")
  src=pg.evaluate("__daw.state().clips[0].len")
  pg.locator('.dawWarpBtn').tap();pg.wait_for_timeout(300)
  ok('iPhone: ⏱ turns warp on (length unchanged at same tempo)',pg.evaluate("JSON.stringify(__daw.state().clips[0].warp)")=='{"bpm":100}' and abs(pg.evaluate("__daw.state().clips[0].len")-src)<1e-9)
  pg.fill('#dawWarpBpm','125');pg.locator('#dawWarpBpm').dispatch_event('change');pg.wait_for_timeout(300)
  c=pg.evaluate("__daw.state().clips[0]");ok('source tempo 125 → clip 1.25× longer at 100 BPM',abs(c['len']-src*1.25)<1e-6,c['len'])
  pg.locator('#dawWarpFit').tap();pg.wait_for_timeout(500)
  c=pg.evaluate("__daw.state().clips[0]");bars=c['len']/(4*60/100)
  ok('fit to bars → exactly a power-of-two bar count',abs(bars-round(bars))<1e-6 and round(bars)&(round(bars)-1)==0 and 30<=c['warp']['bpm']<=300,(bars,c['warp']))
  pg.screenshot(path='/tmp/warp_iphone.png')
  # BPM を変える：ワープしたクリップは拍の長さのまま
  beats=c['len']*100/60;pg.fill('#dawBpm','120');pg.locator('#dawBpm').dispatch_event('change');pg.wait_for_timeout(300)
  c2=pg.evaluate("__daw.state().clips[0]");ok('BPM change keeps a warped clip the same number of beats',abs(c2['len']*120/60-beats)<1e-6,(beats,c2['len']*2))
  pg.evaluate("__daw.undo()");pg.wait_for_timeout(200);ok('undo of BPM change restores length',abs(pg.evaluate("__daw.state().clips[0].len")-c['len'])<1e-9)
  # 書き出し：伸ばした長さで最後まで音がある
  pg.evaluate("__daw.warpReady()")
  with pg.expect_download(timeout=120000) as dl: pg.click('#dawExport')
  esr,x=pcm(open(dl.value.path(),'rb').read());L=pg.evaluate("__daw.state().clips[0].len");tail=x[int((L-.6)*esr):int((L-.2)*esr)]
  ok('export: warped clip plays to its new end',abs(len(x)/esr-(L+1.5))<.05 and max(abs(v) for v in tail)>1e-3,(len(x)/esr,L))
  pg.evaluate("__daw.play()");pg.wait_for_timeout(1200);pg.evaluate("__daw.stop()")
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
