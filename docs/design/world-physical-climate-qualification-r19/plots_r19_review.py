import json,pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
b=json.load(open('box-results.json'));p=json.load(open('pivot-results.json'));pr=json.load(open('projection-comparison.json'))
def r(z,g,m,h):return next(x for x in z if x['grid']==g and x['method']==m and x['dt']==h)
def finish(fig,name):
 if name!='column-integration-review':plt.close(fig);return
 fig.savefig(name+'.png',dpi=155,bbox_inches='tight',facecolor='white');fig.savefig(name+'.svg',bbox_inches='tight',facecolor='white');plt.close(fig)
methods=['前進Euler','指数型','再衝突延期','再衝突参加','SSPRK2']
colors=['#777777','#b56a2b','#ce494d','#3b8c73','#215da3'];steps=[1.,.5,.25,.125,.0625]
fig,ax=plt.subplots(1,2,figsize=(11,4.6),layout='constrained')
for m in range(5):
 for y,k in zip(ax,['N_error','PSD_mass_L1']):
  a=[r(b,256,m,h) for h in steps];y.plot(steps,[max(1e-10,x[k])*100 for x in a],'o-',label=methods[m],color=colors[m],lw=2)
for a,title in zip(ax,['総粒数誤差','質量分布L1誤差']):
 a.set_xscale('log');a.set_yscale('log');a.invert_xaxis();a.set_xticks(steps,[str(x) for x in steps]);a.set_xlabel('時間刻み（小さいほど厳密 →）');a.set_ylabel('解析解からの誤差（%）');a.set_title(title);a.legend(fontsize=9);a.grid(True,alpha=.15)
fig.suptitle('R19｜整数質量格子で積分と生成物の再衝突を比較',fontsize=15);finish(fig,'box-integration')
fig,ax=plt.subplots(1,2,figsize=(10,4.5),layout='constrained');g=[16,32,64,128];i=np.arange(4);w=.25
for z,label,col,off in [(b,'移動平均','#215da3',-w),(p,'固定ピボット','#b56a2b',0.)]:
 a=[r(z,gg,4,.0625) for gg in g];ax[0].bar(i+off,[x['M2_error']*100 for x in a],w,label=label,color=col)
 a2=[next(x for x in pr if x['key']==a0['key']) for a0 in a];ax[1].bar(i+off,[x['mass_CDF_W1_over_mass_weighted_mean']*100 for x in a2],w,label=label,color=col)
m2=json.load(open('moment2-results.json'));a=[next(x for x in m2 if x['grid']==gg and x['dt']==.0625) for gg in g]
ax[0].bar(i+w,[x['M2_error']*100 for x in a],w,label='二次モーメント保持',color='#3b8c73')
ax[1].bar(i+w,[x['mass_CDF_W1_over_mass_weighted_mean']*100 for x in a],w,label='二次モーメント保持',color='#3b8c73')
for a,title in zip(ax,['質量二次モーメント誤差','共通質量軸CDF距離']):
 a.set_xticks(i,[str(x) for x in g]);a.set_xlabel('粒径区分数');a.set_ylabel('正規化誤差（%）');a.set_title(title);a.legend();a.grid(True,axis='y',alpha=.2)
fig.suptitle('R19｜時間刻みを同じにした粒径集約の比較（SSPRK2・0.0625）',fontsize=14);finish(fig,'box-aggregation')
rows={r['key']:r for r in [json.load(open(f)) for f in list(pathlib.Path('parts').glob('*.json'))+list(pathlib.Path('cohort-parts').glob('*.json'))]}
if rows:
 fig,ax=plt.subplots(1,2,figsize=(11,4.7),layout='constrained')
 for keys,label,color,xx in [(['case-001','case-002','case-003'],'SSPRK2','#215da3',[.625,.3125,.15625]),(['case-000'],'前進Euler','#777777',[.625])]:
  a=[(t,rows[k]['ground_total']) for t,k in zip(xx,keys) if k in rows and rows[k]['completed']]
  if a:ax[0].plot([x[0] for x in a],[x[1] for x in a],'o-',label=label,color=color,lw=2)
 # R18 exponential same outer 2.5, reference at .3125/.15625.
 old=json.load(open('R18-summary.json'));old=[r for r in old if r['key'] in ('case-006','case-007')]
 ax[0].plot([x['collision_dt'] for x in old],[x['ground_total'] for x in old],'o--',label='R18指数型',color='#b56a2b')
 ax[0].set_xscale('log');ax[0].invert_xaxis();ax[0].set_xticks([.625,.3125,.15625],['0.625','0.3125','0.15625']);ax[0].xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter());ax[0].set_xlabel('固定衝突刻み（世界秒）');ax[0].set_ylabel('降水量 kg/m²');ax[0].legend(fontsize=9);ax[0].set_title('固定刻みの比較')
 for keys,label,col in [(['case-004','case-005'],'R19 SSPRK2','#215da3'),([], '', '')]:
  ar=[(rows[k]['adaptive_tol']*100,rows[k]['ground_total']) for k in keys if k in rows and rows[k]['completed']]
  if ar:ax[1].plot([x[0] for x in ar],[x[1] for x in ar],'o-',label=label,color=col)
 old=json.load(open('R18-summary.json'));a=[r for r in old if r['key'] in ('case-000','case-001','case-002')]
 ax[1].plot([r['adaptive_tol']*100 for r in a],[r['ground_total'] for r in a],'o--',label='R18指数型',color='#b56a2b')
 ax[1].set_xscale('log');ax[1].invert_xaxis();ax[1].set_xticks([2,.5,.125],['2','0.5','0.125']);ax[1].set_xlabel('適応許容（%）');ax[1].set_ylabel('降水量 kg/m²');ax[1].legend(fontsize=9);ax[1].set_title('適応誤差制御の比較')
 for a in ax:a.axhline(.2089657438553759,ls=':',color='#666666');a.grid(True,alpha=.15)
 fig.suptitle('R19｜混相雲の1800世界秒実証（WSM6参考線は実測ではない）',fontsize=14);finish(fig,'column-integration-review')
