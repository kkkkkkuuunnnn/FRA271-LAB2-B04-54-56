import csv, numpy as np, scipy.io as sio, openpyxl, os, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from openpyxl.styles import PatternFill
R='/mnt/user-data/uploads/LAB2.2 step motor/results/'
OUT=sys.argv[1]; FIG=os.path.join(OUT,'figures'); os.makedirs(FIG,exist_ok=True)
F={'S1':'S1_20261129_010148','S2':'S2_20261129_024615','S3in':'S3in_20261129_033006','S3out':'S3out_20261129_040630','S4':'S4_20261129_041532'}
MODES=['Full','1/2','1/4','1/8','1/16','1/32']; MV=dict(zip(MODES,[1,2,4,8,16,32])); Ns=200
def rows(e):
    out=[]
    for r in csv.DictReader(open(R+F[e]+'.csv')):
        for k,v in r.items():
            if k not in('time','exp','mode','kind','tag'):
                r[k]=float(v) if v!='' else np.nan
        r['rep']=int(r['rep']); out.append(r)
    return out
def raw(e): return list(sio.loadmat(R+F[e]+'_raw.mat',squeeze_me=True,struct_as_record=False)['tr'])
def A(x): return np.atleast_1d(np.asarray(x,dtype=float))
D={e:rows(e) for e in F}; T={e:raw(e) for e in F}
plt.rcParams.update({'figure.dpi':150,'font.size':9,'axes.grid':True,'grid.alpha':.3})
C=dict(zip(MODES,['#d62728','#ff7f0e','#2ca02c','#1f77b4','#9467bd','#17becf']))
ms=lambda v:(np.nanmean(v),np.nanstd(v,ddof=1) if np.sum(~np.isnan(v))>1 else 0)
S={}  # summary per mode
# ---------- S1
for m in MODES:
    a=np.array([r['deg_per_pulse'] for r in D['S1'] if r['mode']==m and r['tag']=='angle'])
    s=np.array([r['w_sd'] for r in D['S1'] if r['mode']==m and r['tag']=='30rpm'])
    S[m]={'dpp':ms(a),'sd30':ms(s)}
fig,ax=plt.subplots(figsize=(5,3.2))
mu=[S[m]['dpp'][0] for m in MODES]; sd=[S[m]['dpp'][1] for m in MODES]
ax.bar(MODES,mu,yerr=sd,capsize=3,color=[C[m] for m in MODES],alpha=.8,label='Measured (mean ± SD, n=3)')
ax.plot(MODES,[1.8/MV[m] for m in MODES],'k_',ms=25,mew=2,label='Theory 1.8°/m')
ax.set_yscale('log'); ax.set_ylabel('Angle per pulse (deg)'); ax.set_xlabel('Step mode'); ax.legend(fontsize=8)
ax.set_title('S1: Angle per pulse at 6 rpm'); fig.tight_layout(); fig.savefig(FIG+'/fig1_S1_angle_per_pulse.png'); plt.close(fig)
fig,ax=plt.subplots(figsize=(6,3.4))
for m in ['Full','1/2','1/8','1/32']:
    x=[x for x in T['S1'] if x.mode==m and x.tag=='slow' and x.rep==1][0]
    ax.plot(A(x.t),np.degrees(A(x.th)),label=m,color=C[m],lw=1.2)
t=np.linspace(0,6,100); ax.plot(t,3.6*t,'k--',lw=.8,label='Ideal (3.6°/s)')
ax.set_xlabel('t (s)'); ax.set_ylabel('Shaft angle θ (deg)'); ax.set_title('S1: Slow rotation, 2 full steps/s (0.6 rpm)')
ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(FIG+'/fig2_S1_theta_slow.png'); plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(8,3.2),gridspec_kw={'width_ratios':[1.6,1]})
for m in ['Full','1/2','1/8']:
    x=[x for x in T['S1'] if x.mode==m and x.tag=='30rpm' and x.rep==1][0]
    axs[0].plot(A(x.t),A(x.w),label=m,color=C[m],lw=1)
