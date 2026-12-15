"""DAWW selection loops. Serve the SAE repository on 8765, or set DAWW_URL."""
import io
import math
import os
import struct
import wave

from playwright.sync_api import sync_playwright

URL = os.environ.get('DAWW_URL', 'http://127.0.0.1:8765/daww/')


def tone():
    # Deliberately not a whole number of beats, to exercise scheduling at wrap.
    data = io.BytesIO()
    with wave.open(data, 'wb') as wav:
        wav.setparams((1, 2, 48000, 0, 'NONE', ''))
        wav.writeframes(b''.join(struct.pack('<h', round(6800 * math.sin(2 * math.pi * i * 440 / 48000)))
                                 for i in range(21600)))
    return {'name': 'A-440.wav', 'mimeType': 'audio/wav', 'buffer': data.getvalue()}


def check(page):
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    page.wait_for_selector('#dawPlay')
    page.evaluate("__i18n.set('ja')")
    page.set_input_files('.dawImport input', tone())
    sample = page.locator('#dawList .dawItem').filter(has_text='A-440').first
    sample.tap()
    sample.tap()
    page.wait_for_function('__daw.state().clips.length === 1')
    page.evaluate("""async () => {
        const c = __daw.state().clips[0];
        c.start = 1;
        await __daw.add({...c.src}, 1, 3);
        __daw.select([c.id]);
    }""")
    layout = '__daw.state().clips.map(c => [c.id, c.tr, c.start, c.len])'
    original = page.evaluate(layout)
    # Inspect Web Audio times, independent of UI paint rate or wall-clock load.
    page.evaluate("""() => {
        window.starts = [];
        const start = AudioBufferSourceNode.prototype.start;
        AudioBufferSourceNode.prototype.start = function(...args) {
            if (this.buffer && Math.abs(this.buffer.duration - .45) < .0001)
                window.starts.push(args[0]);
            return start.apply(this, args);
        };
    }""")
    button = page.locator('#dawLoopSelection')
    assert button.bounding_box()['height'] >= 44
    button.tap()
    state = page.evaluate('__daw.state()')
    assert state['loop']['on'] and state['loop']['a'] == 1
    assert abs(state['loop']['b'] - 1.75) < .001
    assert not any(c['loop'] for c in state['clips'])
    assert page.locator('#dawLoopRange').inner_text() == '⟲ 0:00.60 – 0:01.05'
    page.wait_for_function('starts.length >= 6 && __daw.sess().now > starts[5]', timeout=10000)
    starts = page.evaluate('starts.slice(0,6)')
    assert all(abs(t - starts[0] - i * .45) < .0001 for i, t in enumerate(starts)), starts
    print('PASS five fractional loop wraps', [round(t - starts[0], 4) for t in starts])
    assert page.evaluate('__daw.active() && __daw.pos() >= 1 && __daw.pos() < 1.75')
    page.wait_for_function('__daw.trackLevel(0) > .001', timeout=4000)
    button.tap()
    assert page.evaluate('!__daw.state().loop.on && __daw.pos() < 2.5')
    page.locator('#dawPlay').tap()
    page.locator('#dawUndo').tap()
    assert page.evaluate('__daw.state().loop.on')
    page.locator('#dawCanvas').tap(position={'x': 49, 'y': 61})
    page.locator('#dawRedo').tap()
    assert not page.evaluate('__daw.state().loop.on')
    assert page.evaluate(layout) == original
    print('PASS loop playback, fractional end, release, undo and redo')

    page.locator('#dawMultiPick').tap()
    page.locator('#dawCanvas').tap(position={'x': 120, 'y': 121})
    assert '2' in page.locator('.dawSelectionInfo strong').inner_text()
    button.tap()
    assert page.locator('#dawLoopRange').inner_text() == '⟲ 0:00.60 – 0:02.25'
    page.locator('#dawPlay').tap()
    page.evaluate("__i18n.set('en')")
    page.wait_for_function("document.getElementById('dawLoopSelection').textContent.includes('Loop off')")
    assert '無変換' not in page.locator('#dawList').inner_text()
    for width in (320, 390, 820, 1280):
        page.set_viewport_size({'width': width, 'height': 844})
        assert page.evaluate("""() => {
            const row = document.querySelector('.dawSelection');
            return row.scrollWidth <= row.clientWidth && row.getBoundingClientRect().right <= innerWidth;
        }"""), width
    print('PASS multiple tracks, English, Japanese, 320–1280 px')

    page.locator('#dawCanvas').focus()
    page.keyboard.press('Shift+L')
    assert not page.evaluate('__daw.state().loop.on')
    page.keyboard.press('Shift+L')
    assert page.evaluate('__daw.active() && __daw.state().loop.on')
    page.locator('#dawLoop').click()
    page.locator('#dawCanvas').click(position={'x': 360, 'y': 21})
    assert page.evaluate('Math.abs(__daw.pos() - 10) < 1')
    page.locator('#dawPlay').click()
    before = page.evaluate('__daw.state().loop')
    canvas = page.locator('#dawCanvas').bounding_box()
    page.mouse.move(canvas['x'] + 72, canvas['y'] + 5)
    page.mouse.down()
    page.mouse.move(canvas['x'] + 216, canvas['y'] + 5, steps=6)
    page.mouse.up()
    assert page.evaluate('__daw.state().loop') == {'on': True, 'a': 2, 'b': 6}
    page.locator('#dawUndo').click()
    assert page.evaluate('__daw.state().loop') == before
    page.locator('#dawRedo').click()
    page.evaluate('__daw.save()')
    page.reload()
    page.wait_for_selector('#dawLoopRange')
    assert page.evaluate('__daw.state().loop') == {'on': True, 'a': 2, 'b': 6}
    assert page.evaluate(layout) == original
    assert not errors, errors
    print('PASS keyboard, live seek, ruler drag, persistence')


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'),
                                     args=['--autoplay-policy=no-user-gesture-required','--mute-audio'])
        try:
            check(browser.new_page(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True))
        finally:
            browser.close()
