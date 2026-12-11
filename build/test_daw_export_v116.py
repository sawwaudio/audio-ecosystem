# v1.16 DAW 書き出しの音質テスト（Python Playwright）。python3 build/test_daw_export_v116.py
# 確認：書き出しに画面に出ない処理が入らないこと＝トラックの音量を正確に半分にすると、書き出しもちょうど半分（−6.02 dB）になり、
# 差はディザーの量だけ。書き出しのサンプルレートはいま聴いているレートと同じ。24-bit。エラー0。
import subprocess, time, os, sys, json, math, struct
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
srv=subprocess.Popen(['python3','-m','http.server','8765','--bind','127.0.0.1','-d',ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1);R={};fail=[]
def ok(k,c,info=''):
  R[k]=('PASS' if c else 'FAIL')+(' '+str(info) if info else '')
  if not c: fail.append(k)
def pcm24(buf):
  assert buf[:4]==b'RIFF'; bits=struct.unpack_from('<H',buf,34)[0]; sr=struct.unpack_from('<I',buf,24)[0]; ch=struct.unpack_from('<H',buf,22)[0]
  p=12
  while p<len(buf):
    cid=buf[p:p+4]; n=struct.unpack_from('<I',buf,p+4)[0]
    if cid==b'data': data=buf[p+8:p+8+n]; break
    p+=8+n+(n&1)
  x=[int.from_bytes(data[i:i+3],'little',signed=True)/8388608 for i in range(0,len(data),3)]
  return bits,sr,ch,x
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--autoplay-policy=no-user-gesture-required'])
    cx=b.new_context(viewport={'width':1280,'height':800},accept_downloads=True);pg=cx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto('http://127.0.0.1:8765/index.html');pg.evaluate("()=>{try{localStorage.removeItem('saww.daw.last');indexedDB.deleteDatabase('saww-daw')}catch(e){}}");pg.reload();pg.wait_for_timeout(900)
    pg.click('#play');pg.wait_for_timeout(800)
    # 課金の判定は test_export_gate_v074.js が受け持つ。ここでは書き出された音そのものだけを確かめるため、判定を通す
    pg.evaluate("()=>{window.exportGate=async()=>true}");pg.evaluate("()=>document.getElementById('dawOpen').click()");pg.wait_for_timeout(600)
    pg.evaluate("""async()=>{const rec=JSON.parse(document.getElementById('ae-recordings').textContent);const r=rec.find(x=>x.id)||rec[0];await __daw.add({t:'rec',id:r.id},0,0);const P=__daw.state();const c=P.clips[0];c.len=Math.min(c.len,4);}""")
    def export(vol):
      pg.evaluate(f"()=>{{__daw.state().tracks[0].vol={vol}}}")
      with pg.expect_download(timeout=60000) as d: pg.click('#dawExport')
      return open(d.value.path(),'rb').read()
    v1=1.3; v2=v1/math.sqrt(2)  # gain = vol²·1.25 → exactly half. v1 は山が −1 dBFS 付近まで来る大きさ（隠れたコンプが働く領域を必ず通る）
    a=export(v1); pg.wait_for_timeout(1200); bb=export(v2)
    ctx_rate=pg.evaluate('async()=>{const c=new AudioContext();const r=c.sampleRate;await c.close();return r}')  # この機械で聴いているレート
    ba,sa,ca,xa=pcm24(a); bb_,sb,cb,xb=pcm24(bb)
    ok('24-bit',ba==24 and bb_==24,(ba,bb_))
    ok('rate = listening rate',sa==sb and sa==ctx_rate,(sa,ctx_rate))
    saa=sum(x*x for x in xa); sab=sum(x*y for x,y in zip(xa,xb)); g=sab/saa if saa else 0
    res=sum((y-g*x)**2 for x,y in zip(xa,xb))/max(1,len(xa)); rms=math.sqrt(saa/max(1,len(xa)))
    gdb=20*math.log10(g) if g>0 else -999; tr=10*math.log10(rms*rms/res) if res>0 else 999
    peak=max(abs(x) for x in xa)
    ok('half volume → exactly −6.02 dB (no hidden compressor)',abs(gdb+6.0206)<0.0005,f'{gdb:.4f} dB')
    ok('difference is only dither (>100 dB below signal; old hidden compressor ≈78 dB)',tr>100,f'{tr:.1f} dB')
    ok('signal present',peak>0.001,f'peak {20*math.log10(peak):.1f} dBFS')
    errs=[e for e in errs if 'Failed to load resource' not in e]  # 外部ホストに届かない検証環境の分は除く
    ok('no errors',not errs,errs[:3])
    b.close()
finally: srv.terminate()
print(json.dumps(R,indent=1,ensure_ascii=False));sys.exit(1 if fail else 0)