axs[0].axhline(np.pi,color='k',ls='--',lw=.8,label='Theory 3.14 rad/s')
axs[0].set_xlabel('t (s)'); axs[0].set_ylabel('ω (rad/s, LPF 10 Hz)'); axs[0].legend(fontsize=7); axs[0].set_title('ω(t) at 30 rpm')
mu=[S[m]['sd30'][0] for m in MODES]; sd=[S[m]['sd30'][1] for m in MODES]
axs[1].bar(MODES,mu,yerr=sd,capsize=3,color=[C[m] for m in MODES],alpha=.8); axs[1].set_ylabel('SD of ω (rad/s)'); axs[1].set_title('Speed ripple at 30 rpm')
axs[1].tick_params(axis='x',labelsize=7)
fig.tight_layout(); fig.savefig(FIG+'/fig3_S1_smoothness_30rpm.png'); plt.close(fig)
# ---------- S2
fig,axs=plt.subplots(1,2,figsize=(9,3.6))
for m in MODES:
    rr=[r for r in D['S2'] if r['mode']==m]
    fs=sorted(set(r['f_Hz'] for r in rr))
    good=[r for r in rr if r['loss']==0]
    f=np.array([r['f_Hz'] for r in good]); w=np.array([r['w_mean'] for r in good])
    slope=np.sum(f*w)/np.sum(f*f)
    err=np.array([abs(r['err_pct']) for r in good])
    S[m]['slope']=slope; S[m]['err']=np.mean(err)
    mean_w=[np.mean([r['w_mean'] for r in rr if r['f_Hz']==fv]) for fv in fs]
    axs[0].plot(fs,mean_w,'o-',color=C[m],ms=3,label=m)
    ls=[r for r in rr if r['loss']==1]
    axs[0].plot([r['f_Hz'] for r in ls],[r['w_mean'] for r in ls],'x',color='k',ms=6)
    axs[1].plot([r['w_theory'] for r in good],[r['w_mean'] for r in good],'o',color=C[m],ms=3,label=m)
    axs[1].plot([r['w_theory'] for r in ls],[r['w_mean'] for r in ls],'x',color='k',ms=6)
axs[0].set_xscale('log'); axs[0].set_xlabel('Step frequency f (Hz)'); axs[0].set_ylabel('Measured ω (rad/s)')
axs[0].set_title('S2: ω vs f (× = Loss Step)'); axs[0].legend(fontsize=7)
axs[1].plot([0,26],[0,26],'k--',lw=.8,label='y = x'); axs[1].set_xlabel('ω theory = 2πf/(N_s·m) (rad/s)'); axs[1].set_ylabel('Measured ω (rad/s)')
axs[1].set_title('Measured vs theory'); axs[1].legend(fontsize=7)
fig.tight_layout(); fig.savefig(FIG+'/fig4_S2_speed_vs_frequency.png'); plt.close(fig)
# ---------- S3in
PIN={}
for m in MODES:
    v=[]; first=[]
    for rep in (1,2,3):
        rr=sorted([r for r in D['S3in'] if r['mode']==m and r['rep']==rep],key=lambda r:r['rpm_cmd'])
        ok=[]; fl=None
        for r in rr:
            if r['loss']==1: fl=r['rpm_cmd']; break
            ok.append(r['rpm_cmd'])
        v.append(max(ok) if ok else np.nan); first.append(fl)
    PIN[m]=(v,first); S[m]['pin']=ms(np.array(v))
# ---------- S3out
POUT={}
for m in MODES:
    v=[]; cens=[]
    for rep in (1,2,3):
        r=[r for r in D['S3out'] if r['mode']==m and r['rep']==rep][0]
        if r['loss']==1: v.append(r['rpm_loss']); cens.append(False)
        else:
            top=min(30000,15*Ns*MV[m])*60/(Ns*MV[m]); v.append(top); cens.append(True)
    POUT[m]=(v,cens); S[m]['pout']=ms(np.array([a for a,c in zip(v,cens) if not c])); S[m]['pout_cens']=sum(cens)
