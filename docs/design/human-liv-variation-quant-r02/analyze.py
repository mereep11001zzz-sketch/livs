# Statistical reporting only; never emit survey participant rows or identifiers.
import argparse,csv,hashlib,json,math
from pathlib import Path
import pandas as pd,numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle
P=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--input',type=Path,required=True)
args=parser.parse_args()
NAMES=['DXX_J','BMX_J','DEMO_J']
FATS=['DXXHEFAT','DXXTRFAT','DXXLAFAT','DXXRAFAT','DXXLLFAT','DXXRLFAT']
LEANS=['DXDHELE','DXDTRLE','DXDLALE','DXDRALE','DXDLLLE','DXDRLLE']
MEAS=['BMXHT','BMXWT','BMXBMI','BMXLEG','BMXARML','BMXARMC','BMXWAIST','BMXHIP']
DCOLS=['DXDTOFAT','DXDTOLE','DXDTOBMC','DXDTOTOT','DXDTOPF',*FATS,*LEANS]
def read(n,cols):
 # Retain only variables required for this statistical analysis.
 return pd.read_sas(args.input/(n+'.xpt'), format='xport')[cols]
d=read('DXX_J',['SEQN','DXAEXSTS',*DCOLS]);b=read('BMX_J',['SEQN',*MEAS]);m=read('DEMO_J',['SEQN','RIDAGEYR','RIAGENDR','WTMEC2YR'])
t=d.merge(b,on='SEQN',validate='one_to_one').merge(m,on='SEQN',validate='one_to_one')
a=t[(t.RIDAGEYR>=20)&(t.RIDAGEYR<=59)&(t.DXAEXSTS==1)&(t.WTMEC2YR>0)].copy()
cc=a.dropna(subset=[*DCOLS,*MEAS]).copy()
cc.drop(columns='SEQN',inplace=True)
for col in DCOLS:
 assert np.isfinite(cc[col]).all()
cc['fat_kg']=cc.DXDTOFAT/1000
cc['lean_kg']=cc.DXDTOLE/1000
cc['bmc_kg']=cc.DXDTOBMC/1000
cc['dxa_kg']=cc.DXDTOTOT/1000
cc['fat_pct']=cc.DXDTOPF
cc['lean_index']=cc.lean_kg/(cc.BMXHT/100)**2
cc['fat_index']=cc.fat_kg/(cc.BMXHT/100)**2
cc['trunk_fat_share']=cc.DXXTRFAT/cc.DXDTOFAT*100
cc['arm_fat_share']=(cc.DXXLAFAT+cc.DXXRAFAT)/cc.DXDTOFAT*100
cc['leg_fat_share']=(cc.DXXLLFAT+cc.DXXRLFAT)/cc.DXDTOFAT*100
cc['head_fat_share']=cc.DXXHEFAT/cc.DXDTOFAT*100
cc['append_lean_kg']=(cc.DXDLALE+cc.DXDRALE+cc.DXDLLLE+cc.DXDRLLE)/1000
cc['arm_lean_asym_pct']=100*(cc.DXDRALE-cc.DXDLALE)/(cc.DXDRALE+cc.DXDLALE)
cc['leg_lean_asym_pct']=100*(cc.DXDRLLE-cc.DXDLLLE)/(cc.DXDRLLE+cc.DXDLLLE)
cc['upper_arm_ratio']=cc.BMXARML/cc.BMXHT*100
cc['upper_leg_ratio']=cc.BMXLEG/cc.BMXHT*100
cc['hip_waist_ratio']=cc.BMXWAIST/cc.BMXHIP
fields={'BMXHT':'cm','BMXWT':'kg','BMXBMI':'kg/m2','BMXLEG':'cm','BMXARML':'cm','BMXARMC':'cm','BMXWAIST':'cm','BMXHIP':'cm','fat_kg':'kg','lean_kg':'kg','bmc_kg':'kg','dxa_kg':'kg','fat_pct':'percent','lean_index':'kg/m2','fat_index':'kg/m2','trunk_fat_share':'percent','arm_fat_share':'percent','leg_fat_share':'percent','head_fat_share':'percent','append_lean_kg':'kg','arm_lean_asym_pct':'percent','leg_lean_asym_pct':'percent','upper_arm_ratio':'percent','upper_leg_ratio':'percent','hip_waist_ratio':'ratio'}
def qtile(x,w,qs):
 order=np.argsort(x);x=np.asarray(x)[order];w=np.asarray(w)[order];cum=(np.cumsum(w)-w*.5)/w.sum()
 return np.interp(qs,cum,x)
def wcorr(x,w):
 x=np.asarray(x,float);w=np.asarray(w,float);w=w/w.sum();x=x-np.sum(x*w[:,None],axis=0)
 cov=x.T@(x*w[:,None]); sd=np.sqrt(np.diag(cov)); return cov/(sd[:,None]*sd[None,:])
