# v1.01 ロゴ「鳴らす鳥」の作図：正三角形の頭（後ろの角 rc・くちばし rt）、目は幅 1/φ・高さ 1/φ² の位置、声の弧はくちばしの頂点を中心に半径 r と r×φ、±30°（辺の延長）の間。
import math,sys
PHI=(1+5**.5)/2;C=256;S3=math.sqrt(3)
def mark(s=270,rc=34,rt=None,a1=None,sw=22,eye_r=18,eye_t=(1/PHI**2,1/PHI**2),dx=0,gap=1.15):
    rt=rc if rt is None else rt
    a1=a1 or rt+sw*gap+sw/2
    # 正三角形（右向き）。頂点 T（くちばし）・U（上）・D（下）
    a2=a1*PHI
    tw=s*S3/2;total=tw+a2+sw/2;left=C-total/2+dx;xt=left+tw
    T=(xt,C);U=(left,C-s/2);D=(left,C+s/2)
    V=[T,D,U]  # 時計回り（SVG の y 下向きで）
    pts=[]
    path=''
    for i,v in enumerate(V):
        p=V[i-1];n=V[(i+1)%3]
        r_=rt if i==0 else rc;d=r_/math.tan(math.radians(30))
        def toward(a,b,dist):L=math.dist(a,b);return (a[0]+(b[0]-a[0])*dist/L,a[1]+(b[1]-a[1])*dist/L)
        p1=toward(v,p,d);p2=toward(v,n,d)
        path+=('M' if i==0 else 'L')+f'{p1[0]:.2f},{p1[1]:.2f} A{r_},{r_} 0 0 1 {p2[0]:.2f},{p2[1]:.2f} '
    path+='Z'
    # 目：三角形の上辺側。左端から幅の 1/φ、上端から高さの 1/φ² … を試す
    ex=left+tw*(1-eye_t[0]);ey=C-s/2*(1-0)+s*eye_t[1]*1.0
    # 声の弧：くちばしの頂点 T を中心に、辺の延長（±30°）の内側だけ
    arcs=''
    for r in (a1,a2):
        x1=xt+r*math.cos(math.radians(-30));y1=C+r*math.sin(math.radians(-30))
        x2=xt+r*math.cos(math.radians(30));y2=C+r*math.sin(math.radians(30))
        arcs+=f'<path d="M{x1:.2f},{y1:.2f} A{r:.2f},{r:.2f} 0 0 1 {x2:.2f},{y2:.2f}" fill="none" stroke="currentColor" stroke-width="{sw}" stroke-linecap="round"/>'
    body=f'<path d="{path}" fill="currentColor"/><circle cx="{ex:.2f}" cy="{ey:.2f}" r="{eye_r}" fill="var(--bg,#13201a)"/>'
    return body+arcs,dict(T=T,U=U,D=D,ex=ex,ey=ey,left=left,tw=tw,a2=a2)
if __name__=='__main__':
    V=[dict(s=262,rc=40,rt=14,sw=22,eye_r=19,eye_t=(1/PHI,1/PHI**2),gap=.95),dict(s=262,rc=44,rt=20,sw=24,eye_r=20,eye_t=(1/PHI,1/PHI**2),gap=.9),dict(s=256,rc=48,rt=10,sw=22,eye_r=18,eye_t=(1/PHI,1/PHI**2),gap=1.0),dict(s=262,rc=40,rt=14,sw=22,eye_r=19,eye_t=(1/PHI,1/PHI**2),gap=.95,a1=None)]
    for i,kw in enumerate(V):
        b,_=mark(**kw)
        for nm,bg,fg in [('d','#13201a','#e8c37a'),('l','#f4efe3','#1d3a2c')]:
            open(f'g{i}_{nm}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="112" fill="{bg}"/>{b.replace("var(--bg,#13201a)",bg).replace("currentColor",fg)}</svg>')