fig,ax=plt.subplots(figsize=(6.5,3.4)); x=np.arange(6); wdt=.38
pm=[S[m]['pin'][0] for m in MODES]; ps=[S[m]['pin'][1] for m in MODES]
ax.bar(x-wdt/2,pm,wdt,yerr=ps,capsize=3,label='Pull-in (instant start)',color='#7f7f7f')
for i,m in enumerate(MODES):
    v,c=POUT[m]
    for j,(a,cc) in enumerate(zip(v,c)):
        ax.plot(x[i]+wdt/2+(j-1)*.09,a,'^' if cc else 'o',color=C[m],mfc='none' if cc else C[m],ms=6)
    vv=[a for a,cc in zip(v,c) if not cc]
    if vv: ax.bar(x[i]+wdt/2,np.mean(vv),wdt,color=C[m],alpha=.35)
ax.plot([],[],'o',color='k',label='Pull-out run (ramp 1 rev/s²)'); ax.plot([],[],'^',color='k',mfc='none',label='No loss up to f max 30 kHz (censored)')
ax.set_xticks(x); ax.set_xticklabels(MODES); ax.set_ylabel('Speed (rpm)'); ax.set_title('S3: Pull-in vs Pull-out')
ax.legend(fontsize=7,loc='upper left'); fig.tight_layout(); fig.savefig(FIG+'/fig5_S3_pullin_pullout.png'); plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(9,3.2))
for ax,(m,rep) in zip(axs,[('Full',1),('1/8',1)]):
    x=[x for x in T['S3out'] if x.mode==m and x.rep==rep][0]
    ax.plot(A(x.t),A(x.w),label='Measured ω',lw=1.2); ax.plot(A(x.t),x.k*A(x.f_cmd),'--',label='Commanded ω',lw=1)
    ax.set_xlabel('t (s)'); ax.set_ylabel('ω (rad/s)'); ax.set_title(f'S3 Pull-out ramp: {m} (rep {rep})'); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(FIG+'/fig6_S3_pullout_ramp_example.png'); plt.close(fig)
# ---------- S4
S4=[]
for x in T['S4']:
    w=A(x.w); S4.append({'rep':x.rep,'tag':x.tag,'lost':bool(x.lost),'w_max':w.max(),'rpm_max':w.max()*60/(2*np.pi)})
accs=['a2rev','a4rev','a8rev','a16rev','a32rev','aStep']
fig,axs=plt.subplots(1,2,figsize=(9,3.4))
lab=['2','4','8','16','32','step']
cnt=[sum(s['lost'] for s in S4 if s['tag']==a) for a in accs]
axs[0].bar(lab,cnt,color=['#2ca02c' if c==0 else '#d62728' for c in cnt]); axs[0].set_ylim(0,3.3)
axs[0].set_xlabel('Acceleration (rev/s²)'); axs[0].set_ylabel('Runs with Loss Step (of 3)'); axs[0].set_title('S4 (1/8 step): 120 → 732 rpm')
for a,l in [('a2rev','2 rev/s²'),('a16rev','16 rev/s²'),('aStep','step')]:
    x=[x for x in T['S4'] if x.tag==a and x.rep==1][0]
    axs[1].plot(A(x.t),A(x.w),label=l,lw=1.1)
