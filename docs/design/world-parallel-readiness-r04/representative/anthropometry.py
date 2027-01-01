from pathlib import Path
import pandas as pd,numpy as np,json
D=Path(__file__).parent
b=pd.read_sas(D/'sources/BMX_L.xpt',format='xport');d=pd.read_sas(D/'sources/DEMO_L.xpt',format='xport')
assert b.SEQN.is_unique and d.SEQN.is_unique
x=b[['SEQN','BMXHT','BMXWT','BMXARML','BMXLEG','BMXARMC']].merge(d[['SEQN','RIDAGEYR','RIAGENDR']],on='SEQN',validate='one_to_one')
assert len(x)==len(b)
groups=[('child-height-band',8,12,128,138),('adult-P1700-height-band',18,64,165,175),('adult-P1800-height-band',18,64,175,185)]
out=[]
for label,amin,amax,hmin,hmax in groups:
 for sex in [1,2]:
  q=x[x.RIDAGEYR.between(amin,amax)&x.BMXHT.between(hmin,hmax)&(x.RIAGENDR==sex)]
  row={'group':label,'age_inclusive':[amin,amax],'height_cm_inclusive':[hmin,hmax],'sex_code':sex,'n':len(q),'measurements':{}}
  for k in ['BMXHT','BMXWT','BMXARML','BMXLEG','BMXARMC']:
   v=q[k].dropna()
   row['measurements'][k]={'n':len(v),'q05_q50_q95':[round(float(z),4) for z in v.quantile([.05,.5,.95])]}
  out.append(row)
result={'scope':'Unweighted descriptive empirical NHANES examination sample, not population percentiles, not actual LIVS profile, no individual records published','survey':'August 2021-August 2023 NHANES','body_rows':len(b),'demographic_rows':len(d),'matched_body_rows':len(x),'all_groups':out,'units':{'BMXHT':'cm','BMXWT':'kg','BMXARML':'cm standing shoulder/elbow external landmarks, not joint-center bone length','BMXLEG':'cm seated upper leg external landmarks, not pelvis-knee center distance','BMXARMC':'cm circumference, not a collision radius'},'source_manual':'https://wwwn.cdc.gov/nchs/data/nhanes/public/2021/manuals/2021-Anthropometry-Procedures-Manual-508.pdf','source_data_codebook':'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BMX_L.htm','demographic_codebook':'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm','measured_LIVS_input_count':0}
(D/'ANTHROPOMETRY-RESULTS.json').write_text(json.dumps(result,indent=2)+'\n')
print('body',len(b),'demo',len(d),'matched',len(x),[(r['group'],r['sex_code'],r['n']) for r in out])
