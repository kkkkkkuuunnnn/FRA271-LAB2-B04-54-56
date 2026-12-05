import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
n=np.array([2000,5000,10000]); T=np.array([4.240,1.810,0.960]); fe=1000/T; p=7
nc=60*fe/p; err=(nc-n)/n*100
print('fe',fe.round(1),'n',nc.round(0),'err',err.round(1))
k=np.polyfit(n,fe,1); k0=(n@fe)/(n@n); print('fit',k,'through0',k0, 'p_equiv',k0*60)
fig,ax=plt.subplots(1,2,figsize=(10,3.6),dpi=200)
x=np.linspace(0,11000,50)
ax[0].plot(x,p*x/60,'-',color='#888',lw=1.5,label='Theory $f_e = 7n/60$')
ax[0].plot(n,fe,'o',color='#1f5fa8',ms=7,label='Measured (scope cursor)')
for a,b in zip(n,fe): ax[0].annotate(f'{b:.1f} Hz',(a,b),textcoords='offset points',xytext=(-55,8),fontsize=8)
ax[0].set_xlabel('Recorded speed n (rpm)'); ax[0].set_ylabel('Electrical frequency $f_e$ (Hz)'); ax[0].legend(fontsize=8,frameon=False); ax[0].grid(alpha=.3)
ax[1].bar([f'{v:,}' for v in n],err,color=['#1f5fa8' if e>0 else '#c0504d' for e in err],width=.5)
for i,e in enumerate(err): ax[1].text(i,e+(0.4 if e>0 else -1.2),f'{e:+.1f}%',ha='center',fontsize=9)
ax[1].axhline(0,color='k',lw=.8); ax[1].set_xlabel('Recorded speed n (rpm)'); ax[1].set_ylabel('Speed error from $f_e$ (%)'); ax[1].grid(axis='y',alpha=.3); ax[1].set_ylim(-13,4)
for s in ['top','right']: ax[0].spines[s].set_visible(False); ax[1].spines[s].set_visible(False)
plt.tight_layout(); plt.savefig('bl_fe_speed.png')
