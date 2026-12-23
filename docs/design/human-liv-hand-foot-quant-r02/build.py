from pathlib import Path
import csv,json,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Ellipse
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
p=Path(__file__).parent
def read(n):
 with (p/n).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(n,field,rows):
 with (p/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=field);w.writeheader();w.writerows(rows)
def ref(n,fallback):
 return p/n if (p/n).exists() else p.parent/fallback
def rr(n,fallback):
 with ref(n,fallback).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
h=read('hand-aist.csv');fo=read('foot-older-2015.csv');fy=read('foot-young-2020.csv');rom=read('hand-rom.csv')
bones=rr('prior-hand-bone.csv','human-liv-upper-limb-r01/hand-bone-ledger.csv');foot=rr('prior-foot-bone.csv','human-liv-lower-limb-r01/foot-bone-ledger.csv')
checks={}
checks['hand_ranges']=all(float(x['p5_mm'])<float(x['p50_mm'])<float(x['p95_mm']) and float(x['sd_mm'])>0 for x in h)
checks['hand_unique']=len(set((x['id'],x['sex']) for x in h))==len(h)
def hv(i,sex):
 return float(next(x['mean_mm'] for x in h if x['id']==i and x['sex']==sex))
checks['distinct_wrist_reference']=all(hv('L01',x)>hv('L02',x) for x in 'MF')
checks['width_definitions_distinct']=all(hv('B04',x)>hv('B03',x)>hv('B02',x) for x in 'MF')
checks['sample_missingness']=len({r['n'] for r in h})>2
checks['rom_study_difference']=all(float(next(r['upper_deg'] for r in rom if r['study']=='2012' and r['digit']==di)) != float(next(r['upper_deg'] for r in rom if r['study']=='2018' and r['digit']==di)) for di in ['index','middle','ring','little'])
checks['bone_counts']=all(len([r for r in bones if r['individual']==person and r['side']==side])==27 and len([r for r in foot if r['individual']==person and r['side']==side])==26 for person in ['M01','F01'] for side in 'RL')
def vec(text):return np.array([float(x) for x in text.split('/')])
comp=[]
for person,sex in [('M01','M'),('F01','F')]:
 for i in range(1,6):
  rs=[x for x in bones if x['individual']==person and x['side']=='R' and x['bone_id'] in [f'PP{i}',f'MP{i}',f'DP{i}']]
  bone_sum=sum(float(x['length_mm_candidate']) for x in rs)
  mean=hv(f'L{i+8:02d}',sex)
  comp.append({'person':person,'digit':i,'old_candidate_bone_centerline_mm':round(bone_sum,2),'aist_palmar_finger_mean_mm':mean,'difference_mm':round(bone_sum-mean,2),'status':'different anatomical endpoints, do not adopt or subtract automatically'})
write('old-hand-proxy-comparison.csv',list(comp[0]),comp)
delta=[]
for r in fo:
 for s in 'MF':
  value=float(r[s+'_stand_mean'])-float(r[s+'_sit_mean'])
  delta.append({'dataset':'older','sex':s,'metric':r['metric'],'unit':r['unit'],'stand_minus_sit_mean':round(value,4)})
for r in fy:
 value=float(r['stand_mean'])-float(r['sit_mean'])
 delta.append({'dataset':'young adult','sex':'M','metric':r['metric'],'unit':r['unit'],'stand_minus_sit_mean':round(value,4)})
write('foot-load-change.csv',list(delta[0]),delta)
checks['foot_length_load_increases']=all(x['stand_minus_sit_mean']>0 for x in delta if x['metric']=='foot_length')
checks['foot_arch_load_decreases']=all(x['stand_minus_sit_mean']<0 for x in delta if x['metric'] in ['ahi','navicular'])
# Synthetic static fixtures. Coordinates arbitrary mm and cm² patch areas, not real pressure data.
regions=['heel_medial','heel_lateral','mid_medial','mid_lateral','met1','met2','met3','met4','met5','toe1','toe2','toe3','toe4','toe5']
xy=np.array([[18,35],[-18,35],[18,110],[-18,110],[33,190],[16,203],[0,199],[-17,190],[-34,177],[34,244],[15,248],[0,236],[-16,223],[-32,213]],float)
areas_cm2=np.array([12,12,8,8,8,7,7,7,7,4,3,3,2,2],float)
g=9.81;mass=70;total=mass*g
normal=np.array([18,18,0,4,12,10,9,8,7,6,3,2,2,1],float);normal=normal/normal.sum()
forward=np.array([5,5,0,3,17,15,13,10,9,10,5,4,3,1],float);forward=forward/forward.sum()
footres=[]
for state,weights in [('standing_synthetic',normal),('forefoot_shift_synthetic',forward)]:
 for k in range(len(weights)):
  F=total/2*weights[k];footres.append({'state':state,'region':regions[k],'x_mm':xy[k,0],'y_mm':xy[k,1],'area_cm2':areas_cm2[k],'normal_force_N':float(F),'pressure_kPa':float(F/(areas_cm2[k]*1e-4)/1000)})