x=[x for x in T['S4'] if x.tag=='a2rev' and x.rep==1][0]
axs[1].plot(A(x.t),x.k*A(x.f_cmd),'k--',lw=.8,label='Command (2 rev/s²)')
axs[1].set_xlabel('t (s)'); axs[1].set_ylabel('ω (rad/s)'); axs[1].set_title('Example runs (rep 1)'); axs[1].legend(fontsize=7)
fig.tight_layout(); fig.savefig(FIG+'/fig7_S4_acceleration_loss.png'); plt.close(fig)
# ---------- workbook
wb=openpyxl.load_workbook('/mnt/user-data/uploads/LAB2.2 step motor/Stepper_Data_Tables.xlsx')
Y=PatternFill('solid',fgColor='FFF2CC')
ov=wb['Overview']; ov['B6']=350; ov['B8']=12; ov['B10']='36 (S1/S2 มุมสะสม) | ramp/pull-in: ω < 25% ของที่สั่ง (stall)'; ov['B13']='2026-11-29'
ws=wb['S1']
tagmap={'angle':'angle','slow':'slow','30rpm':'30 rpm'}
for row in ws.iter_rows(min_row=4):
    if row[0].value is None: continue
    rep,m,tg=row[0].value,row[1].value,str(row[3].value)
    key=[k for k,v in tagmap.items() if tg.startswith(v)][0]
    r=[r for r in D['S1'] if r['rep']==rep and r['mode']==m and r['tag']==key][0]
    row[7].value=round(r['deg_per_pulse'],5); row[8].value=round(r['w_sd'],4)
    if r['loss']==1: row[9].value=f"Loss Step (ω เฉลี่ยคลาด {r['err_pct']:.1f}%)"
ws=wb['S2']
for row in ws.iter_rows(min_row=4):
    if row[0].value is None: continue
    rr=[r for r in D['S2'] if r['rep']==row[0].value and r['mode']==row[1].value and abs(r['rpm_cmd']-row[3].value)<.01]
    if not rr: continue
    r=rr[0]; row[6].value=round(r['w_mean'],4); row[7].value=round(r['w_sd'],4); row[8].value=round(r['err_pct'],3)
    if r['loss']==1:
        c=ws.cell(row=row[0].row,column=10); c.value='Loss Step (ไม่ออกตัว/สะดุด)'
ws.cell(row=3,column=10).value='หมายเหตุ'
ws=wb['S3 Pull-out']
for row in ws.iter_rows(min_row=4):
    if row[0].value is None: continue
    r=[r for r in D['S3out'] if r['rep']==row[0].value and r['mode']==row[1].value][0]
    if r['loss']==1: row[6].value=round(r['f_loss_Hz'],1); row[7].value=round(r['rpm_loss'],1)
    else:
        top=min(30000,15*Ns*MV[row[1].value]); row[6].value=f'> {top}'; row[7].value=f'> {top*60/(Ns*MV[row[1].value]):.0f} (ไม่เกิดจนถึง f max)'
    if row[1].value=='Full': row[8].value='~30 rpm (100 Hz) จาก S1/S2'
ws=wb['S3 Pull-in']
for row in ws.iter_rows(min_row=4):
    if row[0].value is None: continue
    m=row[1].value; v,first=PIN[m]; p=v[row[0].value-1]
    row[3].value=p; row[4].value=p*Ns*MV[m]/60; row[5].value=first[row[0].value-1]
    row[6].value='จุดที่ loss: ω ≈ 0 (มอเตอร์ไม่ออกตัว)'
ws=wb['S4']
ws['A1']='S4: Acceleration vs Loss Step (โหมด 1/8, ramp 120 -> 732 rpm; 120 < Pull-in, 732 ≈ 1.3 x Pull-out เฉลี่ยจาก S3)'
tagof={2:'a2rev',4:'a4rev',8:'a8rev',16:'a16rev',32:'a32rev'}
for row in ws.iter_rows(min_row=4):
    if row[0].value is None: continue
    tg=tagof.get(row[2].value,'aStep')
    s=[s for s in S4 if s['rep']==row[0].value and s['tag']==tg][0]
    row[7].value='Y' if s['lost'] else 'N'
    if s['lost']:
        row[5].value=round(s['w_max']*Ns*8/(2*np.pi),0); row[6].value=round(s['rpm_max'],0)
    else: row[5].value='-'; row[6].value='ไม่เกิด (ถึง 732 rpm)'
