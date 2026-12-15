// Run against a local copy on port 8765. All test signals stay off the speakers.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME || undefined,
    args:['--autoplay-policy=no-user-gesture-required','--disable-webgl','--mute-audio']});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    const errors = [];
    page.on('pageerror',e => errors.push(e.message));
    const url = 'http://127.0.0.1:8765/';
    // Instrument just the test document. Use the shipping audio graph and actual recording.
    const html = fs.readFileSync(path.join(__dirname,'../index.html'),'utf8')
      .replace('function createOutputLimiter(c){',`
        window.testAudio={createOutputLimiter, level:()=>p.volume, bus:()=>master, ctx:()=>ctx, start,pause,touchSolo};
        function createOutputLimiter(c){`);
    await page.route('https://**/*',r=>r.abort());
    await page.route(url,r=>r.fulfill({contentType:'text/html; charset=utf-8',body:html}));
    await page.goto(url,{waitUntil:'domcontentloaded'});
    const measures = await page.evaluate(async () => {
      const out=[];
      for (const rate of [44100,48000,96000]) {
        const c=new OfflineAudioContext(2,rate*2,rate);
        const guard=testAudio.createOutputLimiter(c);
        guard.output.connect(c.destination);
        for(let i=0;i<3;i++){
          const b=c.createBuffer(2,2*rate,rate);
          for(let ch=0;ch<2;ch++){
            const x=b.getChannelData(ch);
            for(let n=0;n<x.length;n++){
              const t=n/rate;
              const amplitude=t<.4||t>1 ? (i===0?.1:0) : ch===0 ? 1 : .5;
              x[n]=amplitude*Math.sin(2*Math.PI*500*t);
            }
            x[0]=ch?8:-8;
            x[Math.round(rate*.85)]=ch?-32:32;
          }
          const source=c.createBufferSource();source.buffer=b;
          source.connect(guard.input);source.start();
        }
        const result=await c.startRendering();
        for(let ch=0;ch<2;ch++){
          const x=result.getChannelData(ch);
          function peak(a,b){
            let max=0;
            for(let n=Math.round(a*rate);n<Math.round(b*rate);n++)max=Math.max(max,Math.abs(x[n]));
            return max;
          }
          out.push({rate,ch,peak:peak(0,2),normal:peak(.33,.395),combined:peak(.64,.8),after:peak(1.89,2)});
        }
      }
      return out;
    });
    for(const r of measures) {
      console.log(r.rate,r.ch,'peak dBFS', (20*Math.log10(r.peak)).toFixed(3),'quiet / combined / recovered',
        ...[r.normal,r.combined,r.after].map(v=>v.toFixed(4)));
      assert.ok(r.peak<=10**(-3/20)+1e-6 && r.peak>.60);
      assert.ok(Math.abs(r.normal-.1)<.005 && Math.abs(r.after-.1)<.005);
      assert.ok(r.combined>.23);
    }
    const info=await page.evaluate(async()=>{
      const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
      await __studioDebug.start('higurashi');await wait(1300);
      const bus=testAudio.bus(),ctx=testAudio.ctx(), gain=()=>bus._output.gain.value;
      const first=gain();
      await __daw.sessFill(0,0,{t:'rec',id:'blackbird'});
      __daw.sessLaunch(0,0);
      await wait(250);
      const session=__daw.active()&&__daw.sess().running, during=gain();
      const data=Float32Array.from({length:ctx.sampleRate},(_,i)=>Math.sin(i*.2)*.8);
      const loop=await __looper.loadPCM(0,data,data,ctx.sampleRate);
      await wait(400);
      const after=gain();
      const fader=document.getElementById('param-volume');
      function volume(value){fader.value=value;fader.dispatchEvent(new Event('input'))}
      volume(0);await wait(350);
      const muted=Math.max(gain(),bus._sum.gain.value,__pedals.probe());
      __looper.clear(0);__daw.sessHalt();__studioDebug.stopAll();
      volume(73);
      const preview=await __previewDebug.play('blackbird');await wait(400);
      const time=__previewDebug.state().time;__previewDebug.stop();
      return {volume:testAudio.level(),first,during,after,session,loop,preview,time,muted};
    });
    console.log(info);
    assert.equal(info.volume,73);
    assert.ok(info.muted<.0001);
    assert.ok(info.session && info.loop && info.preview && info.time>0);
    for(const v of [info.first,info.during,info.after])assert.ok(Math.abs(v-.3524)<.001);
    const pause=await page.evaluate(async()=>{
      const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)), ctx=testAudio.ctx();
      const sub=document.getElementById('param-sub');
      sub.value=100;sub.dispatchEvent(new Event('input'));
      await testAudio.start();
      __daw.sessLaunch(0,0);await wait(500);
      await testAudio.pause();
      const session=__daw.sess().running&&ctx.state==='running';
      __daw.sessHalt();
      document.getElementById('touchLayer').checked=false;
      document.getElementById('touchVoice').value='harp';
      testAudio.touchSolo();
      const muted=testAudio.bus().gain.value===0;
      __pedals.add('utility');__pedals.setOn('utility',true);
      const preview=await __previewDebug.play('blackbird');
      let signal=0;
      for(let i=0;i<15;i++){await wait(125);signal=Math.max(signal,__pedals.probe())}
      __previewDebug.stop();__pedals.allOff();
      await wait(2400);
      return {session,muted,preview,signal,residual:__pedals.probe()};
    });
    console.log(pause);
    assert.ok(pause.session && pause.muted && pause.preview && pause.signal>.001);
    assert.ok(pause.residual<.001);
    assert.deepEqual(errors,[]);
    console.log('PASS output ceiling, recovery, session/loop gain, preview');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
