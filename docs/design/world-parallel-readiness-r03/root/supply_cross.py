"""Independent supply crosswalk: provenance, once-per-month, time units, no climate promotion."""
import json,csv,hashlib,calendar
from pathlib import Path
P=Path(__file__).resolve().parent;S=P.parent/'supply';R=P.parents[1]/'parallel-r02';P1=P.parents[1]/'parallel-r01'
J=lambda p:json.loads(p.read_text());T=lambda p:list(csv.DictReader(p.open(),delimiter='\t'));checks=[]
def ck(n,g,e):checks.append(dict(name=n,observed=g,expected=e,passed=g==e));assert g==e,n
old=T(P1/'climate/results/intake-month-handoff.tsv')
prior=T(R/'supply/hub-intake-crosswalk.tsv')
new=T(S/'diagnostic-handoff.tsv');geo=J(S/'geo-lock.json');shas={x['sha256'] for x in geo}
target={'N06-U03','N06-W105-C01'}
prev_missing={r['hub_id'] for r in prior if int(r['matched_old_diagnostic_months'])==0}
ck('prior exact missing IDs',sorted(prev_missing),sorted(target))
keys=[(x['hub_id'],x['intake_cell'],int(x['month'])) for x in new];ck('no duplicate',len(keys),len(set(keys)))
hubs={r['hub_id'] for r in new}
for h in sorted(hubs):
 rr=[r for r in new if r['hub_id']==h]
 ck(h+' all months',sorted(int(r['month']) for r in rr),list(range(1,13)))
 for r in rr:
  n=int(r['month']);days=calendar.monthrange(2301,n)[1];start=sum(calendar.monthrange(2301,k)[1] for k in range(1,n))*86400
  k=h+' '+str(n)
  ck(k+' source scope',r['qualification'],'DIAGNOSTIC_ONLY')
  ck(k+' release',r['allow_as_supply']=='False' and r['withdrawal_qualified']=='False',True)
  ck(k+' source exact prior',set([r['geo'],r['drain'],r['source']]).issubset(shas),True)
  ck(k+' interval',[int(r['start']),int(r['end'])],[start,start+days*86400])
  ck(k+' nonnegative',float(r['runoff_upstream_m3'])>=0,True)
  ck(k+' units',r['unit'],'m3/world_month')
  ck(k+' rate not real seconds',abs(float(r['mean_m3_per_world_second'])*days*86400-float(r['runoff_upstream_m3']))<(.5e-6*days*86400+.0005+.00001),True)
by={k:r for k,r in zip(keys,new)}
for o in old:
 k=(o['hub_id'],o['intake_cell'],int(o['month']))
 if k in by:
  ck('old matched diagnostic '+str(k),abs(float(o['runoff_upstream_m3'])-float(by[k]['runoff_upstream_m3']))<.005,True)
# Preserve distinction between actual absence and diagnostic zero.
for r in T(S/'zero-diagnostic-attribution.tsv'):
 ck('zero not observed actual '+r['hub_id']+'/'+r['month'],r['actual_zero_water'],'False')
# Candidate selection does not create an approved intake; row identity unchanged.
for r in T(S/'candidate-screen.tsv'):
 ck('no intake authorization '+r['hub']+'/'+r['grade']+'/'+r['search_km'],r['actual_intake'],'False')
for r in T(S/'replacement-stress.tsv'):
 ck('no actual allocation '+r['assumed_local_fraction'],r['actual_supply'],'False')
out=dict(scope='fixed prior climate diagnostic source and world time; no new climate or actual intake',new_rows=len(new),unique_hubs=len(hubs),matched_prior_rows=sum((o['hub_id'],o['intake_cell'],int(o['month'])) in by for o in old),missing_ids_before=sorted(target),new_qualified_rows=0,actual_supply=False,tests=checks,passed=len(checks),failed=0)
(P/'SUPPLY-CROSS.json').write_text(json.dumps(out,indent=2)+'\n');print('supply cross',len(checks),'new rows',len(new),'matched prior',out['matched_prior_rows'])
