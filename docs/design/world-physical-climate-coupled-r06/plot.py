import numpy as np,csv,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).resolve().parent;plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams['axes.unicode_minus']=False
r=json.loads((P/'comparison.json').read_text());diag=json.loads((P/'annual-zone-diagnostic.json').read_text())['rows']
labels=[('R05','基準R05'),('R06 band','R06 2帯'),('R06 grey','R06 灰色'),('R06 smallK','R06 小拡散')]
colors=['#627fab','#d18b38','#6aa4a5','#925ca3']
fig,ax=plt.subplots(2,2,figsize=(9,7),layout='constrained');fig.suptitle('LIVS R06｜鉛直大気・放射・水平拡散の年間対照')
zones=['north cap','tropics','south cap'];xs=np.arange(3)
for a,key,title,unit in zip(ax.ravel(),['air_C','sea_annual_C','net_TOA_Wm2','column_vapor_kgm2'],['下層代表気温（層の定義は変更）','海水温','純放射収支','全層水蒸気'],['℃','℃','W/m²','kg/m²']):
 for j,((name,lab),color) in enumerate(zip(labels,colors)):
  rr=[next((v for v in diag if v['version']==name and v['zone']==z),None) for z in zones]
  if all(v is not None and v[key] is not None for v in rr):a.bar(xs+(j-1.5)*.2,[v[key] for v in rr],.2,color=color,label=lab)
 a.set_title(title);a.set_ylabel(unit);a.set_xticks(xs,['北高緯度','熱帯','南高緯度']);a.grid(axis='y',alpha=.2);a.legend(fontsize=8)
fig.supxlabel('10×20格子・未校正の縮約モデル。地域気候は未認定。',fontsize=10)
fig.savefig(P/'LIVS-R06-全球年間比較.png',dpi=120);plt.close(fig)
rows=list(csv.DictReader((P/'island-screening.tsv').open(),delimiter='\t'));past=list(csv.DictReader((P.parent/'livs-physical-climate-r05/island-screening.tsv').open(),delimiter='\t'))
candidate=[v for v in rows if v['case']=='ANNUAL10' and v['island']=='南凪本島']
if len(candidate)==12:
 fig,ax=plt.subplots(2,1,figsize=(8,6),layout='constrained');fig.suptitle('南凪本島｜365日気候の対照')
 for a,key,target,unit in zip(ax,['air_C','rain_mm'],['target_month_air_C','target_month_rain_mm'],['℃','mm/月']):
  mo=np.arange(1,13);a.plot(mo,[float(v[target]) for v in candidate],color='#238044',label='固定目標',marker='o')
  for j,(data,case,lab) in enumerate([(past,'ANNUAL10','R05'),(rows,'ANNUAL10','R06 2帯'),(rows,'ANNUAL_GREY10','R06 灰色'),(rows,'ANNUAL_SMALLK10','R06 小拡散')]):
   rr=[v for v in data if v['case']==case and v['island']=='南凪本島']
   if len(rr)==12:a.plot(mo,[float(v[key]) for v in rr],label=lab,color=colors[j],marker='.' if j<2 else None,ls='-' if j<2 else '--')
  a.set_xticks(mo);a.set_ylabel(unit);a.legend(fontsize=8);a.grid(alpha=.25)
 fig.supxlabel('下層代表気温からの暫定地形補正。地上2m気温ではない。');fig.savefig(P/'LIVS-R06-南凪365日比較.png',dpi=120);plt.close(fig)
