import json,copy,hashlib,math,gzip,sys
from pathlib import Path
from solver import simulate
P=Path('w127-utility')
BASE=Path('w126-utilities/utility-scenarios.json')
REF=Path('w126-access/pruned-3.0.json')
base=json.load(BASE.open())
ref=json.load(REF.open())
SC=[i['scenario_id'] for i in base['scenarios']]
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def pilots(d):return {x['hub_id']:x for x in d['pilots'] if x['terrain']=='Hstrict'}
def polygon_area(points):return abs(sum((a[0]-points[0][0])*(b[1]-points[0][1])-(a[1]-points[0][1])*(b[0]-points[0][0]) for a,b in zip(points,points[1:]+points[:1])))/2
def station_area(t):
 return polygon_area(t['common_circulation_polygon_xy_m'])+sum(sum(polygon_area(v) for k,v in dock['polygons_xy_m'].items() if k!='common_circulation') for dock in t['docks'])
def minsum(row,g):return sum(b-a for x in row[g] for a,b in x['utility_windows_min'])
def run(name,station_path,watts_per_m2=10):
    D=copy.deepcopy(base)
    old=pilots(ref)
    now=pilots(json.load(open(station_path)))
    changes=[]
    for h,N in D['network'].items():
       p=now[h];o=old[h]
       O={x['node_id']:x for x in o['terminal_nodes']}; T={x['node_id']:x for x in p['terminal_nodes']}
       E={x['id']:x for x in p['added_edges'] if x['kind']=='inclined_lift'}
       oe={x['id']:x for x in o['added_edges'] if x['kind']=='inclined_lift'}
       assert set(O)==set(T)
       assert set(E)==set(oe)
       for l in N['loads']:
           old_kw=l['kw']
           if l['kind']=='lift':
              x=E[l['id']];y=oe[l['id']]
              assert x['from']==y['from'] and x['to']==y['to']
              assert x['points_xyz_m']==y['points_xyz_m']
              l['kw']=x['parameters']['hypothetical_total_peak_power_kW']
              l['persons_h']=x['provisional_persons_per_hour']
           elif l['kind']=='terminal':
              t=T[l['node_id']];told=O[l['node_id']]
              delta=max(0., station_area(t)-station_area(told))
              l['kw']+=delta*watts_per_m2/1000
           else:continue
           changes.append(dict(hub=h,id=l['id'],old_kw=old_kw,new_kw=l['kw'],delta_kw=l['kw']-old_kw))
       N['base_connected_kw']=sum(l['kw'] for l in N['loads'] if l['kind']!='terminal')
       N['station_equipment_kw']=sum(l['kw'] for l in N['loads'] if l['kind']=='terminal')
       assert N['segments']==base['network'][h]['segments']
       assert N['power_source_capacity_kw']==base['network'][h]['power_source_capacity_kw']
    D.update(status='conditional fixed W126 source and branch capacity sensitivity only',source_sha256={str(BASE):sha(BASE),str(REF):sha(REF),str(station_path):sha(station_path)},lighting_extra_w_m2_assumption=watts_per_m2,load_delta=changes)
    D['scenarios']=[dict(scenario_id=sc,hubs=[simulate(h,n,sc) for h,n in D['network'].items()]) for sc in SC]
    DR=P/name;DR.mkdir(exist_ok=True)
    raw=json.dumps(D,separators=(',',':'),ensure_ascii=False).encode()
    (DR/'utility-scenarios.json').write_bytes(raw)
    (DR/'utility-scenarios.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    metrics=[]
    for s in D['scenarios']:
      b=next(x for x in base['scenarios'] if x['scenario_id']==s['scenario_id'])
      for r in s['hubs']:
        h=r['hub_id']; rb=next(x for x in b['hubs'] if x['hub_id']==h)
        N=D['network'][h]
        metrics.append(dict(scenario=s['scenario_id'],hub=h,source_capacity_kw=N['power_source_capacity_kw'],connected_kw=N['base_connected_kw']+N['station_equipment_kw'],peak_draw_kw=max(x['power_source_draw_kw'] for x in r['slots']),facility_minutes=minsum(r,'facilities'),facility_delta=minsum(r,'facilities')-minsum(rb,'facilities'),lift_minutes=minsum(r,'lifts'),lift_delta=minsum(r,'lifts')-minsum(rb,'lifts'),source_kwh=r['daily_totals']['power_source_kwh'],source_kwh_delta=r['daily_totals']['power_source_kwh']-rb['daily_totals']['power_source_kwh'],water_delivered_l=r['daily_totals']['water_delivered_l'],water_final_l=r['water_final_l']))
    (DR/'metrics.json').write_text(json.dumps(metrics,indent=2))
    print(name,len(changes),[(h,round(n['base_connected_kw']+n['station_equipment_kw'],3),round(n['power_source_capacity_kw'],3)) for h,n in D['network'].items()])
    if name=='baseline':
       assert D['scenarios']==base['scenarios'],'W126 regression mismatch'
if __name__=='__main__':
    if len(sys.argv)>1:run(sys.argv[1],Path(sys.argv[2]),float(sys.argv[3]) if len(sys.argv)>3 else 10)
    else:run('baseline',REF)
