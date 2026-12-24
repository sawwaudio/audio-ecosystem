# 合成音の確かめ（12/23）：同じ高さの揺れ（±0.2 半音）では形が替わらない／2 半音ずつ上がると毎回替わる。高さの誤差（半音）も出す
# 合成音で確かめる：高さが 0.2 半音ずつ揺れるだけ（同じ音）→ 形は替わらない／2 半音ずつ上がる → 毎回替わる
import sys,runpy,numpy as np
sys.argv=['x','--app','/home/claude/sae-app/index.html','--out','/tmp/dg','--make','']
g=runpy.run_path('/home/claude/l52/tools/make_shapes2.py');SR,FPS=g['SR'],g['FPS']
def run(freqs,band=(800,4000)):
    sec=len(freqs)*0.5;t=np.arange(int(sec*SR))/SR;f=np.repeat(freqs,int(0.5*SR))[:len(t)];ph=2*np.pi*np.cumsum(f)/SR
    y=(0.3*np.sin(ph)+0.1*np.sin(2*ph)).astype(np.float32);y=np.stack([y,y],1);n=int(sec*FPS)
    f0,conf,rn=g['pitch_track'](y.mean(1),band,n);G=g['Salt'].__init__.__globals__;G['a'].sec=sec;G['CUR_BAND']=band
    S=g['Salt'](y,f0,conf,rn);ch=0
    for k in range(n):
        md,c=S.pick.update(float(f0[k]),rn[k]>0.22 and conf[k]>5,1/FPS);ch+=c
    err=np.median(np.abs(12*np.log2(f0[5:]/f[::SR//FPS][:n][5:])))
    return ch,round(float(err),3)
print('same note wobble (12 x 0.5s, ±0.2 st):',run(1900*2**(np.array([0,.2,-.2,.1,-.1,.2,0,-.2,.1,0,.2,-.1])/12)))
print('steps of 2 st (12 x 0.5s):',run(1000*2**(np.arange(12)*2/12)))
# 12/24：雑音だけ（川や風のような、低い方が強い雑音）では「鳴っている」コマがほぼ出ないこと
rng=np.random.default_rng(0);w=rng.standard_normal(SR*6);sp=np.fft.rfft(w);fr=np.fft.rfftfreq(len(w),1/SR);sp/=np.sqrt(np.maximum(fr,20));nz=np.fft.irfft(sp,len(w)).astype(np.float32);nz*=0.2/np.abs(nz).max()
f0,conf,rn=g['pitch_track'](nz,(800,4000),6*FPS);print('noise only: voiced frames',int(((rn>0.22)&(conf>5)).sum()),'of',6*FPS)
