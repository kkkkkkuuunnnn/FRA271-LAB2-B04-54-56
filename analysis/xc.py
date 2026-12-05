import numpy as np
from PIL import Image
M='/home/claude/work/bl_friend/un/word/media/'
files={2000:('image4.png',1.0,4.240),5000:('PER_5000_BLU_1.png',0.5,1.810),10000:('PER_10000_BLU_1.png',0.2,0.960)}
bands={'A':((55,140),lambda r,g,b:(r>170)&(g>170)&(b<90)),
       'B':((195,290),lambda r,g,b:(r<90)&(g>150)&(b>150)),
       'C':((375,455),lambda r,g,b:(r>150)&(g<90)&(b>150))}
x0,x1=40,730
def env(a,y0,y1,cf):
    sub=a[y0:y1,x0:x1]; m=cf(sub[...,0],sub[...,1],sub[...,2])
    # 90th percentile height of colored pixels per column (robust to PWM lines)
    h=np.zeros(m.shape[1])
    for j in range(m.shape[1]):
        ys=np.where(m[:,j])[0]
        h[j]=(y1-y0-ys.min()) if len(ys) else 0
    # median filter 15px to reduce PWM chopping
    from scipy.ndimage import maximum_filter1d, median_filter
    return median_filter(maximum_filter1d(h,7),9)
import json; R={}
for rpm,(f,msdiv,Tcur) in files.items():
    a=np.asarray(Image.open(M+f).convert('RGB')).astype(int); pxms=50/msdiv
    E={ch:env(a,*yb,cf) for ch,(yb,cf) in bands.items()}
    def ac_period(s):
        s=s-s.mean(); n=len(s); c=np.correlate(s,s,'full')[n-1:]/np.arange(n,0,-1)
        lo=int(0.5*Tcur*pxms); hi=int(1.5*Tcur*pxms); hi=min(hi,n-50)
        return lo+np.argmax(c[lo:hi])
    P={ch:ac_period(E[ch]) for ch in E}
    Tpx=np.mean(list(P.values()))
    def lag(s1,s2):  # how much s2 lags s1 (px), in [0,T)
        s1=s1-s1.mean(); s2=s2-s2.mean(); best=None
        for L in range(0,int(Tpx)):
            v=np.dot(s1[:len(s1)-L],s2[L:])/(len(s1)-L)
            if best is None or v>best[0]: best=(v,L)
        return best[1]
    lAB=lag(E['A'],E['B']); lAC=lag(E['A'],E['C']); lBC=lag(E['B'],E['C'])
    r=dict(T_auto_ms={k:round(v/pxms,3) for k,v in P.items()},T_cursor=Tcur,
           AB_deg=round(lAB/Tpx*360,1),AC_deg=round(lAC/Tpx*360,1),BC_deg=round(lBC/Tpx*360,1),
           AB_ms=round(lAB/pxms,3),AC_ms=round(lAC/pxms,3))
    R[rpm]=r; print(rpm,r)
json.dump(R,open('/home/claude/work/blana/phase.json','w'),indent=1)

print('--- segments')
S={}
for rpm,(f,msdiv,Tcur) in files.items():
    a=np.asarray(Image.open(M+f).convert('RGB')).astype(int); pxms=50/msdiv
    seg=[]
    for ch,(yb,cf) in bands.items():
        e=env(a,*yb,cf); mx=np.percentile(e,98)
        hi=(e>0.85*mx).mean(); lo=(e<0.12*mx).mean(); mid=1-hi-lo
        seg.append((hi*360,lo*360,mid*360))
    s=np.array(seg); S[rpm]=dict(top=s[:,0].round(0).tolist(),low=s[:,1].round(0).tolist(),ramp=s[:,2].round(0).tolist())
    print(rpm,S[rpm])
json.dump(S,open('seg.json','w'))
