import scipy.io as sio, numpy as np, glob, os, sys, json
from scipy import signal
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D=sys.argv[1]; OUT=sys.argv[2]; os.makedirs(OUT,exist_ok=True)
plt.rcParams.update({'figure.dpi':200,'font.size':8,'axes.grid':True,'grid.alpha':.3})
def L(pat):
    fs=sorted(glob.glob(os.path.join(D,pat))); return [sio.loadmat(f,squeeze_me=True) for f in fs]
Ts=1e-3; res={}
# ---------- E1 offset
E1=L('E1_offset_r*.mat'); off=[R['iraw'][(R['t']>1)&(R['t']<11)] for R in E1]
res['offset_adc']=[float(np.mean(o)) for o in off]; res['offset_sd']=[float(np.std(o)) for o in off]
# ---------- E5 FFT / filter
F=[1000,5000,10000,15000,20000]; C=dict(zip(F,['#1f77b4','#ff7f0e','#2ca02c','#d62728','#9467bd']))
fc=10.0; a=np.exp(-2*np.pi*fc*Ts); b1,a1=[1-a],[1,-a]          # = Speed LPF ใน Simulink
b2,a2=signal.butter(2,fc,fs=1/Ts)                               # Butterworth อันดับ 2
E5={}
for f in F:
    for R in L(f'E5_r*_f{f}_*.mat'):
        E5.setdefault(f,[]).append(R)
fig,ax=plt.subplots(1,3,figsize=(10,3.0))
peaks={}; stats={}
for f in F:
    S=[];P=[];W=[]
    for R in E5.get(f,[]):
        t=R['t']; w=R['w']; k=(t>2.5)&(t<12.5); x=w[k]-w[k].mean()
        X=np.abs(np.fft.rfft(x*np.hanning(len(x))))*2/np.sum(np.hanning(len(x))); fr=np.fft.rfftfreq(len(x),Ts)
        m=fr>2; j=np.argsort(X[m])[::-1][:3]; P.append(list(zip(fr[m][j].round(1),X[m][j].round(3))))
        y1=signal.lfilter(b1,a1,w); y2=signal.lfilter(b2,a2,w)
        S.append((w[k].std(),y1[k].std(),y2[k].std(),R['wlpf'][k].std(),abs(w[k].mean())))
        W.append((fr,X))
    peaks[f]=P; stats[f]=np.array(S)
    fr,X=W[0]; ax[0].semilogy(fr,X+1e-4,color=C[f],lw=.6,label=f'{f//1000} kHz')
ax[0].set_xlim(0,500); ax[0].set_xlabel('Frequency (Hz)'); ax[0].set_ylabel('|Ω(f)| (rad/s)'); ax[0].set_title('(a) Spectrum of speed, D = 50%'); ax[0].legend(fontsize=6)
R=E5[F[-1]][0]; t=R['t']; w=np.abs(R['w'])
y1=np.abs(signal.lfilter(b1,a1,R['w'])); y2=np.abs(signal.lfilter(b2,a2,R['w']))
ax[1].plot(t,w,lw=.4,color='0.6',label='raw'); ax[1].plot(t,y1,lw=1,label='1st-order 10 Hz'); ax[1].plot(t,y2,lw=1,label='Butterworth 2nd 10 Hz')
ax[1].set_xlim(0,3); ax[1].set_xlabel('t (s)'); ax[1].set_ylabel('|ω| (rad/s)'); ax[1].set_title(f'(b) Step 0→50% at {F[-1]//1000} kHz'); ax[1].legend(fontsize=6)
fq=np.logspace(-1,np.log10(500),400)
for (bb,aa,l) in [(b1,a1,'1st-order'),(b2,a2,'Butterworth 2nd')]:
    _,h=signal.freqz(bb,aa,worN=fq,fs=1/Ts); ax[2].semilogx(fq,20*np.log10(abs(h)),label=l+' |H|')
ax2=ax[2].twinx()
for (bb,aa,l,s) in [(b1,a1,'1st',':'),(b2,a2,'2nd','--')]:
    _,h=signal.freqz(bb,aa,worN=fq,fs=1/Ts); ax2.semilogx(fq,np.degrees(np.unwrap(np.angle(h))),s,color='k',lw=.8,label=l+' phase')
ax2.set_ylabel('Phase (deg)'); ax[2].set_ylim(-60,5); ax2.set_ylim(-190,5); ax[2].axvline(fc,color='r',lw=.6); ax[2].set_xlabel('Frequency (Hz)'); ax[2].set_ylabel('Magnitude (dB)'); ax[2].set_title('(c) Bode, f_c = 10 Hz'); ax[2].legend(fontsize=6,loc='lower left'); ax2.legend(fontsize=6,loc='center left'); ax2.grid(False)
fig.tight_layout(); fig.savefig(os.path.join(OUT,'dc_E5_fft_filter.png'))

