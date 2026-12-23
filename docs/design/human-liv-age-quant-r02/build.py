from pathlib import Path
import csv,json,math,os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=Path(__file__).parent
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(f)
plt.rcParams['font.family']=font_manager.FontProperties(fname=f).get_name()
def rows(n):
    with (p/n).open() as f:return list(csv.DictReader(f))
s=rows('who-stature.csv');h=rows('who-head.csv');ad=rows('nhanes-adult.csv');limb=rows('nhanes-child-limbs.csv')
def get(rows,sex,key,val):
    return next(r for r in rows if r['sex']==sex and r[key]==str(val))
checks={}
checks['unique_stature_keys']=len({(r['sex'],r['month'],r['method']) for r in s})==len(s)
checks['ranges_ordered']=all(float(r['lower_2sd_cm'])<float(r['median_cm'])<float(r['upper_2sd_cm']) for r in s) and all(float(r['p3_cm'])<float(r['p50_cm'])<float(r['p97_cm']) for r in h)
checks['measurement_boundary']=all(math.isclose(float(get([r for r in s if r['method']=='length'],sex,'month',24)['median_cm'])-float(get([r for r in s if r['method']=='height'],sex,'month',24)['median_cm']),.7,abs_tol=1e-9) for sex in 'MF')
checks['missing_leg_not_zero']=all(r['upper_leg_p50_cm']=='' for r in limb if r['age_group'] in ('6-8 months','3 years'))
out=[]
for sex,canon in [('M',1800),('F',1700)]:
    # comparison fixture only, map standing reference to chosen adult design size
    ref=float(get(s,sex,'month',228)['median_cm'])
    def scale(v):return canon*v/ref
    ra=[r for r in s if r['sex']==sex and r['method']=='height']; xx=np.array([float(r['month']) for r in ra]); yy=np.array([float(r['median_cm']) for r in ra])
    samples=np.interp(np.arange(24,229),xx,yy)
    checks['monotone_fixture_'+sex]=bool(np.all(np.diff(samples)>=0))
    checks['adult_anchor_'+sex]=math.isclose(scale(samples[-1]),canon)
    for month in [24,36,60,96,180,228]:
        q=get(ra,sex,'month',month);out.append(dict(sex=sex,month=month,method='height',reference_cm=q['median_cm'],illustrative_mm=round(scale(float(q['median_cm'])),3),status='synthetic_height_anchor_only'))
    h0=float(get(h,sex,'month',0)['p50_cm']);h60=float(get(h,sex,'month',60)['p50_cm'])
    l0=float(get(s,sex,'month',0)['median_cm']);l60=float(get(s,sex,'month',60)['median_cm'])
    checks['head_not_uniform_scaled_'+sex]=not math.isclose(h60/h0,l60/l0,rel_tol=.01)
    adult=get(ad,sex,'age_group','20-29')
    older=get(ad,sex,'age_group','80+')
    checks['adult_cross_section_not_bone_rule_'+sex]=abs(float(adult['upper_arm_p50_cm'])-float(older['upper_arm_p50_cm']))<abs(float(adult['stature_p50_cm'])-float(older['stature_p50_cm']))
# event clock fixture is exact integer ticks, not real physiology
def advance(st,to,speed):
    assert to>=st['time']
    return {'id':st['id'],'time':to,'age_ticks':st['age_ticks']+(to-st['time'])*speed}
st={'id':'demo','time':0,'age_ticks':120}
a=advance(st,56,2); b=advance(advance(st,28,2),56,2)
checks['clock_split']=a==b
checks['clock_repeat']=advance(a,56,2)==a
checks['clock_save']=advance(json.loads(json.dumps(a)),70,2)==advance(a,70,2)
assert all(checks.values())
with (p/'height-fixture.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows(out)
(p/'checks.json').write_text(json.dumps({'checks':checks,'scope':'reference-table consistency and synthetic height/clock only','adult_anchors_mm':{'M':1800,'F':1700},'no_3d_or_game_test':True},ensure_ascii=False,indent=2))
colors={'M':'#4a7693','F':'#c17b64'}
fig,axs=plt.subplots(3,1,figsize=(11,11),dpi=125,facecolor='#f8f7f4',gridspec_kw={'height_ratios':[1.1,1,1]})
fig.subplots_adjust(left=.12,right=.94,top=.87,bottom=.10,hspace=.58)
fig.text(.07,.96,'LIVS | 年齢と身体の成長を分けて設計',fontsize=24,weight='bold',color='#142838')
fig.text(.07,.925,'WHOの身長・体長と頭囲、NHANES成人の横断計測。原画の寸法や個人の成長曲線ではない。',fontsize=11,color='#415467')
for sex in 'MF':
    color=colors[sex];lab='男性資料' if sex=='M' else '女性資料'
    for m,sty in [('length','--'),('height','-')]:
        t=[r for r in s if r['sex']==sex and r['method']==m]
        x=np.array([float(r['month'])/12 for r in t]);y=[float(r['median_cm']) for r in t]
        axs[0].plot(x,y,sty+'o',color=color,label=lab+('（臥位体長）' if m=='length' else '（立位身長）'),markersize=4)
        axs[0].fill_between(x,[float(r['lower_2sd_cm']) for r in t],[float(r['upper_2sd_cm']) for r in t],color=color,alpha=.12)
    t=[r for r in h if r['sex']==sex]
    xx=[float(r['month']) for r in t]; yy=[float(r['p50_cm']) for r in t]
    axs[1].plot(xx,yy,'-o',color=color,label=lab,markersize=4);axs[1].fill_between(xx,[float(r['p3_cm']) for r in t],[float(r['p97_cm']) for r in t],alpha=.12,color=color)
    t=[r for r in ad if r['sex']==sex]
    xs=np.arange(len(t));base=float(t[0]['stature_p50_cm'])
    axs[2].plot(xs,[100*float(r['stature_p50_cm'])/base for r in t],'-o',label=lab+' 身長',color=color)
    base=float(t[0]['upper_arm_p50_cm']);axs[2].plot(xs,[100*float(r['upper_arm_p50_cm'])/base for r in t],'--s',color=color,label=lab+' 上腕外部寸法',markersize=4)
axs[0].set_title('01 | 子どもの体長・身長（中央値と±2SD）',loc='left',weight='bold');axs[0].set_xlabel('年齢（歳）');axs[0].set_ylabel('cm');axs[0].legend(ncol=2,loc='lower right',fontsize=9,frameon=False);axs[0].set_xticks([0,2,5,8,12,15,19])
axs[1].set_title('02 | 頭囲は体長と同じ倍率では成長しない（中央値とP3–P97）',loc='left',weight='bold');axs[1].set_xlabel('月齢');axs[1].set_ylabel('cm');axs[1].legend(frameon=False,loc='lower right')
axs[2].set_title('03 | 成人の身長と上腕の外部計測：20–29歳群を100とした比較',loc='left',weight='bold');axs[2].set_xticks(range(7),['20–29','30–39','40–49','50–59','60–69','70–79','80+']);axs[2].set_ylabel('比較指数');axs[2].legend(ncol=2,fontsize=9,frameon=False,loc='lower left')
for ax in axs:ax.set_facecolor('white');ax.spines[['top','right']].set_visible(False);ax.grid(alpha=.18)
fig.text(.07,.04,'出典：WHO 2006/2007、NHANES 2015–18 表9,11,25,26。成人は同一人物の縦断ではない。',fontsize=9,color='#415467')
fig.savefig(p/'growth-evidence.png',bbox_inches='tight');plt.close(fig)
print(sum(checks.values()),len(checks))
