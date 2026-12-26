#!/usr/bin/env python3
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--groups',type=Path,required=True);p.add_argument('--criteria',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('inputs',nargs='+');a=p.parse_args()
G=json.loads(a.groups.read_text())['groups']; C=json.loads(a.criteria.read_text())
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
rows=[]
for f in a.inputs:
 f=Path(f);Z=np.load(f);tkey='land_temperature' if 'land_temperature' in Z.files else 'temperature';T=Z[tkey];P=Z['precip'];assert T.shape==P.shape==(4,300,600);assert np.all(P>=0) and np.all(np.isfinite(P)) and np.all(np.isfinite(T))
 # both actual climate fields are only 300×600; average by fixed equal-area fine cells to avoid extra weight for coarse cells with few selected cells.
 t=T.reshape(4,-1);pr=P.reshape(4,-1);bare=np.clip(.1+.038*np.maximum(t,0),.08,2.2).sum(0)*128
 def met(key,which):
  group=G[key];ids=np.array(group[which],dtype=int);ci=(ids//3000//5)*600+(ids%3000//5)
  assert len(ids)>0
  p=pr[:,ci].mean(1);tt=t[:,ci].mean(1);b=float(bare[ci].mean());ann=float(p.sum());annual=pr[:,ci].sum(0)
  return {'fine_cell_n':len(ids),'coarse_cell_n':len(np.unique(ci)),'T':tt.tolist(),'P':p.tolist(),'annual_P':ann,'cold_P':float(p[0]+p[3]),'warm_P':float(p[1]+p[2]),'bare_thermal_demand_proxy':b,'P_over_bare_proxy':ann/b,'dry_fraction':float((annual<bare[ci]).mean())}
 results={}
 for split,which in [('all','cell_ids'),('heldout','holdout_cell_ids'),('replicate_even','replicate_even_cell_ids')]:
  M={k:met(k,which) for k in G}
  checks=[]
  def add(id,region,pass_,v,rule,category='climate'):
   checks.append({'id':id,'region':region,'pass':bool(pass_),'values':v,'rule':rule,'category':category})
  c=M['OMN_south_coast'];i=M['OMN_south_interior'];rr=G['OMN_south_ridge_search']['height_m_min_mean_max'][2]-G['OMN_south_coast']['height_m_min_mean_max'][1]
  add('Dhofar-geometry','OMN',rr>=100,rr,'ridge search maximum minus coast mean >=100m; geography-only','geometry')
  add('Dhofar-summer-P-gradient','OMN',c['P'][1]>=1.5*i['P'][1],[c['P'][1],i['P'][1]],'south coast Psummer >=1.5*inner')
  add('Dhofar-summer-P-seasonality','OMN',c['P'][1]>=1.5*c['P'][3],[c['P'][1],c['P'][3]],'south coast Psummer >=1.5*Pwinter')
  add('Dhofar-summer-T-gradient','OMN',c['T'][1]<=i['T'][1]-1,[c['T'][1],i['T'][1]],'south coast Tsummer <=inner−1C')
  for country,wet,dry in [('OMN','OMN_hajar','OMN_hajar_interior'),('ARE','ARE_NE','ARE_SW')]:
   w,d=M[wet],M[dry]
   add(country+'-upland-P',country,w['annual_P']>=1.2*d['annual_P'],[w['annual_P'],d['annual_P']],'upland annual P>=1.2*interior')
   add(country+'-upland-T',country,w['T'][1]<=d['T'][1]-1,[w['T'][1],d['T'][1]],'upland Tsummer<=interior−1C')
   add(country+'-interior-dry',country,d['P_over_bare_proxy']<1,d['P_over_bare_proxy'],'interior annual P/bare thermal proxy<1')
   q=M[country];add(country+'-major-dry',country,q['dry_fraction']>.5,q['dry_fraction'],'>50% local fine cells P/bare thermal proxy<1')
  add('OMN-south-interior-dry','OMN',i['P_over_bare_proxy']<1,i['P_over_bare_proxy'],'southern interior P/bare thermal proxy<1')
  q=M['ARE'];add('ARE-cold-half','ARE',q['cold_P']>=1.5*q['warm_P'],[q['cold_P'],q['warm_P']],'cold half P>=1.5*warm half')
  add('ARE-winter-summer','ARE',q['P'][3]>q['P'][1],[q['P'][3],q['P'][1]],'winter P>summer P')
  for country in ['KWT','QAT']:
   q=M[country]
   add(country+'-hot-summer',country,q['T'][1]>q['T'][3],[q['T'][1],q['T'][3]],'Tsummer>Twinter')
   add(country+'-dry-summer',country,q['P'][1]<=min(q['P'])+1e-9,q['P'],'summer seasonal P minimum')
   add(country+'-cold-half',country,q['cold_P']>=2*q['warm_P'],[q['cold_P'],q['warm_P']],'cold half P>=2*warm half')
   add(country+'-winter-summer',country,q['P'][3]>=2*q['P'][1],[q['P'][3],q['P'][1]],'winter P>=2*summer P')
   add(country+'-relative-dry',country,q['annual_P']<M['PSX']['annual_P'],[q['annual_P'],M['PSX']['annual_P']],'annual P below Telmaris')
   add(country+'-major-dry',country,q['dry_fraction']>.5,q['dry_fraction'],'>50% fine cells P/bare proxy<1')
  q=M['PSX'];add('PSX-hot-summer','PSX',q['T'][1]>q['T'][3],[q['T'][1],q['T'][3]],'Tsummer>Twinter')
  add('PSX-dry-summer','PSX',q['P'][3]>=2*q['P'][1],[q['P'][3],q['P'][1]],'winter P>=2*summer P')
  add('PSX-cold-half','PSX',q['cold_P']>=1.5*q['warm_P'],[q['cold_P'],q['warm_P']],'cold half P>=1.5*warm half')
  results[split]={'metrics':M,'checks':checks,'passed':sum(x['pass'] for x in checks),'count':len(checks),'per_country':{k:{'passed':sum(x['pass'] for x in checks if x['region']==k),'count':sum(x['region']==k for x in checks if x['region']==k)} for k in ['OMN','ARE','KWT','QAT','PSX']}}
 rows.append({'input':str(f),'sha256':sha(f),'temperature_field':tkey,'split_results':results,'hand_tuning':False})
 print(f, [(s,r['passed'],r['count'],[x['id'] for x in r['checks'] if not x['pass']]) for s,r in results.items()])
report={'schema':'W110 regional holdout screens','criteria_sha256':sha(a.criteria),'groups_sha256':sha(a.groups),'results':rows,'scope_note':'not previous 17+5 accepted broad climate gates; split results correlated, not independent physical validation; no actual Earth annual mm, no adopted model'}
a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

