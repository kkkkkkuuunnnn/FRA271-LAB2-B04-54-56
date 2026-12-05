import json, numpy as np, scipy.io as sio, glob, os
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'figure.dpi':200,'font.size':8,'axes.grid':True,'grid.alpha':.3})
r=json.load(open('out/dc_results.json')); Ke=0.0468; Vs=12.0
d=np.array(r['E4_sweep']['duty']); w=np.abs(np.array(r['E4_sweep']['w_mean'])); wsd=np.array(r['E4_sweep']['w_sd'])
m=(np.abs(d)>0)&(w>1)
eta=Ke*w[m]/(np.abs(d[m])/100*Vs)*100; esd=Ke*wsd[m]/(np.abs(d[m])/100*Vs)*100
F=[1000,5000,10000,15000,20000]; ef=[];efs=[]
for f in F:
    ww=np.array(r['E5'][str(f)]['w_mean']); e=Ke*ww/(0.5*Vs)*100; ef.append(e.mean()); efs.append(e.std(ddof=1))
fig,ax=plt.subplots(1,2,figsize=(10,3.0))
ax[0].errorbar(d[m],eta,yerr=esd,fmt='o-',ms=3,capsize=2); ax[0].set_xlabel('Signed duty (%)'); ax[0].set_ylabel('η_em = K_e·ω / (D·V_s)  (%)'); ax[0].set_title('(a) Model-based efficiency vs duty (f_PWM = 20 kHz)'); ax[0].set_ylim(0,105)
ax[1].errorbar(np.array(F)/1000,ef,yerr=efs,fmt='s-',ms=4,capsize=3,color='C2'); ax[1].set_xlabel('PWM frequency (kHz)'); ax[1].set_ylabel('η_em (%)'); ax[1].set_title('(b) η_em vs PWM frequency (D = 50%)'); ax[1].set_ylim(70,90)
fig.tight_layout(); fig.savefig('out/dc_E3_eta.png')
print('duty',d[m].tolist()); print('eta',np.round(eta,1).tolist()); print('f',F,'eta',np.round(ef,1).tolist(),np.round(efs,1).tolist())
