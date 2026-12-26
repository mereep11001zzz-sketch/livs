from pathlib import Path
import csv,json,numpy as np,matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.colors import to_rgb
from PIL import Image
D=Path(__file__).resolve().parent;read=lambda n:json.loads((D/n).read_text())
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
f=np.load(D.parent/'world-food-r01/food-land-comparison.npz');x=np.load(D/'land-use-candidate.npz')
la=np.linspace(89.9,-89.9,650);lo=np.linspace(-179.94,179.94,1300)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1);g=a[np.ix_(iy,ix)]
valid=(g>0)&(g<173);base=np.zeros(g.shape+(3,),float);base[:]=to_rgb('#E4EAF0');base[g>0]=to_rgb('#EEEAE3')
forest=f['forest_context_survey_only'][np.ix_(iy,ix)];base[forest]=to_rgb('#D0E0CF')
# Candidate fractions, color dominant nonzero fraction but not full-cell use. Alpha encodes fraction.
uses=np.stack([(x['urban_footprint']+x['rural_footprint'])[np.ix_(iy,ix)],x['nonforest_crop'][np.ix_(iy,ix)]+x['nonforest_pasture'][np.ix_(iy,ix)],x['forest_history_conditional'][np.ix_(iy,ix)],x['restoration_candidate'][np.ix_(iy,ix)],x['protection_reservation'][np.ix_(iy,ix)]])
cols=['#B66A64','#CB9A3E','#9169A4','#49A198','#286756'];labels=['街・集落（点：都市）','非森林文脈の農畜産','森林文脈の条件付き調査','再生候補','保護取り置き']
dom=uses.argmax(axis=0);maxi=uses.max(axis=0)
b=base.copy()
for i,col in enumerate(cols):
 m=(dom==i)&(maxi>0)&valid;alpha=(maxi[m]/1000)[:,None];b[m]=b[m]*(1-alpha)+np.asarray(to_rgb(col))*alpha
# ancient context overlay separate; historical proximity only
hist=x['history_proximity_coarse'];h=hist[(iy//5)[:,None],(ix//5)[None,:]]/1000.;left=base.copy();m=valid
left[m]=left[m]*(1-h[m,None])+np.array(to_rgb('#B78452'))*h[m,None]
fig=plt.figure(figsize=(14,9.1),dpi=155,facecolor='#F5F4F0')
fig.text(.045,.95,'LIVS ｜ 潜在自然・歴史・現代土地利用',fontsize=23,fontweight='bold',color='#243849')
fig.text(.045,.911,'172国・人口5億を維持｜元セルの1/1000面積単位で候補用途を排他計算',fontsize=12,color='#596975')
for rect,p,title in [([.035,.51,.46,.355],left,'歴史近接の仮指標／森林文脈の既知範囲'),([.505,.51,.46,.355],b,'現代土地利用：最大候補用途・割合による濃淡')]:
 ax=fig.add_axes(rect);ax.imshow(p,extent=(-180,180,-90,90),aspect='auto');ax.set_title(title,fontsize=12,loc='left');ax.axis('off')
 if p is b:
  hubs=list(csv.DictReader(open(D.parent/'world-cities-r01/urban-centers.tsv'),delimiter='\t')); ax.scatter([float(h['longitude']) for h in hubs],[float(h['latitude']) for h in hubs],s=2.8,c='#B66A64',alpha=.7,linewidths=0)
 if p is left:ax.legend(handles=[Patch(fc='#D0E0CF',label='森林文脈（調査範囲）'),Patch(fc='#B78452',label='歴史近接が強い')],loc='lower center',bbox_to_anchor=(.5,-.12),ncol=2,fontsize=9,frameon=False)
 else:ax.legend(handles=[Patch(fc=c,label=l) for c,l in zip(cols,labels)],loc='lower center',bbox_to_anchor=(.5,-.16),ncol=3,fontsize=9,frameon=False)
ax=fig.add_axes([.10,.13,.35,.25],facecolor='#F5F4F0');ax.set_title('1人あたり面積条件を変えた比較',fontsize=12,loc='left')
s=read('land-use-sensitivity.json')['cases']
for i,(k,row) in enumerate(s.items()):
 v=row['allocated_km2']/1000;d=row['unmet_km2']/1000
 ax.barh(i,v,color='#4D9C9F',height=.6);ax.barh(i,d,left=v,color='#E1D3C2',height=.6)
 ax.text(v/2,i,f'{v:,.0f}',ha='center',va='center',color='white',fontsize=10)
 ax.text(v+d/2,i,f'{d:,.0f}',ha='center',va='center',color='#443C33',fontsize=10)
ax.set_yticks(range(3),['500m²','1,000m²','1,500m²']);ax.invert_yaxis();ax.set_xlim(0,790);ax.set_xlabel('千km²（面積要求の仮比較）');ax.spines[['top','right','left']].set_visible(False)
ax.legend(handles=[Patch(fc='#4D9C9F',label='候補割付'),Patch(fc='#E1D3C2',label='未達')],loc='upper center',bbox_to_anchor=(.5,-.24),ncol=2,frameon=False,fontsize=9)
ax=fig.add_axes([.59,.13,.35,.25],facecolor='#F5F4F0');ax.set_title('基準候補：農畜産・過去利用の調査内訳',fontsize=12,loc='left')
v=read('land-use-review.json');areas=v['areas_km2'];vals=[areas['nonforest_crop']/1000,areas['nonforest_pasture']/1000,areas['forest_history_conditional']/1000]
labels2=['栽培文脈','牧草文脈','森林文脈（条件付）']
ax.barh(range(3),vals,color=['#CB9A3E','#9F915F','#9169A4'],height=.56)
for i,val in enumerate(vals):ax.text(val+6,i,f'{val:,.0f}',va='center',fontsize=10)
ax.set_yticks(range(3),labels2);ax.invert_yaxis();ax.set_xlim(0,330);ax.set_xlabel('千km²（比較候補）');ax.spines[['top','right','left']].set_visible(False)
fig.text(.045,.025,'※ 推定的な候補レイヤー。未回収の全域自然グリッド・実地表・保護法・収穫量は未確定。森林の伐採・実農地の認定ではない。',fontsize=10,color='#596975')
path=D/'LIVS-WORLD-LAND-USE-01.png';fig.savefig(path,dpi=155);plt.close(fig);Image.open(path).convert('RGB').quantize(colors=256).save(path,optimize=True)
