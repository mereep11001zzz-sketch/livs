import json,pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
b=json.load(open('mixed-box-results.json'));a=json.load(open('summary.json'))
blue='#23669f';green='#27866b';gray='#84919a';orange='#cc7a31'
def finish(fig,n):
 fig.savefig(n+'.png',dpi=155,bbox_inches='tight',facecolor='white');fig.savefig(n+'.svg',bbox_inches='tight',facecolor='white');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(11,4.5),layout='constrained');i=np.arange(3);w=.35
for ax,keys,title in [(axs[0],[4,5,6],'主モーメント・粒径との相関'),(axs[1],[7,8,9],'独立な着氷・体積の二次モーメント')]:
 for rep,c,off,label in [(0,gray,-w/2,'従来2群'),(1,green,w/2,'R20代表2群')]:
  x=next(x for x in b if x['mixed'] and x['grid']==64 and x['dt']==.0625 and x['representation']==rep)
  yy=[max(1e-16,x['errors'][j])*100 for j in keys];ax.bar(i+off,yy,w,color=c,label=label)
 ax.set_xticks(i,['M²','M·R','M·V'] if keys[0]==4 else ['R²','V²','R·V']);
 if keys[0]==4:ax.set_yscale('log')
 else:ax.set_ylim(bottom=0)
 ax.set_ylabel('解析解からの相対誤差（%）');ax.set_title(title);ax.legend();ax.grid(True,axis='y',alpha=.18)
fig.suptitle('R20｜実装と同じ代表群を使う混合組成の解析箱（64区分、0.0625刻み）',fontsize=14);finish(fig,'mixed-box-moments')
r=[x for x in a if x['representation']];labels=[('一括' if x['key'].startswith('batch') else '逐次')+x['key'].split('-')[-1]+('\n長時間' if x['n']==80 else '\n短時間') for x in r];fig,ax=plt.subplots(figsize=(8.8,4.6),layout='constrained')
ii=np.arange(len(r));w=.24
for j,(k,c,lbl) in enumerate([('M2_ratio',blue,'M²'),('MR_ratio',green,'M·R'),('MV_ratio',orange,'M·V')]):
 ax.bar(ii+(j-1)*w,[max(1e-18,x[k]) for x in r],w,label=lbl,color=c)
ax.set_yscale('log');ax.axhline(1e-10,color='#b23d3d',ls='--',label='判定基準1e-10');ax.set_ylabel('累積絶対差 / 処理モーメント累計');ax.set_xticks(ii,labels);ax.legend(ncol=2);ax.grid(axis='y',alpha=.2);ax.set_title('R20｜各降水柱の粒径・着氷相関に関する縮約誤差\nゼロは表示床1e-18で描画');finish(fig,'column-closure-moments')
old=json.load(open('R19-summary.json'));one=next(x for x in old if x['key']=='case-000');two=next(x for x in old if x['key']=='case-010')
vals=[one['ground_total'],two['ground_total']];names=['R19 前進\n1群 0.625秒','R19 前進\n2群 0.625秒'];cols=[gray,gray]
for key,label in [('case-000','R20逐次\n0.625秒'),('batch-001','R20一括\n0.625秒'),('case-001','R20逐次\n0.3125秒'),('batch-002','R20一括\n0.3125秒')]:
 rr=next((x for x in a if x['key']==key and x['completed']),None)
 if rr:vals.append(rr['ground_total']);names.append(label);cols.append(blue if key.startswith('batch') else green)
fig,ax=plt.subplots(figsize=(10,4.3),layout='constrained');bars=ax.bar(np.arange(len(vals)),vals,color=cols)
ax.bar_label(bars,labels=[f'{v:.5f}' for v in vals],padding=4);ax.set_ylim(0,max(vals)*1.28);ax.set_xticks(np.arange(len(vals)),names);ax.set_ylabel('地表降水量 kg/m²');ax.axhline(.208965743855,color=orange,ls='--',label='WSM6比較（実測ではない）');ax.set_title('混相雲｜80層・1800世界秒、外側2.5秒');ax.legend(fontsize=9);finish(fig,'full-column-precipitation')

pairs=[('case-003','batch-000','40層・600秒'),('case-000','batch-001','80層・1800秒')]
fig,axs=plt.subplots(1,2,figsize=(10.2,4.4),layout='constrained');c=np.arange(len(pairs));w=.35
for j,mode in enumerate(('逐次','一括')):
 vals=[];times=[]
 for ks,kb,l in pairs:
  r=next((r for r in a if r['key']==(ks if j==0 else kb)),None)
  vals.append(r['compressions'] if r else 0.);times.append(r['wall_s'] if r else 0.)
 col=green if j==0 else blue
 axs[0].bar(c+(j-.5)*w,vals,w,color=col,label=mode);axs[1].bar(c+(j-.5)*w,times,w,color=col,label=mode)
for ax,title in zip(axs,['代表群再構成の総回数','今回の実測所要時間（秒）']):
 ax.set_xticks(c,[l for _,_,l in pairs]);ax.set_title(title);ax.legend();ax.grid(axis='y',alpha=.18)
axs[0].ticklabel_format(axis='y',style='sci',scilimits=(0,0))
fig.suptitle('逐次と一括の計算負荷（実行時の並列負荷は同一ではない）',fontsize=14)
finish(fig,'batch-efficiency')
