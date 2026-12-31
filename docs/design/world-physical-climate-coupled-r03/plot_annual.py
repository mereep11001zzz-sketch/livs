import csv,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams['axes.unicode_minus']=False
rows=list(csv.DictReader(open('island-screening.tsv'),delimiter='\t'))
fig,ax=plt.subplots(2,1,figsize=(8,6),layout='constrained')
fig.suptitle('南凪本島｜365日気候の目標と連成試算',fontsize=15)
for j,(a,key,target,unit) in enumerate([(ax[0],'air_C','target_month_air_C','℃'),(ax[1],'rain_mm','target_month_rain_mm','mm/月')]):
 rr=[r for r in rows if r['case']=='ANNUAL10' and r['island']=='南凪本島'];bb=[r for r in rows if r['case']=='ANNUAL_OFF10' and r['island']=='南凪本島'];assert len(rr)==len(bb)==12
 m=np.arange(1,13); a.plot(m,[float(r[target]) for r in rr],color='#238044',lw=2.7,marker='o',label='既定目標（変更なし）')
 a.plot(m,[float(r[key]) for r in rr],color='#bd382c',lw=2.3,marker='o',label='連成あり・10×20')
 a.plot(m,[float(r[key]) for r in bb],color='#386eaf',lw=1.4,ls='--',marker='.',label='連成なし・同格子')
 a.set_xticks(m);a.set_ylabel(unit);a.grid(alpha=.22);a.legend(loc='best',fontsize=9)
fig.supxlabel('世界月｜低解像度1年試算・地域気候は未合格。降水目標1700mm、連成試算724.9mm。',fontsize=10)
fig.savefig('LIVS-R03-南凪365日比較.png',dpi=115);plt.close(fig)