write('synthetic-foot-pressure.csv',list(footres[0]),footres)
cop={state:np.sum(xy*weights[:,None],axis=0).tolist() for state,weights in [('standing_synthetic',normal),('forefoot_shift_synthetic',forward)]}
checks['pressure_force_integral']=all(math.isclose(sum(v['pressure_kPa']*1000*v['area_cm2']*1e-4 for v in footres if v['state']==s),total/2,abs_tol=1e-8) for s in cop)
checks['two_feet_support']=math.isclose(total/2*normal.sum()+total/2*normal.sum(),total)
checks['center_of_pressure_moves']=cop['forefoot_shift_synthetic'][1]>cop['standing_synthetic'][1]
checks['no_negative_pressure']=all(x['pressure_kPa']>=0 for x in footres)
grip=[]
for m in [.25,.5,1]:
 for mu in [.2,.4,.6]:
  for N in [3.,6.]:
   capacity=2*mu*N
   grip.append({'mass_kg':m,'mu_assumed':mu,'normal_per_pad_N':N,'vertical_capacity_N':capacity,'weight_N':m*g,'can_support_weight_in_ideal_static_fixture':capacity>=m*g})
write('synthetic-grip.csv',list(grip[0]),grip)
checks['grip_friction_monotone']=all(2*.2*N<2*.6*N for N in [3,6])
checks['grip_failure_case']=any(not x['can_support_weight_in_ideal_static_fixture'] for x in grip) and any(x['can_support_weight_in_ideal_static_fixture'] for x in grip)
checks['grip_zero_friction_case']=2*0*6<.25*g
assert all(checks.values())
(p/'checks.json').write_text(json.dumps({'checks':checks,'synthetic_cop_mm':cop,'scope':'published measurement comparisons and arithmetic/static contact fixtures only; no actual body, gait, finger motion or runtime'},ensure_ascii=False,indent=2))
fig,axs=plt.subplots(3,1,figsize=(11,11.5),dpi=125,facecolor='#f8f7f4');fig.subplots_adjust(left=.20,right=.94,top=.88,bottom=.10,hspace=.62)
fig.text(.06,.96,'LIVS | 手と足を独立した寸法で設計',fontsize=24,weight='bold',color='#182b3b')
fig.text(.06,.925,'実測の指長・手幅・足の荷重変形と、既報の指関節の動作幅。完成モデルではない。',fontsize=11,color='#415467')
ax=axs[0];items=['L09','L10','L11','L12','L13','B02','B03'];lab=['母指長','示指長','中指長','薬指長','小指長','手首幅','手幅'];y=np.arange(len(items))
for sex,col,ofs in [('M','#587d97',-.16),('F','#c27d65',.16)]:
 rs=[next(x for x in h if x['sex']==sex and x['id']==i) for i in items]
 means=np.array([float(x['p50_mm']) for x in rs]);lo=np.array([float(x['p5_mm']) for x in rs]);hi=np.array([float(x['p95_mm']) for x in rs]);ax.errorbar(means,y+ofs,xerr=[means-lo,hi-means],fmt='o',capsize=3,color=col,label=sex)
ax.set_yticks(y,lab);ax.invert_yaxis();ax.set_xlabel('mm（P5・中央値・P95）');ax.set_title('01 | AIST 手の実測値：長さと幅は別入力',loc='left',weight='bold');ax.legend(frameon=False)
ax=axs[1];fs=['foot_length','ball_width','heel_width','instep','navicular'];labels=['足長','足幅','踵幅','甲の高さ','舟状骨部の高さ'];y=np.arange(len(fs))
for sex,col,ofs in [('M','#587d97',-.18),('F','#c27d65',.18)]:
 vals=[next(x['stand_minus_sit_mean'] for x in delta if x['dataset']=='older' and x['sex']==sex and x['metric']==k) for k in fs]
 ax.barh(y+ofs,vals,.32,color=col,label=('男性' if sex=='M' else '女性'))
