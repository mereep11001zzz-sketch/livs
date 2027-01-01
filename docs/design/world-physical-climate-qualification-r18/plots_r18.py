import json,pathlib,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
rows={r['key']:r for r in [json.load(open(f)) for f in pathlib.Path('parts').glob('*.json')]}
blue='#2167a5';orange='#dc7e28';green='#1a846b';gray='#667784'
def finish(fig,name):
 fig.savefig(name+'.png',dpi=160,bbox_inches='tight',facecolor='white');fig.savefig(name+'.svg',bbox_inches='tight',facecolor='white');plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
for i,color,label in [(0,blue,'外側2.5秒'),(3,orange,'外側1.25秒')]:
 xx=[];yy=[]
 for j in range(i,i+3):
  r=rows.get(f'case-{j:03}')
  if r and r['completed']:xx.append(r['adaptive_tol']*100);yy.append(r['ground_total'])
 if xx:ax[0].plot(xx,yy,'o-',color=color,label=label,linewidth=2)
ax[0].set_xscale('log');ax[0].invert_xaxis();ax[0].set_xlabel('局所誤差許容（%）　厳格 →');ax[0].set_ylabel('地表降水量 kg/m²');ax[0].axhline(.208965743855,color=gray,ls='--',label='WSM6参照（実測ではない）');ax[0].legend(fontsize=8);ax[0].set_title('適応時間刻みを厳しくした比較')
for j,label in [(6,'固定0.3125秒'),(7,'固定0.15625秒')]:
 r=rows.get(f'case-{j:03}')
 if r and r['completed']:ax[0].axhline(r['ground_total'],color=green,alpha=.6,linestyle=':',label=label)
ax[0].legend(fontsize=8)
xs=[];acc=[];rej=[]
for j in range(6):
 r=rows.get(f'case-{j:03}')
 if r:
  s=np.array(r['adaptive_stats']);xs.append(f'{r["dtcap"]}秒\n{r["adaptive_tol"]*100:g}%');acc.append(s[:,1].sum());rej.append(s[:,2].sum())
if xs:
 a=np.arange(len(xs));ax[1].bar(a,acc,color=blue,label='受理');ax[1].bar(a,rej,bottom=acc,color=orange,label='棄却');ax[1].set_xticks(a,xs);ax[1].legend()
ax[1].set_ylabel('全80層・積分試行数');ax[1].set_title('精度と計算量の関係')
fig.suptitle('LIVS R18｜混相雲1800世界秒の適応積分',fontsize=15)
finish(fig,'adaptive-precipitation')
# Time-hist of accepted/rejected by altitude for one representative condition.
keys=[k for k in ('case-000','case-001','case-002') if k in rows]
if keys:
 fig,axs=plt.subplots(1,len(keys),figsize=(4*len(keys),5),layout='constrained',squeeze=False)
 for ax,k in zip(axs[0],keys):
  r=rows[k];s=np.array(r['adaptive_stats']);y=(np.arange(len(s))+.5)/len(s)
  ax.plot(s[:,1],y,color=blue,label='受理');ax.plot(s[:,2],y,color=orange,label='棄却')
  ax.set_xscale('symlog',linthresh=1);ax.set_xlabel('試行数');ax.set_title(f'{r["adaptive_tol"]*100:g}% 許容');ax.set_ylabel('相対高度');ax.legend()
 fig.suptitle('層ごとに異なる適応計算量');finish(fig,'adaptive-altitude')
