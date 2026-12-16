"""Run against a local SAE checkout on port 8765. All audio is muted."""
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME','/usr/bin/chromium'),args=['--mute-audio'])
    page = browser.new_page(viewport={'width':320,'height':568},service_workers='block',is_mobile=True,has_touch=True)
    errors=[]
    page.on('pageerror', lambda e:errors.append(str(e)))
    page.route('https://**/*',lambda r:r.abort())
    page.set_default_timeout(8000)
    page.goto('http://127.0.0.1:8765/?lang=ja',wait_until='domcontentloaded')
    def positions():
        return page.evaluate("""['miniPlayBtn','tileStopAll'].map(k=>{
            const {x,y,width,height}=document.getElementById(k).getBoundingClientRect();return [x,y,width,height]})""")
    def tap(selector):
        page.locator(selector).first.tap()
    def stopped():
        page.wait_for_timeout(750)
        assert page.evaluate("""!__studioDebug.playing().length &&
          document.getElementById('play').getAttribute('aria-pressed')!=='true' &&
          document.getElementById('dockListN').textContent==='0'""")
    initial=positions()
    assert all(w>=44 and h>=44 for _,_,w,h in initial)
    # A quick scene schedules playback in a timer. Stop before the timer runs.
    page.evaluate("document.querySelector('.qsCard').click();document.getElementById('tileStopAll').click()")
    stopped()
    # Starting automatic playback can yield while awaiting samples.
    page.evaluate("document.getElementById('miniPlayBtn').click();document.getElementById('tileStopAll').click()")
    stopped()
    page.evaluate("""async()=>{
      const d=__studioDebug;
      window.bed=d.addUser('user sound',new AudioBuffer({length:96000,sampleRate:48000}),'import');
      const pending=d.start(bed);
      d.stopEverything();
      await pending;
    }""")
    stopped()
    # Play a biological recording and an independent loop. Only the former
    # transfers to the autonomous engine. Both must survive an auto pause.
    page.evaluate("""async()=>{await __studioDebug.start('blackbird');await __studioDebug.start(bed)}""")
    assert page.evaluate("__studioDebug.playing().length===2")
    assert positions()==initial
    tap('#miniPlayBtn')
    page.wait_for_function("document.getElementById('play').getAttribute('aria-pressed')==='true'")
    assert page.evaluate("__studioDebug.playing().length===1 && __studioDebug.isOn('blackbird')")
    assert positions()==initial
    tap('#miniPlayBtn')
    page.wait_for_function("document.getElementById('play').getAttribute('aria-pressed')==='false' && __studioDebug.playing().length===2")
    assert positions()==initial
    tap('#dockList')
    page.locator('#dockVolume').fill('35')
    assert page.locator('#param-volume').input_value()=='35'
    assert page.locator('#dockLevel').text_content()=='35%'
    tap('.dpRow[data-id="blackbird"] .dpRemove')
    assert page.evaluate("__studioDebug.playing().length===1 && __studioDebug.isOn(bed)")
    page.keyboard.press('Escape')
    assert page.locator('#dockPanel').is_hidden()
    tap('#tileStopAll')
    stopped()
    assert positions()==initial
    # A global stop must silence a studio loop without destroying it.
    page.evaluate("""async()=>{const data=new Float32Array(44100);
        await __looper.loadPCM(0,data,data,44100)}""")
    assert page.evaluate('__looper.active()')
    tap('#tileStopAll')
    assert page.evaluate("!__looper.active() && __looper.buffer(0).length===44100")
    page.evaluate("""async()=>{__looper.play(0); await __looper.rec(0)}""")
    page.wait_for_timeout(450)
    tap('#tileStopAll')
    stopped()
    assert page.evaluate("!__looper.active() && __looper.buffer(0).length===44100")
    assert not errors,errors
    browser.close()
    print('PASS dock controls, pending play cancellation, manual loops, auto pause, volume, individual stop')
