import numpy as np,csv,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).resolve().parent;plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams['axes.unicode_minus']=False
r=json.loads((P/'comparison.json').read_text());labels=[k for k,v in r['cases'].items() if v['status']=='completed'];xs=np.arange(len(labels));colors=['#d18b38','#627fab','#68a5b0']
fig,ax=plt.subplots(2,2,figsize=(9,7),layout='constrained');fig.suptitle('LIVS R05｜表層・深層・海氷の独立速度と気候')
for j,(k,t) in enumerate([('max_surface_current','表層'),('max_deep_current','深層'),('max_ice_current','海氷')]):
 ax[0,0].bar(xs+(j-1)*.25,[r['cases'][l]['transport_metrics'][k] for l in labels],.25,color=colors[j],label=t)
ax[0,0].set_ylabel('最大流速 m/s');ax[0,0].legend()
for a,key,title,unit in zip([ax[0,1],ax[1,0],ax[1,1]],['max_height','net_TOA_Wm2','land_rain_mm'],['自由表面最大変位','大気上端純放射','陸上降水量'],['m','W/m²','mm/計算期間']):
 labs=list(r['R04_to_R05']);x=np.arange(len(labs));a.bar(x-.18,[r['R04_to_R05'][k][key]['old'] for k in labs],.36,label='R04',color='#627fab');a.bar(x+.18,[r['R04_to_R05'][k][key]['new'] for k in labs],.36,label='R05',color='#d18b38');a.set_xticks(x,labs,rotation=25);a.set_title(title);a.set_ylabel(unit);a.grid(axis='y',alpha=.2);a.legend()
ax[0,0].set_xticks(xs,labels,rotation=35,fontsize=8);ax[0,0].grid(axis='y',alpha=.2)
fig.supxlabel('固定参照層の縮約計算。独立速度・熱台帳は実海洋の認定ではない。',fontsize=10)
fig.savefig(P/'LIVS-R05-全球比較.png',dpi=120);plt.close(fig)
if 'ANNUAL10' in r['R04_to_R05']:
 rows=list(csv.DictReader((P/'island-screening.tsv').open(),delimiter='\t'))
 past=list(csv.DictReader((P.parent/'livs-physical-climate-r04/island-screening.tsv').open(),delimiter='\t'))
 fig,ax=plt.subplots(2,1,figsize=(8,6),layout='constrained');fig.suptitle('南凪本島｜365日試算・目標との比較')
 for a,key,target,unit in zip(ax,['air_C','rain_mm'],['target_month_air_C','target_month_rain_mm'],['℃','mm/月']):
  rr=[v for v in rows if v['case']=='ANNUAL10' and v['island']=='南凪本島'];pp=[v for v in past if v['case']=='ANNUAL10' and v['island']=='南凪本島'];nm=[v for v in rows if v['case']=='ANNUAL_NOMIX10' and v['island']=='南凪本島']
  m=np.arange(1,13);a.plot(m,[float(v[target]) for v in rr],color='#238044',label='固定目標',marker='o');a.plot(m,[float(v[key]) for v in pp],color='#627fab',label='R04',marker='.');a.plot(m,[float(v[key]) for v in rr],color='#d18b38',label='R05',marker='o')
  if len(nm)==12:a.plot(m,[float(v[key]) for v in nm],color='#925ca3',label='R05 追加熱交換なし',ls='--')
  a.set_xticks(m);a.set_ylabel(unit);a.legend();a.grid(alpha=.25)
 fig.supxlabel('10×20格子の一次試算。島の気候は未認定。');fig.savefig(P/'LIVS-R05-南凪365日比較.png',dpi=120);plt.close(fig)
