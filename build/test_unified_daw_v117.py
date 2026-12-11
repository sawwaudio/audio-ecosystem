# v1.17 saww DAWW と SAE の DAW の統合：入口・正確な読み込み・測った変換・受け取り箱（検証）・書き出しの音量と出どころ
# python3 -m http.server 8765 をリポジトリ直下で別に立てておく
import json,os,sys,struct,math
from playwright.sync_api import sync_playwright
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R={};fail=False
def ok(k,c,i=''):
  global fail;R[k]='PASS' if c else f'FAIL {i}';fail|=not c
def chunks(b):
  o=12;out={}
  while o+8<=len(b):
    cid=b[o:o+4].decode('latin1');n=struct.unpack('<I',b[o+4:o+8])[0];out[cid]=b[o+8:o+8+n];o+=8+n+(n&1)
  return out
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required']);cx=b.new_context(accept_downloads=True);pg=cx.new_page();errs=[]
  pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
  pg.goto('http://127.0.0.1:8765/index.html');pg.evaluate("()=>{try{localStorage.removeItem('saww.daw.last');indexedDB.deleteDatabase('saww-daw');indexedDB.deleteDatabase('saww-materials')}catch(e){}}")
  # 1 入口
  pg.goto('http://127.0.0.1:8765/daww/');pg.wait_for_url('**/?open=daw*',timeout=10000)
  pg.wait_for_function("document.documentElement.classList.contains('dawOpen')",timeout=15000)
  ok('/daww/ opens the one DAW full screen',True)
  pg.evaluate("()=>{window.exportGate=async()=>true}")  # 課金の判定は test_export_gate_v074.js の担当
  rate=pg.evaluate("async()=>{const c=new AudioContext();const r=c.sampleRate;await c.close();return r}")
  other=48000 if rate!=48000 else 44100
  # 2 読み込み：違うレート → 測った変換・記録 / 同じレート 24-bit → 1サンプルも変えない
  res=pg.evaluate("""async([rate,other])=>{await new Promise(r=>{const s=document.createElement('script');s.src='daww/sdk/saww-core.js';s.onload=r;document.head.appendChild(s)});const C=window.sawwCore;
    const mk=(sr,f,n,fmt)=>{const x=new Float64Array(n);for(let i=0;i<n;i++)x[i]=0.5*Math.sin(2*Math.PI*f*i/sr);return new File([C.makeWav([x,x],sr,fmt)],'tone'+sr+'.wav')};
    const dt=new DataTransfer();dt.items.add(mk(other,1000,other,{format:'float',bits:32}));dt.items.add(mk(rate,997,rate,{format:'pcm',bits:24}));
    const inp=document.querySelector('.dawImport input');inp.files=dt.files;inp.dispatchEvent(new Event('change'));
    for(let i=0;i<150&&!(document.querySelector('.dawTabs [data-tab="mine"][aria-selected="true"]')&&document.querySelectorAll('#dawList .dawItem').length>=2);i++)await new Promise(r=>setTimeout(r,200));
    const items=[...document.querySelectorAll('#dawList .dawItem')].map(b=>b.textContent);
    const db=await new Promise(r=>{const q=indexedDB.open('saww-daw');q.onsuccess=()=>r(q.result)});const all=await new Promise(r=>{const out=[];const c=db.transaction('audio').objectStore('audio').openCursor();c.onsuccess=()=>{const k=c.result;if(k){out.push(k.value);k.continue()}else r(out)}});
    const conv=all.find(v=>v.prov&&v.prov.converted),exact=all.find(v=>v.prov&&!v.prov.converted);if(!conv||!exact)return {debug:all.map(v=>({sr:v.sr,name:v.name,prov:v.prov})),items,status:document.body.innerText.slice(-300)};
    // 変換：1 kHz の当てはめ
    const y=conv.ch[0],sr=conv.sr;let ss=0,cc=0,sc=0,ys=0,yc=0;for(let i=4000;i<y.length-4000;i++){const s=Math.sin(2*Math.PI*1000*i/sr),c=Math.cos(2*Math.PI*1000*i/sr);ss+=s*s;cc+=c*c;sc+=s*c;ys+=y[i]*s;yc+=y[i]*c}
    const det=ss*cc-sc*sc,A=(ys*cc-yc*sc)/det,B=(yc*ss-ys*sc)/det;let e=0,pw=0;for(let i=4000;i<y.length-4000;i++){const m=A*Math.sin(2*Math.PI*1000*i/sr)+B*Math.cos(2*Math.PI*1000*i/sr);e+=(y[i]-m)**2;pw+=m*m}
    // 無変換：24-bit の値そのもの
    const src=mk(rate,997,rate,{format:'pcm',bits:24});const meta=await C.inspectWav(src);let maxd=0;for await(const f of C.readFrames(src,meta))for(let i=0;i<f.n;i++)maxd=Math.max(maxd,Math.abs(Math.fround(f.channels[0][i])-exact.ch[0][f.start+i]));
    return {items,convSr:conv.sr,convFrom:conv.prov.converted.from,thdn:10*Math.log10(e/pw),gainDb:20*Math.log10(Math.hypot(A,B)/0.5),exactSr:exact.sr,maxd,status:document.getElementById('dawStatus')?document.getElementById('dawStatus').textContent:''}}""",[rate,other])
  if 'debug' in res: print(json.dumps(res,ensure_ascii=False)[:1500]); sys.exit(2)
  ok('other-rate WAV converted to the listening rate and recorded',res['convSr']==rate and res['convFrom']==other and any('kHz' in t for t in res['items']),json.dumps(res,ensure_ascii=False)[:400])
  ok('conversion clean (THD+N < −130 dB, gain ±0.0001 dB)',res['thdn']<-130 and abs(res['gainDb'])<1e-4,f"{res['thdn']:.1f} dB {res['gainDb']:.2e}")
  ok('same-rate 24-bit WAV is bit-exact (no browser decode)',res['exactSr']==rate and res['maxd']==0 and any('無変換' in t or 'bit-exact' in t for t in res['items']),res['maxd'])
  # 3 受け取り箱：検証済みと改ざん
  inb=pg.evaluate("""async(rate)=>{await new Promise(r=>{const s=document.createElement('script');s.src='daww/sdk/saww-handoff.js';s.onload=r;document.head.appendChild(s)});const C=window.sawwCore,H=window.sawwHandoff;
    const n=rate*2,x=new Float64Array(n);for(let i=0;i<n;i++)x[i]=0.4*Math.sin(2*Math.PI*440*i/rate);const wav=new Blob([C.makeWav([x,x],rate,{format:'float',bits:32})]);
    const man={schema:'saww.material/1',id:'ssa-test',from:{app:'SSA'},sources:[{id:'ssa:rec:1',title:'Field test',author:'Tester',license:'CC BY 4.0',url:'https://example.org/1'}],processing:[{op:'slice'}],music:{bpm:120}};
    await H.sendToDaww(wav,man,'field.wav');
    const bad=await H.packMaterial(wav,Object.assign({},man,{id:'ssa-bad'}));const u=new Uint8Array(await bad.arrayBuffer());u[u.length-5]^=1;await H.putMaterial(new Blob([u]),{name:'tampered.wav',from:'SSA'});
    document.querySelector('.dawTabs [data-tab="in"]').click();
    for(let i=0;i<100;i++){const t=document.getElementById('dawList').textContent;if(/検証済み|verified/.test(t)&&/検証失敗|failed/.test(t))break;await new Promise(r=>setTimeout(r,200))}
    const items=[...document.querySelectorAll('#dawList .dawItem')].map(b=>({t:b.textContent,dis:b.disabled}));
    const list=await C.listMaterials(),good=list.find(m=>m.name==='field.wav');const cid=await __daw.add({t:'in',id:good.id},1,0);
    return {items,clips:__daw.state().clips.length,cid}}""",rate)
  good=[i for i in inb['items'] if 'field' in i['t']];bad=[i for i in inb['items'] if 'tampered' in i['t']]
  ok('inbox: verified material usable, tampered one refused',good and ('検証済み' in good[0]['t'] or 'verified' in good[0]['t']) and not good[0]['dis'] and bad and bad[0]['dis'],json.dumps(inb,ensure_ascii=False)[:400])
  ok('material placed on the timeline',bool(inb['cid']))
  # 4 書き出し：音量の表示と出どころ（sawm）
  with pg.expect_download(timeout=60000) as d: pg.click('#dawExport')
  wavb=open(d.value.path(),'rb').read();ch=chunks(wavb)
  man=json.loads(ch['sawm'].decode()) if 'sawm' in ch else {}
  pg.wait_for_function("/LUFS|書き出しました|Exported/.test(document.getElementById('dawStatus').textContent)",timeout=20000);st=pg.evaluate("()=>document.getElementById('dawStatus').textContent")
  ok('export shows BS.1770 loudness and true peak',' LUFS · TP ' in st,st)
  ok('export carries provenance (sawm, DAWW, inherits material rights)',man.get('from',{}).get('app')=='DAWW' and any(s.get('id')=='ssa:rec:1' for s in man.get('sources',[])) and man.get('processing',[{}])[0].get('op')=='mix',json.dumps(man,ensure_ascii=False)[:300])
  ok('no errors',not errs,errs[:3]);b.close()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