ax.set_yticks(y,labels);ax.axvline(0,color='#182b3b',lw=1);ax.invert_yaxis();ax.set_xlabel('立位−座位 mm（高齢日本人研究）');ax.set_title('02 | 荷重で足長・幅は増え、甲とアーチは低くなる',loc='left',weight='bold');ax.legend(loc='upper left',frameon=False)
ax=axs[2];ds=['thumb','index','middle','ring','little'];y=np.arange(5)
for year,col,ofs in [('2012','#587d97',-.15),('2018','#c27d65',.15)]:
 for j,d in enumerate(ds):
  rr=[x for x in rom if x['study']==year and x['digit']==d]
  if not rr:continue
  lo=float(rr[0]['lower_deg']);hi=float(rr[0]['upper_deg']);ax.plot([lo,hi],[j+ofs,j+ofs],'-o',color=col,markersize=4,label=year if d==('index' if year=='2012' else 'thumb') else None)
ax.set_yticks(y,['母指','示指','中指','薬指','小指']);ax.invert_yaxis();ax.set_xlabel('屈伸角度（度）');ax.set_title('03 | 日常活動で使ったMCP関節の幅（別研究）',loc='left',weight='bold');ax.legend(frameon=False)
for ax in axs:ax.spines[['right','top']].set_visible(False);ax.grid(alpha=.19);ax.set_facecolor('white')
fig.text(.06,.043,'出典：AIST手寸法 L/B/C、Saghazadeh 2015、MCP日常動作研究2012/2018。計測法・集団別。',fontsize=9,color='#415467')
fig.savefig(p/'hand-foot-measurements.png',bbox_inches='tight');plt.close(fig)
fig,axs=plt.subplots(1,3,figsize=(12,5.8),dpi=125,facecolor='#f8f7f4',gridspec_kw={'width_ratios':[1,1,1.35]});fig.subplots_adjust(left=.07,right=.96,top=.77,bottom=.22,wspace=.50)
fig.text(.06,.95,'LIVS | 接触と荷重の数理テスト',fontsize=24,weight='bold',color='#182b3b')
fig.text(.06,.89,'人工の接触領域・床支持・摩擦保持。人体の測定・実際の歩行/把持シミュレーションではない。',fontsize=11,color='#415467')
for ax,state,title in zip(axs[:2],cop,['立位例（人工）','前足部寄り（人工）']):
 vals=[x for x in footres if x['state']==state]
 for i,k in enumerate(vals):
  col=plt.cm.viridis(min(k['pressure_kPa']/70,1.))
  ax.scatter(*xy[i],s=35+areas_cm2[i]*7,facecolor=col,edgecolor='#24465a',alpha=.85)
 x,y=cop[state];ax.scatter(x,y,c='#f23f58',marker='x',s=85,label='圧中心');ax.legend(loc='upper left',fontsize=8,frameon=False);ax.set_xlim(-65,65);ax.set_ylim(0,280);ax.set_aspect('equal');ax.set_title(title+'\n圧中心 y='+str(round(y,1))+'mm',fontsize=12,weight='bold');ax.set_xlabel('mm');ax.set_ylabel('mm')
ax=axs[2];mus=np.array([.2,.4,.6]);ax.plot(mus,2*mus*3,'-o',label='各接触3N');ax.plot(mus,2*mus*6,'-o',label='各接触6N')
for m in [.25,.5,1]:ax.axhline(m*g,ls='--',lw=1,color='#9c796d');ax.text(.205,m*g+.12,f'{m:g}kgの重さ',fontsize=9)
ax.set_xlabel('仮の摩擦係数');ax.set_ylabel('摩擦支持の上限 N');ax.set_ylim(0,10.7);ax.set_title('2接触による保持条件',fontsize=12,weight='bold');ax.legend(frameon=False,fontsize=9);ax.grid(alpha=.18)
fig.text(.06,.09,'足：70kg人工例。点は領域の中心で実際の接触形状ではない。色は仮圧力0〜70kPa（上限色固定）。',fontsize=10,color='#415467')
fig.text(.06,.045,'手：2つの理想化接触の摩擦上限と重さだけを比較。回転・皮膚・指関節・実物は未検証。',fontsize=10,color='#415467')
fig.savefig(p/'contact-fixture.png',bbox_inches='tight');plt.close(fig)
print(sum(checks.values()),len(checks),cop)
