"""Run with the app and its sound library served locally on port 8765."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

url = 'http://127.0.0.1:8765/?lang=ja'
html = Path(__file__).resolve().parents[1].joinpath('index.html').read_text()
# Inspect the production selector without publishing a test API.
html = html.replace('function chooseMix(){', """
window.sampleMixes=()=>{
 const result={}, origPlan=ENTITLEMENT.plan, origRights=RIGHTS.mode;
 try{
  for(const plan of ['free','open'])for(const mode of ['all','nosa','cc0']){
   ENTITLEMENT.plan=plan;RIGHTS.mode=mode;
   const counts=[0,0,0,0];
   for(let i=0;i<200;i++){
    const m=chooseMix();
    if(!m || m.ids.length<5 || m.ids.length>8 || m.ids.length!==new Set(m.ids).size ||
      !m.bio.length || !m.instrument.length || !m.place.length || !m.nature.length ||
      m.place.length+m.nature.length>FIELD_MAX ||
      m.bio.some(k=>engineKind(k)!=='bio') ||
      m.instrument.some(k=>!instrAllowed(k)||k==='natureLow') ||
      [...m.bio,...m.place,...m.nature].some(k=>!rightsAllowed(k)||!recAllowed(k)))
      throw Error(plan+' '+mode+' '+JSON.stringify(m));
    counts[m.ids.length-5]++;
   }
   result[plan+' '+mode]=counts;
  }
 }finally{ENTITLEMENT.plan=origPlan;RIGHTS.mode=origRights}
 return result;
};
function chooseMix(){""")

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'), args=['--mute-audio'])
    page = browser.new_page(viewport={'width': 320, 'height': 620}, is_mobile=True,
                            has_touch=True, service_workers='block')
    errors = []
    page.on('pageerror', lambda e: errors.append(e.message))
    page.route('https://**/*', lambda r: r.abort())
    page.route(url, lambda r: r.fulfill(content_type='text/html; charset=utf-8', body=html))
    page.set_default_timeout(9500)
    page.goto(url, wait_until='domcontentloaded')
    ev = page.evaluate
    counts = ev('sampleMixes()')
    assert all(min(v)>0 for v in counts.values()), counts
    print(counts)
    current = """()=>{
      const d=__presetDebug.exportData();
      const ids=__saeMembers().concat(Object.keys(__realDebug.def).concat(['harp','vibes']).filter(k=>d.p[k]));
      return [ids.sort(),d.p.volume,document.getElementById('play').ariaPressed];
    }"""
    first = ev(current)
    assert 5 <= len(first[0]) <= 8 and first[2] != 'true'
    button = page.locator('#rollMix')
    assert 'ランダム' in button.inner_text() and button.bounding_box()['height'] >= 44
    ev("""()=>{const v=document.getElementById('param-volume');v.value=59;v.dispatchEvent(new Event('input'))}""")
    button.tap()
    page.wait_for_function("document.getElementById('play').ariaPressed==='true'")
    second = ev(current)
    page.tap('#dockList')
    assert page.locator('#dockPanelList .dpRow').count()==len(second[0])
    assert int(page.locator('#dockListN').inner_text())==len(second[0])
    page.locator('#dockPanelList [data-layer] input').first.fill('31')
    page.tap('#dockPanelClose')
    assert second[0] != first[0] and second[1] == 59
    page.wait_for_function("__bioDebug.history().length && __fieldDebug.sounding().length>=2")
    page.wait_for_function("__bioDebug.signal().peak>0")
    page.wait_for_timeout(500)
    button.tap()
    third = ev(current)
    assert third[0]!=second[0] and third[1:]==[59,'true']
    page.wait_for_timeout(800)
    page.tap('#tileStopAll')
    page.wait_for_timeout(600)
    page.tap('#recentSoundsBtn')
    page.locator('.rsChoice').first.tap()
    page.tap('.rsPlay')
    page.wait_for_function("document.getElementById('play').ariaPressed==='true'")
    assert ev(current)==third, (ev(current), third)
    page.tap('#tileStopAll')
    page.wait_for_timeout(500)
    link = ev('__share.link()')
    page.goto(link, wait_until='domcontentloaded')
    page.wait_for_function('window.__shareOpened===true')
    assert ev(current)[:2]==third[:2] and ev(current)[2]!='true'
    assert not errors, errors
    browser.close()
    print('PASS: startup, 1200 draws, playback, shuffle, history, volume, stop and share')