def stat(g,name,sex):
 w=np.asarray(g.WTMEC2YR)
 if len(g)<50: raise ValueError('small cell')
 rows=[]
 for f,u in fields.items():
  v=np.asarray(g[f]);mu=np.average(v,weights=w);sd=math.sqrt(np.average((v-mu)**2,weights=w));q=qtile(v,w,[.1,.5,.9])
  rows.append([name,sex,len(g),f,u,mu,sd,*q])
 return rows
groups=[]
for sexnum,sex,h0 in [(1,'M',180),(2,'F',170)]:
 g=cc[cc.RIAGENDR==sexnum]
 groups.append(('adult_all',sex,g))
 for lo,hi in [(18.5,25),(25,30),(30,35),(35,100)]:
  groups.append((f'BMI_{lo:g}-{hi:g}',sex,g[(g.BMXBMI>=lo)&(g.BMXBMI<hi)]))
 groups.append(('narrow_height_BMI25-30',sex,g[(g.BMXHT>=h0-5)&(g.BMXHT<h0+5)&(g.BMXBMI>=25)&(g.BMXBMI<30)]))
rows=[]
for name,sex,g in groups: rows.extend(stat(g,name,sex))
cols=['stratum','sex_code_label','n_complete','metric','unit','weighted_mean','weighted_sd','p10','p50','p90']
stats=pd.DataFrame(rows,columns=cols);stats.to_csv(P/'weighted-summary.csv',index=False,float_format='%.5f')
cf=['BMXHT','BMXLEG','BMXARML','BMXWAIST','BMXHIP','fat_kg','lean_kg','append_lean_kg','trunk_fat_share','leg_fat_share']
cor=[]; mats={}
for name,sex,g in groups:
 if name not in ('adult_all','narrow_height_BMI25-30'):continue
 mat=wcorr(g[cf],g.WTMEC2YR);mats[(name,sex)]=mat
 for i,f in enumerate(cf):
  for j,h in enumerate(cf):
   cor.append([name,sex,len(g),f,h,mat[i,j]])
