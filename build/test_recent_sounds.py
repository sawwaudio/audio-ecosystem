"""Playwright regression for recent combinations. No requests leave the machine."""
from pathlib import Path
from urllib.parse import unquote, urlparse
from playwright.sync_api import sync_playwright
import os

root = Path(__file__).resolve().parents[1]
index = Path(os.environ.get('SAE_INDEX', root / 'index.html'))
key = 'saww.recent-sounds.v1'


def serve(route):
    path = unquote(urlparse(route.request.url).path)
    if not path.startswith('/audio-ecosystem/'):
        route.abort()
        return
    name = path[len('/audio-ecosystem/'):]
    src = (root/name).resolve()
    if not name:
        route.fulfill(path=index)
    elif src.is_relative_to(root) and src.is_file():
        route.fulfill(path=src)
    else:
        route.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME', '/usr/bin/chromium'),args=['--mute-audio'])
    page = browser.new_page(viewport={'width':320,'height':568}, service_workers='block', is_mobile=True, has_touch=True)
    page.set_default_timeout(7000)
    page.route('**/*',serve)
    errors = []
    page.on('pageerror',lambda e: (print('error:',e),errors.append(str(e))))
    page.goto('https://sawwaudio.github.io/audio-ecosystem/?lang=ja', wait_until='domcontentloaded')
    assert not page.locator('#recentSoundsBtn').count()
    page.evaluate("""async () => {
        const d=__studioDebug;
        window.ids=['private-first','private-second','private-third'].map(name=>d.addUser(
          name,new AudioBuffer({length:96000,sampleRate:48000}),'import'));
        d.setSoundVol(ids[0],25);
        for (const id of ids) await d.start(id);
    }""")
    page.wait_for_selector('#recentSoundsBtn')
    page.evaluate('__studioDebug.stopAll()')
    page.wait_for_timeout(600)
    saved = page.evaluate('k=>JSON.parse(localStorage.getItem(k))',key)
    assert len(saved)==1 and len(saved[0])==3 and 'private-' not in str(saved), saved
    page.evaluate('__studioDebug.setSoundVol(ids[0],70)')
    page.locator('#recentSoundsBtn').tap()
    page.locator('.rsChoice').first.tap()
    assert page.evaluate('!__studioDebug.playing().length && __studioDebug.state(ids[0]).vol===70')
    page.locator('.rsPlay').tap()
    page.wait_for_function('__studioDebug.playing().length===3 && __studioDebug.state(ids[0]).vol===25')
    page.evaluate('__studioDebug.stopAll()')
    page.reload(wait_until='domcontentloaded')
    page.locator('#recentSoundsBtn').tap()
    page.locator('.rsChoice').first.tap()
    assert '利用不可' in page.locator('#recentSounds').inner_text()
    assert page.locator('.rsPlay').is_disabled()
    page.locator('#recentSounds .rsHead button').tap()
    page.locator('.qsCard[data-scene="japan"]').tap()
    page.wait_for_function('''k=>JSON.parse(localStorage.getItem(k))[0].some(s=>s.auto!=null)''',arg=key,timeout=36000)
    page.locator('#tileStopAll').tap()
    page.wait_for_timeout(700)
    page.locator('#recentSoundsBtn').tap()
    page.locator('.rsChoice').first.tap()
    assert page.locator('#play').get_attribute('aria-pressed') != 'true'
    page.locator('.rsPlay').tap()
    page.wait_for_function("document.getElementById('play').getAttribute('aria-pressed') === 'true'")
    assert not errors,errors
    print('Recent mixes: manual, auto, stop, volume, no autoplay, unavailable local sources passed')
    browser.close()
