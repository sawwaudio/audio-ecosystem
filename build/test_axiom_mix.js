// Run with the app served on 127.0.0.1:8765. Audio stays muted at the browser.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');

(async () => {
  const browser=await chromium.launch({executablePath:process.env.CHROME || undefined,
    args:['--autoplay-policy=no-user-gesture-required','--disable-webgl','--mute-audio']});
  try {
    const p=await browser.newPage({serviceWorkers:'block'});
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    await p.route('https://**/*',r=>r.abort());
    await p.goto('http://127.0.0.1:8765/',{waitUntil:'domcontentloaded'});
    const result=await p.evaluate(async()=>{
      const [sender,other]=await Promise.all([sawwAxiomLink.ensure(),sawwAxiomLink.ensure()]);
      // Audio can advance slower than wall time on a busy CI host. Include the
      // complete analyser window after each fader ramp before checking silence.
      async function wait(ms){
        const until=sender.ctx.currentTime+ms/1000;
        const deadline=performance.now()+15000;
        while(sender.ctx.currentTime<until){
          if(performance.now()>deadline)throw Error('Audio clock did not advance');
          await new Promise(r=>setTimeout(r,25));
        }
      }
      const source=sender.sources.find(s=>s.id===0xffff);
      const tap=sender.ctx.createAnalyser();
      tap.fftSize=8192;
      source.node.connect(tap);
      const data=new Float32Array(tap.fftSize);
      function levels(){
        tap.getFloatTimeDomainData(data);
        return [Math.sqrt(data.reduce((n,x)=>n+x*x,0)/data.length),__pedals.probe()];
      }
      async function measure(){
        let out=[0,0];
        for(let i=0;i<8;i++){
          await wait(100);
          out=levels().map((v,n)=>Math.max(out[n],v));
        }
        return out;
      }
      const fader=document.getElementById('param-volume');
      function volume(value){fader.value=value;fader.dispatchEvent(new Event('input'))}
      const silence=await measure();
      const tone=Float32Array.from({length:48000},(_,i)=>Math.sin(i*Math.PI*2*110/48000)*.4);
      await __looper.loadPCM(0,tone,tone,48000);
      const loop=await measure(),loopActive=sender.core.getMetadata().playing;
      volume(0);
      await wait(450);
      const mutedLoop=await measure();
      __looper.clear(0);volume(73);
      await __daw.sessFill(0,0,{t:'rec',id:'blackbird'});
      __daw.sessLaunch(0,0);
      const session=await measure(),sessionActive=sender.core.getMetadata().playing;
      __daw.sessHalt();
      await __studioDebug.start('higurashi');
      const live=await measure();
      volume(0);
      await wait(450);
      const mutedLive=await measure();
      __studioDebug.stopAll();
      return {loopActive,sessionActive,same:sender===other,mutedSink:sender.sink.gain.value===0,position:source.position,
        silence,loop,mutedLoop,session,live,mutedLive};
    });
    console.log('AXIOM tap and SAE output (RMS)',result);
    assert.ok(result.loopActive && result.sessionActive);
    assert.equal(result.same,true);
    assert.equal(result.mutedSink,true);
    for(const key of ['silence','mutedLoop','mutedLive'])assert.ok(result[key].every(v=>v<.0001),key);
    for(const key of ['loop','session','live']) {
      const [tap,output]=result[key];
      assert.ok(tap>.001&&output>.001&&Math.abs(tap-output)<.002,key);
    }
    assert.deepEqual(errors,[]);
    console.log('PASS AXIOM master receives isolated DAWW, loop and SAE, including master mute');
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
