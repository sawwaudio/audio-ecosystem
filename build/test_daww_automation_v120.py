# v1.20 DAWW：オートメーション（音量・パンの線）。iPhone で点を足す・動かす・消す／元に戻す／書き出しに線どおりに入る／再生中も線どおりに動く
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
  return fmt[2],x[0::2],x[1::2]
def rms(a):return math.sqrt(sum(v*v for v in a)/max(1,len(a)))
def T(cdp,kind,x,y):cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[] if kind=='touchEnd' else [{'x':x,'y':y}]})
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
  # 8 拍ぶんループするクリップ（同じ音が続くので、書き出しの比で線を測れる）
  pg.evaluate("""async()=>{const rec=JSON.parse(document.getElementById('ae-recordings').textContent);await __daw.add({t:'rec',id:rec[0].id},0,0);const P=__daw.state(),c=P.clips[0];c.loop=true;c.len=8*60/P.bpm;c.fi=c.fo=.002;P.loop={on:true,a:0,b:8};P.snap=0;__daw.select([])}""")
  def export():
    with pg.expect_download(timeout=90000) as dl: pg.click('#dawExport')
    return pcm(open(dl.value.path(),'rb').read())
  sr,bl,br=export()
  # iPhone：∿ を押す → 線の編集
  pg.locator('.dawHead').first.locator('.dawTB.au').tap();pg.wait_for_timeout(300)
  ok('iPhone: ∿ opens the automation panel',pg.locator('.dawAutoSeg').count()==1)
  box=pg.locator('#dawCanvas').bounding_box();info=pg.evaluate("()=>({pps:__daw.state().pps,bpm:__daw.state().bpm})")
  X=lambda beat:box['x']+beat*60/info['bpm']*info['pps'];Y=lambda v:box['y']+30+6+(1-v)*(64-12)
  tap(cdp,X(1),Y(.2));pg.wait_for_timeout(200);tap(cdp,X(3),Y(.9));pg.wait_for_timeout(200)
  pts=pg.evaluate("__daw.state().tracks[0].auto.vol");ok('tap adds points where you tap',len(pts)==2 and abs(pts[0][0]-1)<.08 and abs(pts[0][1]-.2)<.05 and abs(pts[1][1]-.9)<.05,pts)
  drag(cdp,X(3),Y(.9),X(5),Y(.6));pg.wait_for_timeout(200)
  pts=pg.evaluate("__daw.state().tracks[0].auto.vol");ok('drag moves a point',len(pts)==2 and abs(pts[1][0]-5)<.1 and abs(pts[1][1]-.6)<.05,pts)
  tap(cdp,X(1),Y(.2));pg.wait_for_timeout(200)
  pts=pg.evaluate("__daw.state().tracks[0].auto.vol");ok('tap on a point removes it',len(pts)==1,pts)
  pg.evaluate("__daw.undo()");pg.wait_for_timeout(200);ok('undo brings it back',len(pg.evaluate("__daw.state().tracks[0].auto.vol"))==2)
  ok('volume slider follows the line (disabled)',pg.locator('.dawHead').first.locator('.dawVol').is_disabled())
  pg.screenshot(path='/tmp/auto_iphone.png')
  # 書き出し：0 拍で 0 → 8 拍で 1 の音量の線。窓ごとに（線の値²）/（.8²）倍になる
  pg.evaluate("()=>{const t=__daw.state().tracks[0];t.auto={vol:[[0,0],[8,1]]}}")
  sr2,wl,wr=export();spb=60/info['bpm'];errs_r=[]
  for beat in (1,3,5,7):
    i0=int((beat-.1)*spb*sr);i1=int((beat+.1)*spb*sr);exp=(beat/8)**2/.64;got=rms(wl[i0:i1])/max(1e-9,rms(bl[i0:i1]));errs_r.append((beat,round(got,3),round(exp,3)))
  ok('export follows the volume line',all(abs(g-e)<=.08*e+.01 for _,g,e in errs_r),errs_r)
  # パン：左 → 右
  pg.evaluate("()=>{const t=__daw.state().tracks[0];t.auto={pan:[[0,-1],[8,1]]}}")
  sr3,pl,pr=export();n=len(pl);a0=rms(pl[:n//5])/max(1e-9,rms(pr[:n//5]));a1=rms(pl[-n//4:-n//8])/max(1e-9,rms(pr[-n//4:-n//8]))
  ok('export follows the pan line (left → right)',a0>3 and a1<.33,(round(a0,2),round(a1,2)))
  # 再生中：AudioParam が線どおり
  pg.evaluate("()=>{const t=__daw.state().tracks[0];t.auto={vol:[[0,0],[8,1]]};__daw.play()}");pg.wait_for_timeout(1500)
  s=pg.evaluate("()=>{const P=__daw.state();return {b:__daw.pos(),g:__daw.trackGain(P.tracks[0].id)}}");exp=(s['b']/8)**2*1.25
  ok('playback follows the line',abs(s['g']-exp)<.12,(s,exp))
  pg.evaluate("__daw.stop&&__daw.stop()")
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
