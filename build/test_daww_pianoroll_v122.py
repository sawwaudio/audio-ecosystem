# v1.22 DAWW：実録音の楽器で弾くピアノロール。iPhone で音符を置く・動かす・消す／書き出しで正しい時刻と高さ／BPM を変えても拍のまま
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
def onset(x,sr,a,b):
  w=int(sr*.002);seg=x[int(a*sr):int(b*sr)];thr=max(1e-4,.1*max(abs(v) for v in seg))
  for i in range(int(a*sr),int(b*sr),w):
    if max(abs(v) for v in x[i:i+w])>thr:return i/sr
  return None
def pitch(x,sr,t):
  s=x[int(t*sr):int(t*sr)+int(sr*.12)];n=len(s);best=0;bl=0
  for lag in range(int(sr/1000),int(sr/60)):
    c=sum(s[i]*s[i+lag] for i in range(0,n-lag,2))
    if c>best:best=c;bl=lag
  return sr/bl if bl else 0
T=lambda cdp,k,x,y:cdp.send('Input.dispatchTouchEvent',{'type':k,'touchPoints':[] if k=='touchEnd' else [{'x':x,'y':y}]})
def tap(cdp,x,y):T(cdp,'touchStart',x,y);T(cdp,'touchEnd',x,y)
def drag(cdp,x,y,x2,y2):
  T(cdp,'touchStart',x,y)
  for i in range(1,11):T(cdp,'touchMove',x+(x2-x)*i/10,y+(y2-y)*i/10)
  T(cdp,'touchEnd',x2,y2)
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required']);d=p.devices['iPhone 13']
  cx=b.new_context(**{k:v for k,v in d.items() if k!='default_browser_type'},accept_downloads=True);pg=cx.new_page();errs=[];cdp=cx.new_cdp_session(pg)
  pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
  pg.goto('http://127.0.0.1:8765/daww/README.md');pg.evaluate("async()=>{await new Promise(r=>{const q=indexedDB.deleteDatabase('saww-daw');q.onsuccess=q.onerror=q.onblocked=()=>r()});localStorage.removeItem('saww.daw.last')}")
  pg.goto('http://127.0.0.1:8765/?open=daw');pg.wait_for_function("document.documentElement.classList.contains('dawOpen')",timeout=15000);pg.wait_for_timeout(800)
  pg.evaluate("()=>{window.exportGate=async()=>true}")
  # 楽器の一覧に「♪ 打ち込み」
  pg.locator('.dawTabs button[data-tab=inst]').tap();pg.wait_for_timeout(300)
  ok('instrument list offers a piano-roll clip per instrument',pg.locator('.dawItem',has_text='♪').count()>=40,pg.locator('.dawItem',has_text='♪').count())
  pg.evaluate("async()=>{const id=await __daw.add({t:'notes',id:'grandPiano'},0,0);__daw.select([id])}");pg.wait_for_timeout(600)
  ok('piano roll opens for a notes clip',pg.locator('#dawPR').count()==1)
  ok('inspector shows no stray "null" text',not pg.evaluate("()=>[...document.getElementById('dawInspector').childNodes].some(n=>n.nodeType===3&&n.textContent==='null')"))
  pg.locator('#dawPR').scroll_into_view_if_needed();pg.wait_for_timeout(200)
  bx=pg.locator('#dawPR').bounding_box();lo=pg.evaluate("()=>{const c=__daw.state().clips[0];return null}")
  # ピクセル→拍・音：鍵盤 34px、行 16px
  st=pg.evaluate("()=>({w:document.querySelector('.dawPRw').clientWidth,len:__daw.state().clips[0].len,bpm:__daw.state().bpm})")
  totalB=st['len']*st['bpm']/60;ppb=max(44,(st['w']-34)/totalB)
  X=lambda beat:bx['x']+34+beat*ppb+3;Y=lambda row:bx['y']+row*16+8
  tap(cdp,X(0),Y(8));pg.wait_for_timeout(300);bx=pg.locator('#dawPR').bounding_box();tap(cdp,X(2),Y(4));pg.wait_for_timeout(300)
  ns=pg.evaluate("__daw.state().clips[0].notes");ok('tap adds notes on the grid',len(ns)==2 and ns[0][0]==0 and ns[1][0]==2 and ns[1][2]-ns[0][2]==4,ns)
  bx=pg.locator('#dawPR').bounding_box();drag(cdp,X(2),Y(4),X(3),Y(1));pg.wait_for_timeout(300)
  ns2=pg.evaluate("__daw.state().clips[0].notes");ok('drag moves a note in time and pitch',len(ns2)==2 and ns2[1][0]==3 and ns2[1][2]==ns[1][2]+3,ns2)
  bx=pg.locator('#dawPR').bounding_box();tap(cdp,X(3),Y(1));pg.wait_for_timeout(300)
  ok('tap on a note removes it',len(pg.evaluate("__daw.state().clips[0].notes"))==1)
  pg.evaluate("__daw.undo()");pg.wait_for_timeout(300);ok('undo brings it back',len(pg.evaluate("__daw.state().clips[0].notes"))==2)
  pg.screenshot(path='/tmp/pianoroll_iphone.png')
  # 書き出し：C4 を 0 拍、G4 を 2 拍に（120 BPM → 0 秒・1 秒）
  pg.evaluate("()=>{const P=__daw.state();P.bpm=120;const c=P.clips[0];c.len=4*60/120;c.notes=[[0,1,60,.9],[2,1,67,.9]];__daw.select([])}")
  def export():
    with pg.expect_download(timeout=90000) as dl: pg.click('#dawExport')
    return pcm(open(dl.value.path(),'rb').read())
  sr,x=export();o1=onset(x,sr,0,.5);o2=onset(x,sr,.7,1.4);f1=pitch(x,sr,.05);f2=pitch(x,sr,1.05)
  ok('export: notes start on time',o1 is not None and o1<.02 and o2 is not None and abs(o2-1.0)<.02,(o1,o2))
  ok('export: notes at the right pitch (C4, G4)',abs(f1-261.63)/261.63<.03 and abs(f2-392.0)/392<.03,(round(f1,1),round(f2,1)))
  # BPM を 60 に：2 拍目の音符は 2 秒に
  pg.fill('#dawBpm','60');pg.locator('#dawBpm').dispatch_event('change');pg.wait_for_timeout(300)
  sr,x=export();o2=onset(x,sr,1.5,2.4);ok('BPM change keeps notes on their beats',o2 is not None and abs(o2-2.0)<.02 and abs(pg.evaluate("__daw.state().clips[0].len")-4.0)<1e-6,o2)
  pg.evaluate("__daw.play()");pg.wait_for_timeout(1000);pg.evaluate("__daw.stop()")
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