# rise time 10-90% of |w| after step at 0.5 s
def rise(t,y,t0=0.5,t1=8):
    k=(t>=t0)&(t<t1); yy=y[k]; tt=t[k]; fin=np.mean(y[(t>8)&(t<12)])
    try: return tt[np.argmax(yy>=0.9*fin)]-tt[np.argmax(yy>=0.1*fin)]
    except: return np.nan
rt={}
for f in F:
    r=[]
    for R in E5[f]:
        t=R['t'];w=np.abs(R['w']); r.append((rise(t,w),rise(t,np.abs(signal.lfilter(b1,a1,R['w']))),rise(t,np.abs(signal.lfilter(b2,a2,R['w'])))))
    rt[f]=np.array(r)
res['E5']={str(f):{'sd_raw':stats[f][:,0].tolist(),'sd_1st':stats[f][:,1].tolist(),'sd_bw2':stats[f][:,2].tolist(),'sd_simLPF':stats[f][:,3].tolist(),'w_mean':stats[f][:,4].tolist(),'peaks':[[(float(a),float(b)) for a,b in p] for p in peaks[f]],'rise':rt[f].tolist()} for f in F}
# ---------- E4 SM sweep
SW=L('E4_SM_sweep_r*.mat'); d=np.arange(-100,101,10)
Wm=[];Im=[]
for R in SW:
    t=R['t']; wm=[];im=[]
    for n,dd in enumerate(d):
        t0=0.5+2.5*n; k=(t>t0+1.0)&(t<t0+2.5); wm.append(R['w'][k].mean()); im.append(R['iraw'][k].mean())
    Wm.append(wm); Im.append(im)
Wm=np.array(Wm); Im=np.array(Im); off0=np.mean(res['offset_adc'])
res['E4_sweep']={'duty':d.tolist(),'w_mean':Wm.mean(0).tolist(),'w_sd':Wm.std(0,ddof=1).tolist() if len(Wm)>1 else [],'iadc_mean':(Im.mean(0)-off0).tolist(),'iadc_sd':Im.std(0,ddof=1).tolist() if len(Im)>1 else []}
RV=L('E4_SM_reverse_r*.mat')
fig,ax=plt.subplots(1,3,figsize=(10,3.0))
ax[0].errorbar(d,Wm.mean(0),yerr=Wm.std(0,ddof=1) if len(Wm)>1 else None,fmt='o-',ms=3,capsize=2); ax[0].set_xlabel('Signed duty (%)'); ax[0].set_ylabel('ω (rad/s)'); ax[0].set_title('(a) Sign-Magnitude: speed vs duty')
ax[1].errorbar(d,Im.mean(0)-off0,yerr=Im.std(0,ddof=1) if len(Im)>1 else None,fmt='o-',ms=3,capsize=2,color='C3'); ax[1].set_xlabel('Signed duty (%)'); ax[1].set_ylabel('Current sensor ΔADC (counts)'); ax[1].set_title('(b) Current (raw ΔADC from offset)')
rvt=[]
for n,R in enumerate(RV):
    t=R['t']; ax[2].plot(t,R['w'],lw=.6,label=f'run {n+1}')
    # reversal times: +50 -> -50 at t=3.5, 9.5
    for tr in (3.5,9.5):
        k=(t>tr)&(t<tr+3); ww=R['w'][k]; tt=t[k]; fin=ww[-500:].mean(); st=R['w'][(t>tr-1)&(t<tr)].mean()
        j=np.argmax(np.abs(ww-fin)<=0.1*abs(fin-st)); rvt.append(tt[j]-tr)
ax[2].set_xlabel('t (s)'); ax[2].set_ylabel('ω (rad/s)'); ax[2].set_title('(c) Reversal +50% ↔ −50%'); ax[2].legend(fontsize=6)
fig.tight_layout(); fig.savefig(os.path.join(OUT,'dc_E4_SM.png'))
res['E4_reverse_settle_s']=[float(x) for x in rvt]
# fc sweep (offline) for discussion
sw={}
for fcx in [2,5,10,20]:
    ax_=np.exp(-2*np.pi*fcx*Ts); s1=[];r1=[]
    for f in F:
        for R in E5[f]:
            y=signal.lfilter([1-ax_],[1,-ax_],R['w']); k=(R['t']>2.5)&(R['t']<12.5); s1.append(y[k].std()); r1.append(rise(R['t'],np.abs(y)))
    sw[fcx]=(float(np.mean(s1)),float(np.nanmean(r1)))
res['fc_sweep']=sw
json.dump(res,open(os.path.join(OUT,'dc_results.json'),'w'),indent=1)
print(json.dumps({k:(v if k!='E5' else {f:{kk:vv for kk,vv in v[f].items() if kk!='peaks'} for f in v}) for k,v in res.items()},indent=0)[:4000])
for f in F: print(f,'peaks',peaks[f][0])
