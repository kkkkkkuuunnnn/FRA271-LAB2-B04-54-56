import numpy as np, sys
from PIL import Image
M='/home/claude/work/bl_friend/un/word/media/'
files={2000:('image4.png',1.0),5000:('PER_5000_BLU_1.png',0.5),10000:('PER_10000_BLU_1.png',0.2)}
bands={'A':((60,135),lambda r,g,b:(r>170)&(g>170)&(b<90)),
       'B':((195,280),lambda r,g,b:(r<90)&(g>150)&(b>150)),
       'C':((375,445),lambda r,g,b:(r>150)&(g<90)&(b>150))}
x0,x1=40,730
out={}
for rpm,(f,msdiv) in files.items():
    a=np.asarray(Image.open(M+f).convert('RGB')).astype(int)
    pxms=50/msdiv
    res={}
    for ch,((y0,y1),cf) in bands.items():
        sub=a[y0:y1,x0:x1]; m=cf(sub[...,0],sub[...,1],sub[...,2])
        cnt=m.sum(0)
        # high state = column has colored pixels in top part (flat top) -> use count of pixels in upper 40% of band
        top=m[:int((y1-y0)*0.35)].sum(0)>0
        # smooth: fill small gaps (PWM chopping) with closing over 6px
        k=8; t=np.convolve(top.astype(int),np.ones(k),'same')>0
        e=np.where(np.diff(t.astype(int))==1)[0]+x0
        fe=np.where(np.diff(t.astype(int))==-1)[0]+x0
        res[ch]=(e,fe)
    out[rpm]=(res,pxms)
    print(rpm,'px/ms',pxms)
    for ch,(e,fe) in res.items(): print(' ',ch,'rise',list(e),'fall',list(fe))
