import copy,csv,json,pathlib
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
write('growth.csv',['site','growth_mm_day','SD','n_persons_if_verified','source','context'],d['growth'])
write('scalp.csv',['site','hair_cm2_mean','hair_cm2_SD','shaft_diameter_mm_mean','diameter_SD','follicle_units_cm2_mean','units_SD','vellus_pct_mean','vellus_SD','source'],[x+['Hu2022 Table1, n=23'] for x in d['scalp']])
write('method-difference.csv',['quantity','unit','trichoscopy_mean','trichoscopy_SD','histology_mean','histology_SD','source'],[x+['Hu2022 Table2, occipital'] for x in d['occipital']])
write('curl.csv',['quantity','unit','mean_or_ratio','SD_if_given','min','max','source','context'],d['curl'])
write('hair-cycle.csv',['site','quantity','value','SD','source'],d['cycle'])
def init(root='head-001',rate=350):
    return dict(root=root,generation=0,rate=rate,phase='growing',day=0,events=[],segments=[dict(length_um=100000,base='natural',dye=None,curl='natural')],temp=dict(wet=False,bedhead=False,sweat=False))
def length(h):return sum(s['length_um'] for s in h['segments'])
def advance(h,day):
    if day<h['day']:raise ValueError('past')
    dt=day-h['day'];h['day']=day
    if dt and h['phase']=='growing':
        n=dict(length_um=dt*h['rate'],base='natural',dye=None,curl='natural')
        if h['segments'] and all(h['segments'][0][k]==n[k] for k in ['base','dye','curl']):h['segments'][0]['length_um']+=n['length_um']
        else:h['segments'].insert(0,n)
def split(h,pos):
    if not 0<=pos<=length(h):raise ValueError('range')
    q=0
    for i,s in enumerate(h['segments']):
        e=q+s['length_um']
        if q<pos<e:
            a,b=copy.deepcopy(s),copy.deepcopy(s);a['length_um']=pos-q;b['length_um']=e-pos;h['segments'][i:i+1]=[a,b];return
        q=e
def apply(h,kind,eid,day,**args):
    if eid in h['events']:return
    c=copy.deepcopy(h);advance(c,day)
    if kind=='cut':
        target=args['target'];split(c,target);q=0;kept=[]
        for x in c['segments']:
            q+=x['length_um']
            if q<=target:kept.append(x)
        c['segments']=kept
    elif kind=='treat':
        a,b=args['start'],args['end']
        if not 0<=a<b<=length(c):raise ValueError('range')
        split(c,a);split(c,b);q=0
        for x in c['segments']:
            e=q+x['length_um']
            if q>=a and e<=b:x.update(args['changes'])
            q=e
    elif kind=='fade':
        for x in c['segments']:x['dye']=None
    elif kind=='temporary':c['temp'].update(args['changes'])
    elif kind=='shed':c['segments']=[];c['generation']+=1;c['phase']='resting'
    elif kind=='resume':c['phase']='growing'
    else:raise ValueError('unknown')
    c['events'].append(eid);h.clear();h.update(c)
