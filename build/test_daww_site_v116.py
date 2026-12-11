# /daww/ の3画面と SDK が、このサイトでエラーなく開くか（python3 -m http.server 8765 を別に立てておく）
import json,os,sys
from playwright.sync_api import sync_playwright
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R={};fail=False
def ok(k,c,i=''):
  global fail;R[k]='PASS' if c else f'FAIL {i}';fail|=not c
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME);pg=b.new_page();errs=[]
  pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
  pg.goto('http://127.0.0.1:8765/daww/');pg.wait_for_url('**/?open=daw*',timeout=10000)  # v1.17 統合：/daww/ は SAE の DAW を開く入口
  pg.wait_for_function("document.documentElement.classList.contains('dawOpen')",timeout=15000)
  ok('DAWW opens (the one DAW)',pg.evaluate('__daw.state().tracks.length')>0)
  pg.goto('http://127.0.0.1:8765/daww/inbox.html');pg.wait_for_timeout(800);ok('inbox opens',not errs,errs[:2])
  pg.goto('http://127.0.0.1:8765/daww/integrity-lab.html');pg.wait_for_timeout(800);ok('Integrity Lab opens',not errs,errs[:2])
  pg.goto('http://127.0.0.1:8765/index.html');pg.add_script_tag(url='/daww/sdk/saww-handoff.js')
  ok('SDK loads on the SAE page',pg.evaluate("typeof sawwHandoff==='object'&&typeof sawwHandoff.sendToDaww==='function'"))
  pg.add_script_tag(url='/daww/sdk/saww-core.js');ok('core SDK loads',pg.evaluate("typeof sawwCore==='object'&&typeof sawwCore.resamplePlanar==='function'"))
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
