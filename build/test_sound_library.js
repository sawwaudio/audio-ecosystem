// Serve the repo on 127.0.0.1:8765. Optional CHROME=/path/to/chromium.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME || undefined,
    args: ['--autoplay-policy=no-user-gesture-required', '--disable-webgl', '--mute-audio']
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, serviceWorkers: 'block'
    });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('https://**/*', r => r.abort());
    await page.goto('http://127.0.0.1:8765/?lang=ja', {waitUntil:'domcontentloaded'});
    const query = page.locator('#soundQuery');
    const tile = id => page.locator('.tile[data-id="' + id + '"]');
    const saved = page.locator('#savedOnly');
    const library = async (term, id) => {
      await query.fill(term);
      await tile(id).waitFor({state:'visible'});
      await page.waitForFunction(id => document.querySelectorAll('.tile').length === 1 &&
          document.querySelector('.tile').dataset.id === id, id);
    };
    await library('ひぐらし　Σ64', 'higurashi');
    await tile('higurashi').locator('.soundStar').tap();
    assert.equal(await page.locator('#savedN').textContent(), '1');
    assert.deepEqual(await page.evaluate(() => __studioDebug.playing()), []);
    await tile('higurashi').locator('.tilePlay').tap();
    await page.waitForFunction(() => __studioDebug.playing().includes('higurashi'));
    await library('ｒａｉｎ－ｆｉｅｌｄ', 'rain-field');
    assert.equal(await page.locator('#tabAmbience').getAttribute('aria-selected'), 'true');
    assert.deepEqual(await page.evaluate(() => __studioDebug.playing()), ['higurashi']);
    await tile('rain-field').locator('.soundStar').tap();
    const stop = id => page.locator('#liveList button[data-id="' + id + '"]');
    await library('クロウタドリ', 'blackbird');
    await tile('blackbird').locator('.tilePlay').tap();
    await page.waitForFunction(() => __studioDebug.playing().length === 2);
    assert.equal(await page.locator('#liveList button').count(), 2);
    assert.match(await stop('higurashi').getAttribute('aria-label'), /停止.*ヒグラシ/);
    assert((await stop('blackbird').boundingBox()).height >= 44);
    await page.locator('#tabAmbience').tap();
    await saved.tap();
    await query.fill('nonexistent');
    await page.locator('#clearSoundFilters').waitFor({state:'visible'});
    assert.deepEqual(await page.evaluate(() => __studioDebug.playing()), ['higurashi', 'blackbird']);
    await stop('blackbird').tap();
    assert.deepEqual(await page.evaluate(() => __studioDebug.playing()), ['higurashi']);
    assert.equal(await query.inputValue(),'nonexistent');
    await page.locator('#clearSoundFilters').tap();
    assert.equal(await query.inputValue(),'');
    assert.equal(await saved.getAttribute('aria-pressed'),'false');
    assert.deepEqual(await page.evaluate(() => __studioDebug.playing()), ['higurashi']);
    await library('rain-field','rain-field');
    await stop('higurashi').focus();
    await page.keyboard.press('Enter');
    assert.deepEqual(await page.evaluate(() => __studioDebug.playing()), []);
    assert(await page.locator('#liveSounds').isHidden());
    assert.equal(await page.evaluate(() => document.activeElement.id), 'savedOnly');
    await query.press('Escape');
    await saved.tap();
    assert.equal(await page.locator('.tile').count(), 2);
    await page.reload({waitUntil:'domcontentloaded'});
    await saved.tap();
    await page.waitForFunction(() => document.querySelectorAll('.tile').length === 2);
    await library('Tanna japonensis', 'higurashi');
    await tile('higurashi').locator('.soundStar').tap();
    assert.equal(await page.locator('#savedN').textContent(),'1');
    await query.press('Escape');
    await tile('rain-field').locator('.soundStar').tap();
    assert.equal(await page.locator('.tile').count(),0);
    assert.match(await page.locator('#soundResults').innerText(),/☆/);
    await saved.tap();
    await page.evaluate(() => __i18n.set('en'));
    await page.waitForFunction(() => document.querySelector('#soundQuery').placeholder.includes('Sound'));
    await library('higurashi', 'higurashi');
    await page.locator('#axlPreviewBtn').tap();
    await page.waitForSelector('#axlPreview');
    for (const [width,height] of [[320,680],[390,844],[768,1024],[844,390],[1280,810]]) {
      await page.setViewportSize({width,height});
      await page.waitForTimeout(280);
      const [excess, overlap, star] = await page.evaluate(() => {
        const rect = document.querySelector('#axlPreview').getBoundingClientRect();
        const player = Array.from(document.querySelectorAll('#dock, #miniPlay'))
          .find(e => e.getBoundingClientRect().height > 0);
        return [document.documentElement.scrollWidth - innerWidth,
          rect.bottom - player.getBoundingClientRect().top,
          document.querySelector('.soundStar').getBoundingClientRect().height];
      });
      assert(excess < 2 && overlap <= 0 && star >= 44, JSON.stringify({width,excess,overlap,star}));
    }
    await page.locator('#axlPreview button').last().click();
    await page.evaluate(() => localStorage.setItem('sae:favorites:1','invalid'));
    await page.reload({waitUntil:'domcontentloaded'});
    await query.waitFor();
    assert.equal(await page.locator('#savedN').textContent(),'0');
    assert.deepEqual(errors, []);
    console.log('PASS search, favorites, reload, playback continuity, language, preview clearance');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