snap=copy.deepcopy;h=init();frames=[('開始',snap(h))]
apply(h,'treat','1',0,start=0,end=100000,changes={'base':'lightened','dye':'colorA','curl':'treated'});frames.append(('施術後',snap(h)))
advance(h,14);frames.append(('14日後',snap(h)));apply(h,'cut','2',14,target=65000);frames.append(('カット後',snap(h)));apply(h,'fade','3',28);frames.append(('28日後・退色',snap(h)))
tests={}
tests['root_growth']=frames[2][1]['segments'][0]['length_um']==4900 and frames[2][1]['segments'][0]['base']=='natural'
tests['treated_shift']=frames[2][1]['segments'][1]['length_um']==100000 and frames[2][1]['segments'][1]['curl']=='treated'
tests['tip_cut_exact']=length(frames[3][1])==65000 and frames[3][1]['segments'][0]['length_um']==4900
tests['fade_base']=h['segments'][-1]['base']=='lightened' and h['segments'][-1]['dye'] is None
tests['curl_independent']=h['segments'][-1]['curl']=='treated'
s=snap(h);apply(h,'fade','3',28);tests['event_idempotence']=s==h
advance(h,28);tests['no_double_time']=s==h
saved=json.loads(json.dumps(h));advance(saved,30);r=snap(h);advance(r,30);tests['save_reload']=saved==r
apply(h,'temporary','4',28,changes={'wet':True,'bedhead':True});tests['temporary_not_permanent']=h['segments']==s['segments']
apply(h,'temporary','5',28,changes={'wet':False,'bedhead':False});tests['temporary_restore']=h['temp']==s['temp']
body=init('body-001',160);advance(body,14);tests['different_body_root']=length(body)==102240 and h['root']!=body['root']
bad=snap(h)
try:apply(h,'cut','bad',28,target=999999);tests['rejection_atomic']=False
except ValueError:tests['rejection_atomic']=h==bad
g=init();apply(g,'shed','s',1);advance(g,15);tests['resting_no_growth']=length(g)==0 and g['generation']==1
apply(g,'resume','r',15);advance(g,29);tests['new_generation_same_follicle']=length(g)==4900 and g['root']=='head-001' and g['generation']==1
tests['length_accounting']=all(length(f)>=0 and all(x['length_um']>0 for x in f['segments']) for _,f in frames)
assert all(tests.values())
(p/'fixture-result.json').write_text(json.dumps({'scope':'synthetic interval bookkeeping only','tests':tests,'frames':frames},ensure_ascii=False,indent=2))
fig,axs=plt.subplots(3,1,figsize=(10.7,11),dpi=125,facecolor='#f8f7f4',gridspec_kw={'height_ratios':[1.3,1,1]})
fig.subplots_adjust(left=.24,right=.93,top=.87,bottom=.10,hspace=.6)
fig.text(.07,.965,'LIVS | 毛の成長・密度・太さ',fontsize=24,weight='bold',color='#142838')
fig.text(.07,.93,'実測研究から独立したパラメータへ。頭髪と体毛を同じ成長率にしない。',fontsize=11,color='#415467')
def bars(ax,labels,vals,colors,limit,title,xlabel,fmt):
    y=np.arange(len(vals));ax.barh(y,vals,color=colors,height=.62);ax.invert_yaxis();ax.set_yticks(y,labels);ax.set_xlim(0,limit)
    for i,v in enumerate(vals):ax.text(v+limit*.012,i,fmt.format(v),va='center')
    ax.set_title(title,loc='left',fontsize=14,weight='bold');ax.set_xlabel(xlabel);ax.set_facecolor('#fff');ax.spines[['right','top']].set_visible(False);ax.grid(axis='x',alpha=.2)
bars(axs[0],[x[0] for x in d['growth']],[x[1] for x in d['growth']],['#537a92']*2+['#829e80']*3+['#da9763']*2,1.23,'01 | 毛の部位・集団別の成長速度','mm / 生理的な1日（ひげは3人のみ）','{:.2f}')
bars(axs[1],[x[0] for x in d['scalp']],[x[1] for x in d['scalp']],'#537a92',205,'02 | 頭皮4領域の可視毛密度（2022年）','本/cm²（生体の画像計測、23人）','{:.1f}')
bars(axs[2],[x[0] for x in d['scalp']],[x[3]*1000 for x in d['scalp']],'#d89768',90,'03 | 毛径（同研究の部位別平均）','μm（1μm = 0.001mm）','{:.0f}')
fig.text(.07,.045,'出典：PMID 11174131 / 7756157、Ishino 2004、Hu 2022 表1。集団の観測値で採用値ではない。',fontsize=9,color='#415467')
fig.savefig(p/'hair-measurements.png',bbox_inches='tight');plt.close(fig)
fig,ax=plt.subplots(figsize=(10,5.8),dpi=125,facecolor='#f8f7f4');fig.subplots_adjust(left=.28,right=.95,top=.80,bottom=.25)
fig.text(.06,.95,'LIVS | 毛根から伸び、毛先から切る',fontsize=24,weight='bold',color='#142838')
fig.text(.06,.895,'区間・色・脱色基底・クセの保存試験（人工例、実画像・物理ではない）',fontsize=11,color='#415467')
for i,(label,f) in enumerate(frames):
    q=0
    for x in f['segments']:
        l=x['length_um']/1000;color='#362f34' if x['base']=='natural' else ('#a4567a' if x['dye'] else '#d9bb70')
        ax.barh(i,l,left=q,color=color,height=.55)
        if l>=4:ax.text(q+l/2,i,f'{l:g}',ha='center',va='center',color='white' if color!='#d9bb70' else '#222',fontsize=9,weight='bold')
        q+=l
    ax.text(q+2,i,f'{q:g} mm',va='center',fontsize=10)
ax.set_yticks(range(len(frames)),[k for k,_ in frames]);ax.invert_yaxis();ax.set_xlim(0,122);ax.set_xlabel('毛根から毛先までの区間長 mm');ax.grid(axis='x',alpha=.2);ax.spines[['right','top']].set_visible(False)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color='#362f34',label='自然の根'),Patch(color='#a4567a',label='施術済み・染色'),Patch(color='#d9bb70',label='退色後・脱色基底保持')],loc='upper center',bbox_to_anchor=(.5,-.18),ncol=3,fontsize=8,frameon=False)
fig.text(.06,.035,'15/15 区間の数理検査。速度・色は人工例。ゲーム設定・毛物理は未確定。',fontsize=9,color='#415467')
fig.savefig(p/'hair-state-fixture.png',bbox_inches='tight')
print(f'{sum(tests.values())}/{len(tests)} data-state checks')

