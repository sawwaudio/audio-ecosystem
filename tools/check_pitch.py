# 録音のスペクトログラムに、形を決めている高さ（緑）と pYIN（水色）を重ねた画像を /tmp/dg に出す（12/23）。pip install librosa が要る
import sys,runpy,numpy as np,os,librosa,cv2
sys.argv=['x','--app','/home/claude/sae-app/index.html','--out','/tmp/dg','--make','']
g=runpy.run_path('/home/claude/l52/tools/make_shapes2.py')
SR,FPS=g['SR'],g['FPS'];os.makedirs('/tmp/dg',exist_ok=True)
rids=os.environ['RIDS'].split(',') if os.environ.get('RIDS') else ['hototogisu','nightingale-vendee','humpback','wolf','song-thrush','higurashi']
for rid in rids:
    if rid not in g['SP']: print('skip',rid);continue
    nj,ne,pj,pe,band=g['SP'][rid];x2=g['decode'](g['src'](rid));st=g['pick_start'](x2,band,g['a'].sec);y=g['loopcut'](x2,st,g['a'].sec);m=y.mean(1);n=int(g['a'].sec*FPS)
    f0,conf,rn=g['pitch_track'](m,band,n)
    # pYIN
    hop=SR//FPS;fp,vf,vp=librosa.pyin(m,fmin=max(60,band[0]*0.8),fmax=min(SR/2-1,band[1]*1.1),sr=SR,frame_length=4096,hop_length=hop,center=True)
    fp=fp[:n];vp=vp[:n]
    # spectrogram image
    S=np.abs(librosa.stft(m,n_fft=4096,hop_length=hop))[:, :n];fq=librosa.fft_frequencies(sr=SR,n_fft=4096)
    lo,hi=max(50,band[0]*0.5),min(SR/2,band[1]*2.2);H=400;W=n
    ys=np.geomspace(lo,hi,H)[::-1];idx=np.searchsorted(fq,ys).clip(0,len(fq)-1);img=20*np.log10(S[idx]+1e-6);img=np.clip((img-img.max()+70)/70,0,1);img=(img*255).astype(np.uint8);img=cv2.applyColorMap(img,cv2.COLORMAP_MAGMA)
    def yof(hz):return int(np.clip(H-1-(np.log(hz/lo)/np.log(hi/lo))*(H-1),0,H-1))
    vo=(rn>0.22)&(conf>5)
    for f in range(n):
        if vo[f] and f0[f]>0:cv2.circle(img,(f,yof(f0[f])),1,(0,255,0),-1)   # 今の検出＝緑
        if not np.isnan(fp[f]) and vp[f]>0.3:cv2.circle(img,(f,yof(fp[f])),1,(255,255,0),-1)  # pYIN＝水色
    img=cv2.resize(img,(W*2,H),interpolation=cv2.INTER_NEAREST);cv2.putText(img,f'{rid} green=current cyan=pYIN  {lo:.0f}-{hi:.0f}Hz',(6,16),0,.45,(255,255,255),1)
    cv2.imwrite(f'/tmp/dg/sp_{rid}.png',img)
    both=vo&~np.isnan(fp)&(vp>0.3);d=np.abs(12*np.log2(f0[both]/fp[both])) if both.any() else np.array([0])
    print(rid,'conf_pct',np.round(np.percentile(conf,[10,50,90]),1),'loud_conf',np.round(np.percentile(conf[rn>0.3],[10,50]),1) if (rn>0.3).any() else '-', 'cur_voiced',int(vo.sum()),'pyin_voiced',int((vp>0.3).sum()),'agree<1st',round(float((d<1).mean()),2),'octave_err',round(float((np.abs(d-12)<1).mean()),2),flush=True)
