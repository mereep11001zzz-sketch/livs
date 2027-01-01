"""Exact source-row matching at the PK08→PK02 design admission boundary."""
import csv,json,hashlib, pathlib, collections
from admission_contract import admit,request
P=pathlib.Path(__file__).parent
C=P.parent/'climate'
def load(p):return list(csv.DictReader(open(p),delimiter='\t'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
commit='7c2d902be565b7992a6c62fa9ff64110903787d0'
base='docs/design/world-design-recovery-2027-01-01/workspace/livs-physical-climate-r01/'
h=json.load(open(C/'F06-NATURAL-HANDOFF.json'))
assert h['production_authorization']==False and h['baseline']['allow_as_supply']==False
raw_c=C/'source/livs-physical-climate-r01/BASE-country-month.tsv'
raw_i=C/'source/livs-physical-climate-r01/BASE-intake-month.tsv'
csha=sha(raw_c);isha=sha(raw_i)
assert csha==h['baseline']['source_country_month_sha256'] and isha==h['baseline']['source_intake_month_sha256']
country=load(C/'results/country-month-handoff.tsv');intake=load(C/'results/intake-month-handoff.tsv')
orig_c={(r['country_id'],r['month']):r for r in load(raw_c)}
orig_i={(r['country_id'],r['hub_id'],r['intake_cell'],r['month']):r for r in load(raw_i)}
assert len(orig_c)==len(country)==2124 and len(orig_i)==len(intake)==240
sources={(commit,base+raw_c.name,csha),(commit,base+raw_i.name,isha)}
# date/identity binding: calendar aggregate only, start/end computed by fixed month schedule.
monthdays=h['calendar']['month_days'];year=31536000; assert sum(monthdays)==365
intervals={str(i+1):[sum(monthdays[:i])*86400,sum(monthdays[:i+1])*86400] for i in range(12)}
counts=collections.Counter();statuses=collections.Counter();seen=set();join={}
def do(name,ok):counts[name]+=1;assert ok,name
def row(e):
 q=request(e,'diagnostic');r=request(e,'actual_supply');r['dependencies']=['finite_rights','capacity','storage_energy','quality']
 a=admit(e,q,sources,{});b=admit(e,r,sources,{})
 statuses[a]+=1;statuses[b]+=1
 do('diagnostic_admission',a=='DESIGN_DIAGNOSTIC_ONLY');do('actual_supply_blocked',b=='NOT_QUALIFIED')
for r in country:
 k=(r['country_id'],r['month']);d=orig_c[k];period=[int(r['interval_start_world_s']),int(r['interval_end_world_s'])]
 key=(r['climate_run_id'],r['geography_version'],r['country_id'],int(r['stable_grid_index']),*period);do('country_key_unique',key not in seen);seen.add(key)
 do('country_original_value',r['theoretical_capture30_m3']==d['theoretical_capture30_m3'])
 do('country_original_provenance',r['source_country_month_sha256']==csha and r['geography_sha256']==h['geography']['geography_sha256'])
 do('country_time_interval',period==intervals[r['month']]);do('country_candidate_status',r['qualification']=='DIAGNOSTIC_ONLY' and r['allow_as_supply']=='False' and r['actual_climate_or_supply']=='False')
 join[(r['country_id'],r['month'])]=(r['climate_run_id'],r['geography_version'],r['stable_grid_index'],period)
 row(dict(kind='theoretical_local_capture',record_key=list(key),source_commit=commit,source_path=base+raw_c.name,source_sha256=csha,status='diagnostic_only',aggregation='monthly_integral',interval=period,value=float(r['theoretical_capture30_m3']),unit='m3',missing_reason=None,version_key=r['geography_version'],world_binding=None))
for r in intake:
 k=(r['country_id'],r['hub_id'],r['intake_cell'],r['month']);d=orig_i[k];period=[int(r['interval_start_world_s']),int(r['interval_end_world_s'])]
 key=(r['climate_run_id'],r['geography_version'],r['drainage_version'],r['country_id'],r['hub_id'],int(r['intake_cell']),*period);do('intake_key_unique',key not in seen);seen.add(key)
 do('intake_original_value',float(r['runoff_upstream_m3'])==float(d['runoff_upstream_m3']))
 do('intake_original_provenance',r['source_intake_month_sha256']==isha and r['geography_sha256']==h['geography']['geography_sha256'] and r['drainage_sha256']==h['geography']['drainage_sha256'])
 do('intake_country_same_context',join[(r['country_id'],r['month'])]==(r['climate_run_id'],r['geography_version'],r['stable_grid_index'],period))
 do('intake_candidate_status',r['qualification']=='DIAGNOSTIC_ONLY' and r['allow_as_supply']=='False' and r['withdrawal_qualified']=='False')
 row(dict(kind='routed_upstream_volume',record_key=list(key),source_commit=commit,source_path=base+raw_i.name,source_sha256=isha,status='diagnostic_only',aggregation='monthly_integral',interval=period,value=float(r['runoff_upstream_m3']),unit='m3',missing_reason=None,version_key=r['geography_version']+'|'+r['drainage_version'],world_binding=None))
out={'purpose':'diagnostic source-row bridge only; never actual delivered supply','sources':[dict(commit=x[0],path=x[1],sha256=x[2]) for x in sorted(sources)],'derived_files':{n:sha(C/'results'/n) for n in ['country-month-handoff.tsv','intake-month-handoff.tsv']},'country_month':len(country),'intake_month':len(intake),'source_checks':dict(counts),'total_assertions':sum(counts.values()),'admission_results':dict(statuses),'production_admissions':0,'actual_F06_runtime_records':0,'actual_F10_receipts':0}
(P/'CLIMATE-BRIDGE-RESULTS.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n');print(out)
