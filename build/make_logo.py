# v1.01 アプリのロゴ「鳴らす鳥」を作る（2026-12-03 オーナー「Gめっちゃ良い / ロゴ作る」）。出力は build/logo_out/。assets/app と desktop/build へは手で写す（icon.ico は 48px 以下を icon-small から作る）。
import sys;sys.argv=['x']
from logo_geometry import mark,PHI
import subprocess,os
FIN=dict(s=262,rc=44,rt=20,sw=24,eye_r=20,eye_t=(1/PHI,1/PHI**2),gap=.9)
SMALL=dict(s=270,rc=46,rt=22,sw=34,eye_r=26,eye_t=(1/PHI,1/PHI**2),gap=.8)
BG='#13201a';GOLD='#e8c37a';CREAM='#f4efe3';DEEP='#1d3a2c'
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'logo_out');os.makedirs(OUT,exist_ok=True)
def svg(kw,bg=None,fg=GOLD,rx=112,scale=1.0,full=False):
    b,_=mark(**kw);b=b.replace('var(--bg,#13201a)',bg or BG).replace('currentColor',fg)
    rect='' if bg is None else (f'<rect width="512" height="512" fill="{bg}"/>' if full else f'<rect width="512" height="512" rx="{rx}" fill="{bg}"/>')
    g=f'<g transform="translate(256 256) scale({scale}) translate(-256 -256)">{b}</g>' if scale!=1 else b
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">{rect}{g}</svg>'
W=lambda name,txt:open(os.path.join(OUT,name),'w').write(txt)
# マスター（色は currentColor・目は背景色で抜く）
b,_=mark(**FIN);W('saww-mark.svg',f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" fill="currentColor">{b.replace("fill=\"currentColor\"","")}</svg>')
W('icon-dark.svg',svg(FIN,BG,GOLD));W('icon-light.svg',svg(FIN,CREAM,DEEP));W('icon-small.svg',svg(SMALL,BG,GOLD))
W('icon-full.svg',svg(FIN,BG,GOLD,full=True))           # iOS（角は OS が丸める）・maskable
W('icon-mono-white.svg',svg(FIN,'#000000','#ffffff'))
# Mac：824 の角丸の本体を 1024 の中央に
b,_=mark(**FIN);b=b.replace('var(--bg,#13201a)',BG).replace('currentColor',GOLD)
W('icon-mac.svg',f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><rect x="100" y="100" width="824" height="824" rx="185" fill="{BG}"/><g transform="translate(100 100) scale({824/512})">{b}</g></svg>')
def png(src,w,dst):subprocess.run(['rsvg-convert','-w',str(w),'-h',str(w),os.path.join(OUT,src),'-o',os.path.join(OUT,dst)],check=True)
png('icon-dark.svg',192,'icon-192.png');png('icon-dark.svg',512,'icon-512.png')
png('icon-full.svg',192,'maskable-192.png');png('icon-full.svg',512,'maskable-512.png')
png('icon-mac.svg',1024,'icon-1024.png');png('icon-full.svg',180,'apple-touch-180.png')
png('icon-small.svg',32,'favicon-32.png');png('icon-small.svg',16,'favicon-16.png');png('icon-small.svg',48,'favicon-48.png')
for w in (256,):png('icon-dark.svg',w,'win-256.png')
from PIL import Image
big=Image.open(os.path.join(OUT,'win-256.png'));big.save(os.path.join(OUT,'icon.ico'),sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
print('ok')