pd.DataFrame(cor,columns=['stratum','sex_code_label','n_complete','metric_a','metric_b','weighted_r']).to_csv(P/'weighted-correlations.csv',index=False,float_format='%.5f')
fat_err=(cc[FATS].sum(axis=1)-cc.DXDTOFAT).abs();lean_err=(cc[LEANS].sum(axis=1)-cc.DXDTOLE).abs();sum_err=(cc.DXDTOFAT+cc.DXDTOLE+cc.DXDTOBMC-cc.DXDTOTOT).abs()
audit={'source_files':[{'name':n+'.xpt','bytes':(args.input/(n+'.xpt')).stat().st_size,'sha256':hashlib.sha256((args.input/(n+'.xpt')).read_bytes()).hexdigest()} for n in NAMES], 'scope':'20–59 adult examined positive MEC weight, DXA status 1, complete across listed variables; complete-case descriptive weighted sample; not nationally representative estimate or model fit', 'merged':len(t),'eligible_screened':len(a),'complete':len(cc),'counts_by_sex':{k:int(v) for k,v in cc.groupby('RIAGENDR').size().items()},'excluded_missing':len(a)-len(cc),'max_regional_fat_residual_g':float(fat_err.max()),'max_regional_lean_residual_g':float(lean_err.max()),'max_mass_rounding_residual_g':float(sum_err.max()),'note':'survey participant rows are not retained in output; no identifiers or row-level outputs'}
(P/'statistical-audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False))
# Synthetic numerical fixture: skeletal-muscle and adipose-tissue volumes use
# assumed MRI-method densities from Wang et al. 2010, not DXA fat/lean.
# Segment lengths are arbitrary. All measurements in SI-compatible units.
density={'muscle_kg_per_l':1.04,'adipose_kg_per_l':.92}
# Three arbitrary mass distributions, not means or individual survey records.
# Unmodelled mass includes all other tissues, no physical density assigned.
cases=[('A_trunk',30,[8,17],20,[14,6],20),('B_legs',30,[8,17],20,[6,14],20),('C_more_muscle',35,[8,22],15,[8,7],20)]
# segment list trunk and combined legs; muscle total is defined as sum known + remainder
out=[]
for case,mt,mp,ft,fp,other in cases:
 for i,(reg,ell) in enumerate([('trunk',.45),('combined_legs',.85)]):
  vm=mp[i]/density['muscle_kg_per_l'];vf=fp[i]/density['adipose_kg_per_l']
  # equivalent circular cross section only; not actual anatomical thickness
  out.append([case,reg,ell,mp[i],fp[i],vm,vf,(vm+vf)/ell*1000, vf/ell*1000,'SYNTHETIC_NOT_DXA'])
f=pd.DataFrame(out,columns=['case','region','length_m','skeletal_muscle_kg','adipose_tissue_kg','muscle_volume_l','adipose_volume_l','total_equivalent_area_mm2','adipose_equivalent_area_mm2','status']);f.to_csv(P/'regional-fixture.csv',index=False,float_format='%.6f')
summary=[]
for case,mt,mp,ft,fp,other in cases:
 remainder_m=mt-sum(mp)
 total=mt+ft+other
 summary.append([case,mt,ft,other,remainder_m,total,mt/1.04,ft/.92,mt/1.04+ft/.92])
s=pd.DataFrame(summary,columns=['case','muscle_total_kg','adipose_total_kg','other_unmodelled_kg','muscle_unmodelled_kg','total_mass_kg','muscle_volume_l','adipose_volume_l','combined_volume_l'])
s.to_csv(P/'fixture-mass-summary.csv',index=False,float_format='%.6f')
tests=[]
def ck(k,v,n):tests.append({'id':k,'pass':bool(v),'detail':n})
ck('V01',len(cc)==1933,'complete-case sample size')
ck('V02',all(len(g)>=50 for _,_,g in groups),'no reporting small cells (<50)')
ck('V03',max(fat_err)<1 and max(lean_err)<1,'regional sums match within 1g rounding')
ck('V04',max(sum_err)<1,'fat+lean excl BMC+BMC total closure')
ck('V05',stats.p10.le(stats.p50).all() and stats.p50.le(stats.p90).all(),'ordered quantiles')
ck('V06',all(np.allclose(mat,mat.T) and np.allclose(np.diag(mat),1) for mat in mats.values()),'correlation symmetry and unit diagonal')
ck('V07',all(np.linalg.eigvalsh(mat).min()>-1e-7 for mat in mats.values()),'correlation PSD')
ck('V08',np.allclose(s.total_mass_kg,70),'all synthetic cases equal weight')
ck('V09',s.adipose_total_kg[0]==s.adipose_total_kg[1] and f.adipose_tissue_kg.iloc[0]!=f.adipose_tissue_kg.iloc[2],'equal total independent regional distribution')
ck('V10',np.allclose(s.combined_volume_l.iloc[0],s.combined_volume_l.iloc[1]),'fixed tissue totals preserve volume')
ck('V11',s.combined_volume_l.iloc[2]<s.combined_volume_l.iloc[0],'same mass, more muscle yields smaller volume at assumed densities')
ck('V12',abs(s.combined_volume_l.iloc[0]-s.combined_volume_l.iloc[2]-5*(1/.92-1/1.04))<1e-8,'volume difference by density')
ck('V13',all(mt>=sum(mp) and abs(ft-sum(fp))<1e-8 for _,mt,mp,ft,fp,_ in cases),'regional mass ledger not overallocated')
ck('V14',all(f.total_equivalent_area_mm2>=f.adipose_equivalent_area_mm2),'nonnegative exclusive artificial cross section')
ck('V15',all(abs(g.trunk_fat_share.add(g.arm_fat_share).add(g.leg_fat_share).add(g.head_fat_share)-100).max()<.02 for _,_,g in groups),'regional fat shares close to total within rounding')
ck('V16',all(stats[(stats.stratum=='narrow_height_BMI25-30') & (stats.metric=='fat_pct')].p90-stats[(stats.stratum=='narrow_height_BMI25-30') & (stats.metric=='fat_pct')].p10>0),'fat percentages vary within narrow size/BMI groups')
(P/'fixture-results.json').write_text(json.dumps({'scope':'statistical accounting and synthetic math only; no individual reproduction, sampling or production model','passed':sum(t['pass'] for t in tests),'total':len(tests),'tests':tests},indent=2))
assert all(t['pass'] for t in tests),tests
fonts=[x for x in font_manager.findSystemFonts() if 'NotoSansCJK' in x]
if fonts:font_manager.fontManager.addfont(fonts[0]);plt.rcParams['font.family']=font_manager.FontProperties(fname=fonts[0]).get_name()
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'font.size':13})
blue='#28689C';orange='#D97C2F';green='#428D7E'
# aggregate quantile graphic; no row-level data or scatterpoints
fig,axs=plt.subplots(1,3,figsize=(13,5.6),layout='constrained')
for a,metric,title,unit in zip(axs,['fat_pct','trunk_fat_share','append_lean_kg'],['体脂肪割合','全脂肪中の体幹割合','四肢の除脂肪軟組織'],['%','%','kg']):
 for i,(sex,col,lab) in enumerate([('M',blue,'男性 175〜185cm'),('F',orange,'女性 165〜175cm')]):
  r=stats[(stats.stratum=='narrow_height_BMI25-30')&(stats.sex_code_label==sex)&(stats.metric==metric)].iloc[0]
  a.errorbar(i,r.p50,yerr=[[r.p50-r.p10],[r.p90-r.p50]],color=col,marker='o',capsize=6,lw=3);a.text(i,r.p90,f'{r.p90:.1f}',ha='center',va='bottom',fontsize=11);a.text(i,r.p10,f'{r.p10:.1f}',ha='center',va='top',fontsize=11)
 a.set_xticks([0,1],['男性 175〜185cm\nN=127','女性 165〜175cm\nN=60']);a.set_xlim(-.5,1.5);a.set_title(title,weight='bold');a.set_ylabel(unit);a.grid(axis='y',alpha=.2); a.margins(y=.2)
