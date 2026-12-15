# v1.24 DAWW：セッションビュー。マスに置く・押すと次の小節の頭から鳴る・1トラック1マス・シーン・アレンジに録る（小節の位置のまま）
import json,os,sys
from playwright.sync_api import sync_playwright
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R={};fail=False;SHOT=os.environ.get('SHOT')
def ok(k,c,i=''):
  global fail;R[k]='PASS' if c else f'FAIL {i}';fail|=not c
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required']);d=p.devices['iPhone 13']
  cx=b.new_context(**{k:v for k,v in d.items() if k!='default_browser_type'});pg=cx.new_page();errs=[]
  pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
  pg.goto('http://127.0.0.1:8765/daww/README.md');pg.evaluate("async()=>{await new Promise(r=>{const q=indexedDB.deleteDatabase('saww-daw');q.onsuccess=q.onerror=q.onblocked=()=>r()});localStorage.removeItem('saww.daw.last')}")
  pg.goto('http://127.0.0.1:8765/?open=daw');pg.wait_for_function("document.documentElement.classList.contains('dawOpen')",timeout=15000);pg.wait_for_timeout(800)
  pg.evaluate("()=>{const i=document.getElementById('dawBpm');i.value='120';i.dispatchEvent(new Event('change'))}")
  # ▦ でセッションビューへ（アレンジは隠れる）
  pg.locator('#dawSessBtn').tap();pg.wait_for_timeout(200)
  v=pg.evaluate("()=>({arr:getComputedStyle(document.querySelector('.dawArr')).display,cells:document.querySelectorAll('.dawCell').length,scenes:document.querySelectorAll('.dawSScene[data-scene]').length,on:__daw.sess().on})")
  ok('▦ shows the session grid (4 tracks × 8 scenes) and hides the arrangement',v['on'] and v['arr']=='none' and v['cells']==32 and v['scenes']==8,v)
  # iPhone：音を押してからマスを押して置く
  pg.locator('.dawTabs button[data-tab="rec"]').tap();pg.wait_for_timeout(200)
  pg.locator('.dawItem').first.tap();pg.wait_for_timeout(300);pg.locator('.dawCell[data-key$=":0"]').first.tap()
  pg.wait_for_function("Object.keys(__daw.sess().data.cells).length===1",timeout=20000)
  c=pg.evaluate("()=>{const [k,c]=Object.entries(__daw.sess().data.cells)[0];return {k,bars:c.bars,has:document.querySelector('.dawCell[data-key=\"'+k+'\"]').classList.contains('has')}}")
  ok('tap a sound, then a slot: the slot is filled (bars chosen from the length)',c['has'] and c['bars'] in (1,2,4,8,16),c)
  # 短い音をほかのマスにも（テストは API で）
  pg.evaluate("""async()=>{const rec=JSON.parse(document.getElementById('ae-recordings').textContent);const D=__daw.sess().data;
    for(const [ti,i] of [[0,1],[1,0],[1,2],[0,2]])await __daw.sessFill(ti,i,{t:'rec',id:rec[0].id});for(const c of Object.values(__daw.sess().data.cells))c.bars=1}""")
  pg.locator('.dawCell[data-key$=":0"]').first.tap()
  pg.wait_for_function("__daw.sess().tracks.length===1",timeout=20000);s0=pg.evaluate("__daw.sess()")
  ok('first launch starts the session clock right away',s0['running'] and abs(s0['tracks'][0]['start']-s0['t0'])<1e-6,s0['tracks'])
  pg.wait_for_timeout(700);pg.evaluate("__daw.sessLaunch(1,0)");pg.wait_for_function("__daw.sess().tracks.length===2",timeout=10000);s1=pg.evaluate("__daw.sess()")
  st=[x for x in s1['tracks'] if x['key'].endswith(':0') and x['t']!=s0['tracks'][0]['t']][0];ph=(st['start']-s1['t0'])/2.0
  ok('next launch waits for the next bar (120 BPM 4/4 = 2 s grid)',abs(ph-round(ph))<1e-6 and st['start']>s1['now'],(ph,st['start']-s1['now']))
  # 混雑時には音声クロックと実時間がずれるので、実際の小節頭を待つ。
  def after_bar(start):
    pg.wait_for_function('at=>__daw.sess().now >= at+.15',arg=start,timeout=12000)
  after_bar(st['start'])
  on=pg.evaluate("()=>[...document.querySelectorAll('.dawCell.on')].map(b=>b.dataset.key)")
  ok('playing slots light up',len(on)==2,on)
  lv=max(pg.evaluate("()=>new Promise(r=>{let m=0,n=0;const f=()=>{m=Math.max(m,__daw.trackLevel(0),__daw.trackLevel(1));if(++n<40)setTimeout(f,25);else r(m)};f()})") for _ in range(2))
  ok('launched slots really sound through their tracks',lv>1e-3,lv)
  # 同じトラックの別のマス：前のマスは次の小節で止まる（1トラック1マス）
  q=pg.evaluate("""async()=>{await __daw.sessLaunch(0,1);return {
    s:__daw.sess(),q:document.querySelectorAll('.dawCell.q').length,
    on:[...document.querySelectorAll('.dawCell.on')].map(b=>b.dataset.key)}}""")
  ok('queued replacement keeps the playing slot lit until the bar', s0['tracks'][0]['key'] in q['on'] and q['q']==1, q['on'])
  after_bar(next(x['start'] for x in q['s']['tracks'] if x['key'].endswith(':1')))
  s2=pg.evaluate("__daw.sess()")
  t0id=s0['tracks'][0]['t'];keys=[x['key'] for x in s2['tracks'] if x['t']==t0id]
  ok('same track: the new slot is queued, then replaces the old one at the bar',q['q']==1 and keys==[t0id+':1'] and len(s2['tracks'])==2,(q['q'],keys))
  # シーン 3：両方のトラックのマス 3 が同じ小節の頭で始まる
  pg.locator('.dawSScene[data-scene="2"]').tap();pg.wait_for_timeout(150);s3=pg.evaluate("__daw.sess()")
  ks=sorted(x['key'].split(':')[1] for x in s3['tracks']);starts={round(x['start'],6) for x in s3['tracks']}
  ok('scene ▶ launches the whole row on one bar',ks==['2','2'] and len(starts)==1,(ks,starts))
  # アレンジに録る
  after_bar(s3['tracks'][0]['start']);pg.locator('#dawSessRec').tap();after_bar(pg.evaluate('__daw.sess().now')+4);pg.locator('#dawSessRec').tap();pg.wait_for_timeout(200)
  cl=pg.evaluate("()=>__daw.state().clips.map(c=>({s:c.start,tr:c.tr,len:c.len}))")
  ok('● records launched slots into the arrangement on the bar grid',len(cl)>=2 and all(abs(c['s']/4-round(c['s']/4))<1e-6 for c in cl) and len({c['tr'] for c in cl})==2,cl)
  pg.evaluate("__daw.undo()");ok('the recording is one undo step',pg.evaluate("__daw.state().clips.length")==0)
  if SHOT:
    pg.evaluate("()=>{document.querySelector('.dawCell[data-key$=\":2\"]').click()}");pg.wait_for_timeout(1200);pg.screenshot(path=SHOT)
  # 全部止める：次の小節で全部止まり、時計も止まる
  pg.locator('#dawSessStop').tap();pg.wait_for_function('!__daw.sess().running',timeout=12000);ok('■ stop all stops at the bar and the clock ends',not pg.evaluate("__daw.sess().running"))
  # アレンジのクリップを「▦ セッションへ」、マスを「→ アレンジへ」
  pg.evaluate("__daw.redo()");pg.locator('#dawSessBtn').tap();pg.wait_for_timeout(200)
  pg.evaluate("()=>__daw.select([__daw.state().clips[0].id])");pg.wait_for_timeout(100);n0=len(pg.evaluate("__daw.sess().data.cells"))
  ok('▦ again returns to the arrangement',pg.evaluate("getComputedStyle(document.querySelector('.dawArr')).display")!='none' and not pg.evaluate("__daw.sess().on"))
  pg.locator('#dawToSess').tap();pg.wait_for_timeout(200);n1=len(pg.evaluate("__daw.sess().data.cells"));pg.locator('#dawSessBtn').tap();pg.wait_for_timeout(200)
  ok('arrangement clip → ▦ To session fills a free slot (selected in the session)',n1==n0+1 and pg.evaluate("__daw.sess().sel") is not None and pg.locator('.dawCell.sel').count()==1,(n0,n1))
  nc=pg.evaluate("__daw.state().clips.length");pg.locator('#dawCellToArr').tap();pg.wait_for_timeout(150)
  ok('slot → To arrangement adds a clip',pg.evaluate("__daw.state().clips.length")==nc+1)
  # アレンジの再生を始めると、セッションは止まる
  pg.evaluate("__daw.sessLaunch(0,0)");pg.wait_for_function("__daw.sess().running",timeout=10000);pg.evaluate("__daw.play()");pg.wait_for_timeout(100)
  ok('starting the arrangement halts the session',not pg.evaluate("__daw.sess().running"));pg.evaluate("__daw.stop()")
  # 保存される
  pg.evaluate("__daw.save()");pg.wait_for_timeout(300)
  ok('session slots are saved with the project',pg.evaluate("async()=>{const id=localStorage.getItem('saww.daw.last');return await new Promise(r=>{const q=indexedDB.open('saww-daw');q.onsuccess=()=>{const t=q.result.transaction('projects').objectStore('projects').get(id);t.onsuccess=()=>r(Object.keys((t.result.sess||{}).cells||{}).length)}})}")>=5)
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
