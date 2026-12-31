import numpy as np,csv,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams['axes.unicode_minus']=False
r=json.loads((P/'comparison.json').read_text())
fig,ax=plt.subplots(2,2,figsize=(9,7),layout='constrained')
fig.suptitle('LIVS R04｜全球連成試算の同条件比較')
for a,key,title,unit in zip(ax.ravel(),['max_current','max_height','net_TOA_Wm2','land_rain_mm'],['海面流速（R03混合層/R04全水柱）','自由表面の最大変位','大気上端の純放射','陸上降水量'],['m/s','m','W/m²','mm/計算期間']):
 labels=list(r['R03_to_R04']);x=np.arange(len(labels));a.bar(x-.18,[r['R03_to_R04'][k][key]['old'] for k in labels],.36,label='R03',color='#627fab')
 a.bar(x+.18,[r['R03_to_R04'][k][key]['new'] for k in labels],.36,label='R04',color='#d18b38')
 a.set_title(title);a.set_ylabel(unit);a.set_xticks(x,labels,rotation=25);a.grid(axis='y',alpha=.2);a.legend()
fig.supxlabel('R04の流速は深度平均。表層流と同じ量ではない。物理的な合格ではない。',fontsize=10)
fig.savefig(P/'LIVS-R04-全球比較.png',dpi=120);plt.close(fig)
if 'ANNUAL10' in r['R03_to_R04']:
 rows=list(csv.DictReader((P/'island-screening.tsv').open(),delimiter='\t'))
 past=list(csv.DictReader((P.parent/'livs-physical-climate-r03/island-screening.tsv').open(),delimiter='\t'))
 fig,ax=plt.subplots(2,1,figsize=(8,6),layout='constrained');fig.suptitle('南凪本島｜365日試算・目標との比較')
 for a,key,target,unit in zip(ax,['air_C','rain_mm'],['target_month_air_C','target_month_rain_mm'],['℃','mm/月']):
  rr=[v for v in rows if v['case']=='ANNUAL10' and v['island']=='南凪本島'];pp=[v for v in past if v['case']=='ANNUAL10' and v['island']=='南凪本島']
  m=np.arange(1,13);a.plot(m,[float(v[target]) for v in rr],color='#238044',label='固定目標',marker='o');a.plot(m,[float(v[key]) for v in pp],color='#627fab',label='R03',marker='.');a.plot(m,[float(v[key]) for v in rr],color='#d18b38',label='R04',marker='o')
  a.set_xticks(m);a.set_ylabel(unit);a.legend();a.grid(alpha=.25)
 fig.supxlabel('10×20格子の一次試算。島の気候は未認定。');fig.savefig(P/'LIVS-R04-南凪365日比較.png',dpi=120);plt.close(fig)
