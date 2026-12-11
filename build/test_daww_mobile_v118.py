# v1.18 DAWW：iPhone の操作性（音のカードが読めて指で横にすべる・2タップで置く）・サンプラー ⇄ DAWW・SSA の録音と保存ループの棚・表記 DAWW
# python3 -m http.server 8765 をリポジトリ直下で別に立てておく
import json,os,sys
from playwright.sync_api import sync_playwright
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R={};fail=False
def ok(k,c,i=''):
  global fail;R[k]='PASS' if c else f'FAIL {i}';fail|=not c
def swipe(cdp,x,y,dx):
  cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
  for i in range(1,11): cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+dx*i/10,'y':y}]})
  cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required']);d=p.devices['iPhone 13']
  cx=b.new_context(**{k:v for k,v in d.items() if k!='default_browser_type'});pg=cx.new_page();errs=[]
  pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
  pg.goto('http://127.0.0.1:8765/daww/README.md')  # 同じサイトの、アプリを読まないページで用意する（アプリが DB を開いていると消せない）
  # SSA の録音と保存ループを、それぞれのアプリと同じ形で置いておく（同じサイト＝同じ IndexedDB）
  pg.evaluate("""async()=>{for(const n of ['saww-daw','sa-daw','saww-looper'])await new Promise(r=>{const q=indexedDB.deleteDatabase(n);q.onsuccess=q.onerror=q.onblocked=()=>r()});localStorage.removeItem('saww.daw.last');
    const put=(name,stores,store,key,val)=>new Promise((res,rej)=>{const q=indexedDB.open(name,1);q.onupgradeneeded=()=>{for(const [s,o] of stores)q.result.createObjectStore(s,o)};q.onsuccess=()=>{const t=q.result.transaction(store,'readwrite');key==null?t.objectStore(store).put(val):t.objectStore(store).put(val,key);t.oncomplete=()=>{q.result.close();res()};t.onerror=()=>rej(t.error)}});
    const n=44100,x=new Float32Array(n);for(let i=0;i<n;i++)x[i]=.3*Math.sin(2*Math.PI*523.25*i/44100);
    await put('sa-daw',[['projects'],['audio']],'audio','aSSA1',{sr:44100,ch:[x,x],name:'Bach take'});
    await put('saww-looper',[['loops',{keyPath:'id'}]],'loops',null,{id:'Ltest',name:'LOOP test',created:'',sr:44100,len:n,l:x,r:x})}""")
  pg.goto('http://127.0.0.1:8765/?open=daw');pg.wait_for_function("document.documentElement.classList.contains('dawOpen')",timeout=15000);pg.wait_for_timeout(800)
  # 1 iPhone：カードが読める大きさ・指で横にすべる
  info=pg.evaluate("""()=>{const l=document.getElementById('dawList'),it=l.querySelector('.dawItem'),s=it.querySelector('strong'),r=it.getBoundingClientRect(),lr=l.getBoundingClientRect();return {listH:l.clientHeight,itemH:r.height,clipped:s.scrollHeight>s.clientHeight+1||r.bottom>lr.bottom+1,drag:it.getAttribute('draggable'),tabsH:document.querySelector('.dawTabs').getBoundingClientRect().height}}""")
  ok('iPhone: sound cards readable (not squashed)',info['itemH']>=56 and not info['clipped'] and info['tabsH']<=40,info)
  ok('iPhone: cards are not draggable (finger scroll wins)',info['drag'] is None,info)
  cdp=cx.new_cdp_session(pg);bb=pg.query_selector('#dawList').bounding_box();swipe(cdp,bb['x']+bb['width']*.8,bb['y']+bb['height']/2,-220);pg.wait_for_timeout(700)
  sl=pg.evaluate("document.getElementById('dawList').scrollLeft");ok('iPhone: finger swipe scrolls the sounds',sl>100,sl)
  tb=pg.query_selector('.dawTabs').bounding_box();swipe(cdp,tb['x']+tb['width']*.8,tb['y']+tb['height']/2,-200);pg.wait_for_timeout(700)
  ok('iPhone: tab row scrolls sideways',pg.evaluate("document.querySelector('.dawTabs').scrollLeft")>20)
  # 2 2タップで再生位置に置く
  n0=pg.evaluate('__daw.state().clips.length');pg.locator('#dawList .dawItem').nth(1).tap();pg.wait_for_timeout(500);pg.locator('#dawList .dawItem').nth(1).tap()
  pg.wait_for_function(f"__daw.state().clips.length>{n0}",timeout=20000);ok('iPhone: tap the same sound twice → placed at the playhead',True)
  # 3 SSA の録音・保存ループ
  pg.evaluate("document.querySelector('.dawTabs [data-tab=\"ssa\"]').click()");pg.wait_for_function("/Bach take/.test(document.getElementById('dawList').textContent)",timeout=10000)
  c1=pg.evaluate("async()=>{await __daw.add({t:'ssa',id:'aSSA1'},1,0);const c=__daw.state().clips.at(-1);return {name:c.src.name,len:c.len}}")
  ok('SSA takes on the shelf and usable',c1['name'].startswith('SSA') and abs(c1['len']-1)<.01,c1)
  pg.evaluate("document.querySelector('.dawTabs [data-tab=\"loop\"]').click()");pg.wait_for_function("/LOOP test/.test(document.getElementById('dawList').textContent)",timeout=10000)
  ok('saved loops (SAE・SSA) on the shelf',pg.evaluate("async()=>{await __daw.add({t:'sloop',id:'Ltest'},2,0);return __daw.state().clips.at(-1).src.name}")=='LOOP test')
  # 4 サンプラー ⇄ DAWW
  r=pg.evaluate("""async()=>{const c=__daw.state().clips.at(-1);c.st=3;c.rev=true;__daw.select([c.id]);await new Promise(r=>setTimeout(r,100));
    [...document.querySelectorAll('#dawInspector button')].find(b=>/サンプラー|Sampler/.test(b.textContent)).click();await new Promise(r=>setTimeout(r,800));
    const pads=__daw.pads(),i=pads.findIndex(Boolean),p=pads[i];document.querySelector('.dawTabs [data-tab="pad"]').click();await new Promise(r=>setTimeout(r,200));
    const listed=document.getElementById('dawList').textContent;const id=await __daw.add({t:'pad',i},3,0);const k=__daw.state().clips.find(x=>x.id===id);
    return {pad:i,len:p.buf.duration,pitch:p.pitch,listed:/LOOP test/.test(listed),clip:{st:k.st,rev:k.rev,len:k.len}}}""")
  ok('clip → sampler pad (range, pitch kept)',r['pad']>=0 and abs(r['len']-1)<.01 and r['pitch']==3,r)
  ok('sampler pad → clip (pitch/loop as clip settings)',r['listed'] and r['clip']['st']==3 and abs(r['clip']['len']-1)<.01,r)
  # 5 表記
  t=pg.evaluate("()=>document.getElementById('dawLauncher').textContent+' '+document.title")
  ok('wording: DAWW only (no saww DAWW / bare DAW)','DAWW' in t and 'saww DAWW' not in t and not __import__('re').search(r'\bDAW\b',t),t[:120])
  pg.screenshot(path='/tmp/m_final.png');ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