fig.suptitle('身長・BMIの範囲を絞っても、身体組成には個体差がある',fontsize=20,weight='bold');fig.get_layout_engine().set(rect=(0,.08,1,.86));fig.text(.02,.012,'NHANES 2017–18：20–59歳、BMI 25–30未満、完全ケースのMEC加重P10/P50/P90。個体の正解形状や全米推計ではない。',fontsize=11)
fig.savefig(P/'conditional-composition.png',dpi=145,bbox_inches='tight');plt.close(fig)
# actual weighted correlation matrix; aggregated cells
fig,axs=plt.subplots(1,2,figsize=(14,7),layout='constrained')
labels=['身長','上脚長','上腕長','胴囲','殿囲','脂肪量','除脂肪','四肢除脂肪','体幹脂肪比','脚脂肪比']
for a,sex in zip(axs,['M','F']):
 mat=mats[('adult_all',sex)];im=a.imshow(mat,cmap='RdBu',vmin=-1,vmax=1)
 a.set_xticks(range(len(cf)),labels,rotation=55,ha='right');a.set_yticks(range(len(cf)),labels)
 for i in range(len(cf)):
  for j in range(len(cf)):a.text(j,i,f'{mat[i,j]:.2f}',ha='center',va='center',fontsize=9,color='white' if abs(mat[i,j])>.67 else '#242424')
 a.set_title(('男性 N=975' if sex=='M' else '女性 N=958'),weight='bold')
fig.colorbar(im,ax=axs,shrink=.7,label='加重相関 r');fig.suptitle('寸法・分布・組成は独立入力だが相互に関連する',fontsize=22,weight='bold');fig.get_layout_engine().set(rect=(0,.045,1,.96));fig.text(.02,.009,'NHANES 2017–18 完全ケース。相関は因果ではなく、LIVSの生成分布や外見への直接代入をしない。',fontsize=11);fig.savefig(P/'composition-correlations.png',dpi=140,bbox_inches='tight');plt.close(fig)
# artificial design fixture, circle area from volume/length; concentric rings not actual body.
fig,axs=plt.subplots(2,3,figsize=(12,9),layout='constrained')
for i,case in enumerate(s.case):
 for j,reg in enumerate(['trunk','combined_legs']):
  a=axs[j,i];r=f[(f.case==case)&(f.region==reg)].iloc[0];R=math.sqrt(r.total_equivalent_area_mm2/math.pi);M=math.sqrt((r.total_equivalent_area_mm2-r.adipose_equivalent_area_mm2)/math.pi)
  a.add_patch(Circle((0,0),R,color=orange,alpha=.85));a.add_patch(Circle((0,0),M,color=blue,alpha=.95))
  a.set(xlim=(-175,175),ylim=(-175,175));a.set_aspect('equal');a.axis('off');a.set_title(('体幹' if j==0 else '両脚合算')+f'｜脂肪組織{r.adipose_tissue_kg:g}kg')
  if j==0:a.text(0,160,['A 体幹に多い','B 脚に多い','C 筋肉量が多い'][i],ha='center',weight='bold')
  if j==1:a.text(0,-160,f'筋＋脂肪体積 {s.combined_volume_l.iloc[i]:.1f} L',ha='center')
fig.suptitle('同じ70kgでも、組織の量や分布で体積・断面が違う',weight='bold',fontsize=21);fig.get_layout_engine().set(rect=(0,.05,1,.955));fig.text(.02,.009,'人工質量配分の等価円断面。青=骨格筋・橙=脂肪組織。骨・臓器・皮膚などは形状未設定。人体やゲームの完成形ではない。',fontsize=11)
fig.savefig(P/'regional-mass-fixture.png',dpi=140,bbox_inches='tight');plt.close(fig)
print(json.dumps({'n':len(cc),'tests':sum(t['pass'] for t in tests),'total':len(tests),'summary':len(stats),'correlations':len(cor)},ensure_ascii=False))
