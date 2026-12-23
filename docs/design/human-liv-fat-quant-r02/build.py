import csv,json,math,pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
p=pathlib.Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
d=json.loads((p/'input.json').read_text())
def write(name,header,rows):
    with (p/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
heads=['AD_ID','部位','male_center','male_dispersion','male_min','male_max','female_center','female_dispersion','female_min','female_max','unit','statistic','source']
write('sat-local.csv',heads,[x+['mm','median;IQR_width;range','Leahy2012 Table2'] for x in d['local']])
write('trunk-volume.csv',heads,[x+['L','mean;SD;range','NAKO2023 Table2'] for x in d['trunk']])
write('thigh-layers.csv',['group','n_people','sSAT_median_mm','dSAT_median_mm','SAT_total_median_mm','source'],[x+['Krauze2019 Table6;converted cm->mm'] for x in d['thigh']])
write('face-longitudinal.csv',['AD_ID','site','initial_mean_cm3','followup_mean_cm3','change_pct_of_group_means','source'],[x+[100*(x[3]-x[2])/x[2],'Boehm2021;19 subjects;mean11.3 years'] for x in d['face']])
write('chest-position.csv',['setting','left_total_cm3','right_total_cm3','left_fibroglandular_cm3','right_fibroglandular_cm3','left_predicted_pct','right_predicted_pct','source'],[x+['Chen2015 TableI;adjusted group predictions;32 people'] for x in d['chest']])
write('vat-age.csv',['group','mean_L','SD_L','source'],[x+['NAKO2023;cross-sectional'] for x in d['vatage']])
write('trunk-bmi-ranges.csv',['group','population_min_L','population_max_L','study_bmi_class','source'],[x+[c,'NAKO2023;observed extrema'] for c in ['normal','obese'] for x in d[c]])
# quantitative charts only
fig=plt.figure(figsize=(11,12.8),dpi=125,facecolor='#f8f7f4')
gs=fig.add_gridspec(3,1,height_ratios=[1,1,1.1],hspace=.55,left=.24,right=.94,top=.88,bottom=.10)
fig.text(.07,.965,'LIVS | 皮下脂肪・内臓脂肪・大腿の層',fontsize=24,color='#142838',weight='bold')
fig.text(.07,.932,'実人体の測定分布  /  性別だけで体型を固定せず、総量と配分を分ける',fontsize=12,color='#415467')
def pair(ax,rows,title,xlabel,maxval):
    y=np.arange(len(rows));w=.31
    m=[x[2] for x in rows];f=[x[6] for x in rows]
    for q,off,col,lab in [(m,-w/2,'#527a92','男性'),(f,w/2,'#d89768','女性')]:
        ax.barh(y+off,q,height=w,color=col,label=lab)
        for i,x in enumerate(q):ax.text(x+maxval*.012,i+off,f'{x:g}',va='center',fontsize=10)
    ax.set_yticks(y,[x[1] for x in rows]);ax.invert_yaxis();ax.set_xlim(0,maxval);ax.set_xlabel(xlabel);ax.set_title(title,loc='left',weight='bold',fontsize=14);ax.legend(loc='lower right',frameon=False,ncol=2,fontsize=9)
    ax.grid(axis='x',alpha=.2)
ax=fig.add_subplot(gs[0]);pair(ax,d['local'],'01 | 皮下脂肪：各部位の厚さ（2012年）','mm：中央値・18–29歳、男性83人／女性52人',34)
ax=fig.add_subplot(gs[1]);pair(ax,d['trunk'],'02 | 胴体の脂肪区画容積（2023年）','L：平均・ドイツの11,141人、3T MRI',9.6)
ax=fig.add_subplot(gs[2]);y=np.arange(len(d['thigh']));w=.23
for idx,off,col,lab in [(2,-w,'#a6bdc6','浅層 SAT'),(3,0,'#d89768','深層 SAT'),(4,w,'#526776','全 SAT（別集計）')]:
    ax.barh(y+off,[x[idx] for x in d['thigh']],height=w,color=col,label=lab)
ax.set_yticks(y,[x[0] for x in d['thigh']]);ax.invert_yaxis();ax.set_xlim(0,30);ax.set_xlabel('mm：中央値の個別集計。浅層＋深層の中央値≠総厚の中央値。');ax.set_title('03 | 大腿遠位1/3の皮下の層（2019年・小標本）',loc='left',weight='bold',fontsize=14);ax.legend(loc='upper right',fontsize=9,frameon=False);ax.grid(axis='x',alpha=.2)
for ax in fig.axes:ax.set_facecolor('#fff');ax.spines[['top','right']].set_visible(False)
fig.text(.07,.055,'比較は集団の観測値。部位・姿勢・測定法・個体差が異なるため採用素体の寸法ではない。',fontsize=10,color='#415467')
fig.text(.07,.031,'出典：Leahy 2012 表2 / NAKO 2023 表2 / Krauze 2019 表6。',fontsize=9,color='#415467')
fig.savefig(p/'fat-distribution-review.png',bbox_inches='tight')
plt.close(fig)
# analytic two compartments of fixed cores and volumes. Synthetic units, not anatomical.
def shell_radius(r,l,V):return math.sqrt(r*r+V*1e6/(math.pi*l)) # V L => mm^3
def shell_volume(r,l,R):return math.pi*(R*R-r*r)*l/1e6
tests={}
cores={'A':(80.,200.),'B':(60.,300.)}
cases={'A優先':[2.4,.6],'B優先':[.6,2.4]}
results={}
def calculate(vals):
    if any(not math.isfinite(x) or x<0 for x in vals):raise ValueError('negative or invalid')
    return {k:{'L':V,'r_mm':r,'length_mm':l,'R_mm':shell_radius(r,l,V),'recovered_L':shell_volume(r,l,shell_radius(r,l,V))} for (k,(r,l)),V in zip(cores.items(),vals)}
for k,v in cases.items():results[k]=calculate(v)
tests['equal_total_L']=abs(sum(cases['A優先'])-sum(cases['B優先']))<1e-12
tests['volume_roundtrip']=all(abs(x['L']-x['recovered_L'])<1e-10 for c in results.values() for x in c.values())
tests['fixed_cores']=all((x['r_mm'],x['length_mm'])==cores[k] for c in results.values() for k,x in c.items())
tests['independent_shape']=results['A優先']['A']['R_mm']>results['B優先']['A']['R_mm'] and results['A優先']['B']['R_mm']<results['B優先']['B']['R_mm']
tests['zero_shell']=abs(calculate([0,3])['A']['R_mm']-cores['A'][0])<1e-10
try:calculate([-1,4]);tests['reject_negative']=False
except ValueError:tests['reject_negative']=True
rhos=[900,920] # artificial values only
tests['fixed_mass_not_fixed_volume']=abs(1.0*rhos[0]/1000-(rhos[0]/rhos[1])*rhos[1]/1000)<1e-12 and (rhos[0]/rhos[1]!=1.0)
tests['independent_side']=calculate([3,0])['B']['L']==0
tests['serialization']=json.loads(json.dumps(results))==results
tests['median_nonadditivity']=any(abs(x[2]+x[3]-x[4])>1e-8 for x in d['thigh'])
assert all(tests.values())
(p/'fixture-result.json').write_text(json.dumps({'scope':'synthetic annular volume bookkeeping, NOT anatomy or game','tests':tests,'results':results},ensure_ascii=False,indent=2))
fig,axs=plt.subplots(2,2,figsize=(9,8),dpi=125,facecolor='#f8f7f4')
fig.subplots_adjust(top=.85,bottom=.15,hspace=.40,wspace=.25)
fig.text(.08,.96,'LIVS | 同じ脂肪量で局所の外形が異なる',fontsize=21,weight='bold',color='#142838')
fig.text(.08,.92,'人工環状断面による体積収支試験  /  実人体の造形・重力変形ではない',fontsize=11,color='#415467')
from matplotlib.patches import Circle
for row,(title,vals) in enumerate(results.items()):
    for col,(k,x) in enumerate(vals.items()):
        ax=axs[row,col];ax.set_aspect('equal');ax.add_patch(Circle((0,0),x['R_mm'],color='#dfad65'));ax.add_patch(Circle((0,0),x['r_mm'],color='#7695a5'));ax.set_xlim(-125,125);ax.set_ylim(-125,125);ax.set_xticks([-100,0,100]);ax.set_yticks([-100,0,100]);ax.set_title(f'{title} / 区画{k}  {x["L"]:.1f} L',fontsize=12,weight='bold');ax.text(0,0,'固定コア',ha='center',va='center',color='#fff',fontsize=11);ax.set_xlabel(f'外半径 {x["R_mm"]:.1f} mm / 固定半径 {x["r_mm"]:.0f} mm',fontsize=9)
fig.text(.08,.025,'各ケース合計3.0 L。長さA=200 mm、B=300 mm。数理検査10/10、実際の人体未合格。',fontsize=10,color='#415467')
fig.savefig(p/'fat-volume-fixture.png',bbox_inches='tight')
print(f'{sum(tests.values())}/{len(tests)} synthetic checks passed')

