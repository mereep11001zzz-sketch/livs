import csv, pathlib, gzip, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
rows=list(csv.DictReader(open(p/'country-177-conditions.csv')))[-5:]
s=list(csv.DictReader(open(p/'new-five-footprint-sensitivity.csv')))
fig,ax=plt.subplots(1,2,figsize=(12,5.6),gridspec_kw={'width_ratios':[1,1.2]})
for i,r in enumerate(rows):
    ids=r['country_id']; name=r['livs_name']; a=int(r['total_design_land_cells']); x=[int(r['C_screen6_cells'])/a*100,int(r['Hstrict_screen6_cells'])/a*100]
    ax[0].barh(i-.15,x[0],.29,color='#b79d6b',label='W108 C' if i==0 else None)
    ax[0].barh(i+.15,x[1],.29,color='#507f83',label='W120 Hstrict' if i==0 else None)
    for j,f in enumerate(['0.02','0.1','1.0']):
        q=next(z for z in s if z['country_id']==ids and z['available_fraction']==f); allocated=int(q['allocated_urban'])+int(q['allocated_rural']); total=int(r['migration_candidate_total'])
        ax[1].barh(i+(j-1)*.23,allocated/total*100,.21,color=['#c9ac7d','#527f99','#76a589'][j],label= ['2%','10%','100%'][j] if i==0 else None)
        if allocated!=total:ax[1].text(allocated/total*100+.9,i+(j-1)*.23,f'{total-allocated:,}人不足',va='center',fontsize=8)
for a in ax:
    a.set_yticks(range(5),[r['livs_name']+'\n'+r['real_model'] for r in rows],fontsize=9)
    a.invert_yaxis();a.grid(axis='x',alpha=.2);a.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=3,frameon=False)
ax[0].set_xlim(0,105);ax[0].set_xlabel('陸地セルのうち標高差6%以下 (%)')
ax[1].set_xlim(0,125);ax[1].set_xlabel('比較人口枠のうち条件付き配置が成立 (%)')
fig.suptitle('WORLD131｜新5国の地形と居住用地の比較',fontsize=18,fontweight='bold')
fig.text(.5,.035,'粗い標高差と仮の面積係数だけの検証。農地・水・供給・都市・道路の実容量は未確認。',ha='center',fontsize=10)
fig.tight_layout(rect=[0,.09,1,.92]);fig.savefig(p/'LIVS-WORLD131-new-five.png',dpi=150);plt.close(fig)