ws.cell(row=3,column=9).value='หมายเหตุ'
ws.cell(row=4,column=9).value='rpm ที่เกิด Loss = ความเร็วสูงสุดที่วัดได้ก่อน stall (จาก raw)'
ws=wb['Summary']
for row in ws.iter_rows(min_row=4,max_row=9):
    m=row[0].value; s=S[m]
    row[3].value=f"{s['dpp'][0]:.4f} ± {s['dpp'][1]:.4f}"
    row[4].value=f"{s['sd30'][0]:.3f} ± {s['sd30'][1]:.3f}"
    row[5].value=round(s['slope'],6); row[7].value=round(s['err'],3)
    row[8].value=f"{s['pin'][0]:.0f} ± {s['pin'][1]:.0f}"
    v,c=POUT[m]; real=[a for a,cc in zip(v,c) if not cc]
    if s['pout_cens']==0: row[9].value=f"{np.mean(real):.0f} ± {np.std(real,ddof=1):.0f}"
    elif real: row[9].value=f"{', '.join(f'{a:.0f}' for a in real)}; อีก {s['pout_cens']} รอบ > {max(v):.0f}"
    else: row[9].value=f"> {max(v):.0f} (ไม่เกิดทั้ง 3 รอบ)"
    row[10].value='~30 rpm (100 Hz)' if m=='Full' else 'ไม่พบใน 15–180 rpm'
ws=wb['Mode Compare']
ev={'Full Step':f"มุม/พัลส์ {S['Full']['dpp'][0]:.3f}°; เกิด Loss Step ที่ 30 rpm ทั้ง 3 รอบ (resonance); SD ω @30rpm {S['Full']['sd30'][0]:.2f} rad/s; Pull-out ต่ำสุด ~{S['Full']['pout'][0]:.0f} rpm",
    'Half Step':f"มุม/พัลส์ {S['1/2']['dpp'][0]:.3f}°; ไม่เกิด resonance ที่ 30 rpm; SD ω {S['1/2']['sd30'][0]:.2f} rad/s; Pull-out {S['1/2']['pout'][0]:.0f} ± {S['1/2']['pout'][1]:.0f} rpm",
    'Microstep 1/4-1/32':f"มุม/พัลส์ตรง 1.8°/m (1/32 = {S['1/32']['dpp'][0]:.4f}°); SD ω ~{S['1/8']['sd30'][0]:.2f} rad/s; Pull-out สูง (1/16, 1/32 ไม่หลุดจนถึง f max 30 kHz); แต่ต้องใช้ความถี่สูงมาก (1/32 ที่ 240 rpm = 25.6 kHz)"}
use={'Full Step':'งานที่ต้องการแรงบิด/ความเร็วสูงและไม่ซีเรียสเรื่องสั่น','Half Step':'งานทั่วไป ประนีประนอมความละเอียดกับความถี่','Microstep 1/4-1/32':'งานที่ต้องการความเรียบ/เงียบ/ตำแหน่งละเอียด (3D printer, กล้อง) โดย 1/8 เป็นจุดคุ้มค่า'}
for row in ws.iter_rows(min_row=4):
    if row[0].value in ev: row[3].value=ev[row[0].value]; row[4].value=use[row[0].value]
wb.save(os.path.join(OUT,'Stepper_Data_Tables_RESULTS.xlsx'))
# ---------- print summary
for m in MODES:
    s=S[m]; print(m, 'dpp %.4f±%.4f'%s['dpp'], 'sd30 %.3f'%s['sd30'][0], 'slope %.6f'%s['slope'], 'err %.3f'%s['err'], 'pin',PIN[m][0], 'pout',POUT[m])
for a in accs: print(a,[ (s['rep'],s['lost'],round(s['rpm_max'])) for s in S4 if s['tag']==a])
