"""Serve SAE on 127.0.0.1:8765 and run with python3 -B build/test_instrument_layout.py."""
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=which('chromium'), args=['--mute-audio'])
    p = b.new_page(viewport={'width':390,'height':844}, has_touch=True, is_mobile=True,
                   service_workers='block', reduced_motion='reduce')
    errors = []
    p.on('pageerror', lambda e: errors.append(e.message))
    p.route('https://**/*', lambda r: r.abort())
    p.set_default_timeout(8500)
    p.goto('http://127.0.0.1:8765/?lang=ja',wait_until='domcontentloaded')
    for w,h in [(320,568),(390,844),(430,932),(820,1180),(844,390),(1366,850)]:
        p.set_viewport_size({'width':w,'height':h})
        p.wait_for_timeout(240)
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        first = p.locator('.tilePlay').first.bounding_box()
        dock = p.locator('#dock').bounding_box()
        print(w, first, dock['y'])
        assert first['y']+first['height'] <= dock['y']
        for item in ('#guideSwitch','#savedOnly','#tileAddUser','#miniPlayBtn','#dockList','#tileStopAll'):
            box = p.locator(item).bounding_box()
            assert min(box['width'],box['height'])>=44, (item,box)
    p.set_viewport_size({'width':390,'height':844})
    p.locator('#tileFilters [data-f=birds]').tap()
    p.evaluate("window.scrollTo({top:520,behavior:'instant'})")
    p.wait_for_timeout(300)
    p.locator('.jump a[href="#playGroup"]').tap()
    p.wait_for_function("document.getElementById('playGroup').getBoundingClientRect().top<20")
    assert p.locator('#param-volume').is_visible()
    p.locator('#param-volume').fill('29')
    p.locator('#dockList').tap()
    assert p.locator('#dockVolume').input_value() == '29'
    p.keyboard.press('Escape')
    p.locator('.jump a[href="#tileSection"]').tap()
    p.wait_for_function("Math.abs(scrollY-520)<4")
    assert p.locator('#tileFilters [data-f=birds]').get_attribute('aria-pressed') == 'true'
    assert not errors, errors
    b.close()
