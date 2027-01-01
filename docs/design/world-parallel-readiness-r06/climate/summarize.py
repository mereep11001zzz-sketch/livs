from pathlib import Path
import json
P=Path(__file__).parent
Q=P.parents[1]/'parallel-r05'/'climate'
def rd(path):return json.loads(path.read_text())
s={'scope':'R06 rotating shallow-water height/PV, limited exact analytic benchmark only; diagnostic, not adopted','global_qualified':False,'f06_qualified_rows_produced':0,'actual_supply_rows':0,'production_authorization':False,'new_skill_recognized':0,'prior_short_and_long_preserved':True,'prior_long_checks':{'passed':14,'failed':4},'groups':{},'finest_long':[]}
for x in rd(Q/'LONG-TIME-RESULTS.json')['runs']:
 if x['level']==4:s['finest_long'].append({k:x[k] for k in ['method','case','height_relative','velocity_relative','pv_relative','energy_dynamic_relative','completed']})
for fn in ['REFINED-LONG','LOCAL-RESULTS','ABLATION-RESULTS','LOCAL-ADJOINT-RESULTS','LOCAL-SPLIT-RESULTS']:
 d=rd(P/(fn+'.json'));s['groups'][fn]={'attempted':len(d['runs']),'completed':sum(x['completed'] for x in d['runs']),'passed':d['passed'],'failed':d['failed']}
 for x in d['runs']:
  if x['level']==4 and x.get('horizon',2)==2:
   record={k:x.get(k) for k in ['case','height_relative','velocity_relative','pv_relative','energy_dynamic_relative','completed','error']}
   record['method']=x.get('method',fn+' '+str(x.get('flux_fraction',''))+' '+str(x.get('mass_fraction',''))+'/'+str(x.get('curl_fraction','')))
   s['finest_long'].append(record)
s['best_moving_height']=min((x for x in s['finest_long'] if x['case']=='moving' and x['completed']),key=lambda x:x['height_relative'])
s['replay']='OPENBLAS_NUM_THREADS=1 bash reproduce.sh; sha256sum -c replay-before.sha256'
(P/'TRACK-SUMMARY.json').write_text(json.dumps(s,indent=2)+'\n')
