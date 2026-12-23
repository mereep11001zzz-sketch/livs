import csv,json, pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
p=pathlib.Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
d=json.loads((p/'input.json').read_text())
def csvwrite(name,header,rows):
    with (p/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
csvwrite('skin-facial-hfus.csv',['skin_ref','site_ja','n_measurements','median_um','iqr_um','median_mm','iqr_mm','source','status'],[[a,b,n,m,q,m/1000,q/1000,'K2025_Table1','reference_not_Liv_measurement'] for a,b,n,m,q in d['hf']])
ages=['0–33','33–40','40–54','54–73']
csvwrite('skin-facial-age.csv',['site','paper_age_bin','n_measurements','median_um','IQR_um','source'],[[s,age,*v,'K2025_Table3'] for s,vals in d['age'] for age,v in zip(ages,vals)])
csvwrite('skin-facial-layers.csv',['skin_ref','site_ja','male_total_mm','male_epidermis_mm','male_dermis_mm','female_total_mm','female_epidermis_mm','female_dermis_mm','source'],[a+['J2023_Table3'] for a in d['jeong']])
csvwrite('skin-body-groups.csv',['skin_refs','site_group','quantity','low_um','high_um','source','limitation'],d['group'])
fig=plt.figure(figsize=(11,14),dpi=130,facecolor='#f8f7f4')
gs=fig.add_gridspec(3,1,height_ratios=[1.45,1.05,.85],hspace=.47,left=.23,right=.94,top=.91,bottom=.09)
fig.text(.075,.965,'LIVS  |  皮膚厚の局所差・加齢・性別比較',fontsize=23,weight='bold',color='#142838')
fig.text(.075,.938,'実人体の測定を造形設計に接続  /  3Dの実測値でも採用画でもない',fontsize=12,color='#415467')
ax=fig.add_subplot(gs[0]);rows=sorted(d['hf'],key=lambda x:x[3])
for i,(sk,site,n,mu,iqr) in enumerate(rows):
    col='#527a92' if sk not in ['SK05','SK06','SK08'] else ('#dc9654' if sk=='SK08' else '#829e80')
    ax.barh(i,mu/1000,color=col,height=.78)
    ax.text(mu/1000+.035,i,f'{mu/1000:.3f}',va='center',fontsize=8.5)
ax.set_yticks(range(len(rows)),[x[1] for x in rows],fontsize=9);ax.invert_yaxis();ax.set_xlim(0,2.21);ax.set_xlabel('皮膚全厚 mm（75 MHz超音波・女性45人の測定中央値）',fontsize=10);ax.set_title('01  |  部位による皮膚厚の違い（2025年）',loc='left',fontsize=14,weight='bold')
ax.grid(axis='x',alpha=.2)
ax2=fig.add_subplot(gs[1]);a=d['jeong'];y=np.arange(len(a));w=.32
for off,ep,de,color in [(-w/2,[i[3] for i in a],[i[4] for i in a],'#527a92'),(w/2,[i[6] for i in a],[i[7] for i in a],'#d89768')]:
    ax2.barh(y+off,ep,height=w,color=color,alpha=.46)
    ax2.barh(y+off,de,left=ep,height=w,color=color)
ax2.set_yticks(y,[i[1] for i in a],fontsize=10);ax2.invert_yaxis();ax2.set_xlim(0,2.05);ax2.set_xlabel('皮膚厚 mm（淡色＝表皮、濃色＝真皮）',fontsize=10);ax2.set_title('02  |  層別・男女別の平均（2023年、男性21人・女性78人）',loc='left',fontsize=14,weight='bold');ax2.grid(axis='x',alpha=.2)
from matplotlib.patches import Patch
ax2.legend(handles=[Patch(color='#527a92',label='男性'),Patch(color='#d89768',label='女性')],loc='lower right',fontsize=9,frameon=False)
ax3=fig.add_subplot(gs[2]);colors=['#829e80','#527a92','#dc9654','#a17ea4']
for (s,vals),c in zip(d['age'],colors):ax3.plot(range(4),[v[1]/1000 for v in vals],marker='o',color=c,label=s,linewidth=2)
ax3.set_xticks(range(4),ages);ax3.set_ylim(0.35,2.23);ax3.set_ylabel('中央値 mm');ax3.set_title('03  |  部位別の年齢群比較（2025年）',loc='left',fontsize=14,weight='bold');ax3.legend(ncol=2,fontsize=9,loc='upper left',frameon=False);ax3.grid(alpha=.2)
fig.text(.075,.051,'注：年齢群は原著表記。横断的調査のため同一人物の加齢曲線ではない。',fontsize=10,color='#415467')
fig.text(.075,.031,'出典：J Clin Med 2025, 14:8401 (表1・3) / Skin Res Technol 2023, e13426 (表3)',fontsize=9,color='#415467')
for ax in [ax,ax2,ax3]:ax.set_facecolor('#ffffff');ax.spines[['right','top']].set_visible(False)
fig.savefig(p/'skin-thickness-comparison.png',bbox_inches='tight',dpi=130)
plt.close(fig)
# Numerical bookkeeping, not physics/physiology.
assert all(0<r[3]/1000<3.2 and r[4]>0 for r in d['hf'])
assert len(d['hf'])==23 and len({r[1] for r in d['hf']})==23
assert all(abs(r[2]-r[3]-r[4])<=0.0011 and abs(r[5]-r[6]-r[7])<=0.0011 for r in d['jeong'])
assert len(d['age'])==4 and all(len(v)==4 for s,v in d['age'])
assert all(r[3]<=r[4] for r in d['group'])
print('5/5 data consistency checks, no anatomy or game pass')

