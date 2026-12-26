"""Translate conditional regional *fraction served* to finite synthetic district source budgets.
Independent 14-day comparisons reset to identical local initial stock. No real site/capacity."""
import csv,json,hashlib,math,importlib.util
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
fpath=W/'w134-food/seasonal-balance.csv';sum_path=W/'w134-food/country-scenario-summary.csv';dpath=W/'w134-district/build.py'
dresult=W/'w134-district/results.json'
spec=importlib.util.spec_from_file_location('district_quota',dpath);dist=importlib.util.module_from_spec(spec);spec.loader.exec_module(dist)
def read(p):return list(csv.DictReader(open(p)))
rows=[x for x in read(fpath) if x['country_id']=='P147']
summ={x['scenario']:x for x in read(sum_path) if x['country_id']=='P147'}
orig=json.load(open(dresult));clock=orig['world_clock']
assert clock['day_minutes']==1440 and clock['real_seconds_per_game_day']==7200
assert orig['boundary']['national_id'] is None
# Fixed W132/133 P147 life water demand urban120 rural80 L/person/day.
# No proportional assignment of national actual resources/stock to independent test district.
checks=[]
def ck(name,v):checks.append({'id':name,'pass':bool(v)});assert v,name
data=[];daily=[]
cfgs={'meal_source_cap':384,'water_source_cap_l':2800}
_,base_days,base_summary=dist.execute('base',cfgs)
ck('full hypothetical quotas reproduce normal consumed & end',base_summary['consumed']==orig['summary'][0]['consumed'] and base_summary['end']==orig['summary'][0]['end'])
for x in rows:
    s=x['scenario'];season=int(x['season']);n=summ[s];pop=int(n['population']);urban=int(n['urban']);rural=int(n['rural'])
    ck(s+' '+str(season)+' fixed pop',pop==243422 and urban+rural==pop)
    md=3*pop*14;wd=(120*urban+80*rural)*14/1000
    mshort=float(x['food_unmet_equiv']);wshort=float(x['life_net_water_unmet_m3'])
    ck(s+' '+str(season)+' range',-0.01<=mshort<=md+0.01 and -0.01<=wshort<=wd+0.01)
    # Solver residual <=0.01 (meal equiv or m³) treated as arithmetic tolerance only before mapping.
    mf=1 if abs(mshort)<=.01001 else min(1,max(0,1-mshort/md))
    wf=1 if abs(wshort)<=.01001 else min(1,max(0,1-wshort/wd))
    # Convert dimensionless fractions to finite local external source caps, round downward.
    local={'meal_source_cap':math.floor(384*mf+1e-9),'water_source_cap_l':math.floor(2800*wf+1e-9)}
    label=f'{s}-season{season}'
    log,days,summary=dist.execute(label,local)
    ck(label+' no extra source fill',summary['initial']['meal_equiv']==base_summary['initial']['meal_equiv']-(384-local['meal_source_cap']) and summary['initial']['water']==base_summary['initial']['water']-(2800-local['water_source_cap_l']))
    ck(label+' same 14-day world clock and 41 plan refs',len(days)==14 and sum(z['action'].startswith('plan-replay:') for z in log)==14*41)
    ck(label+' all resource balances',all(summary['initial'][u]==summary['end'][u]+summary['consumed'].get(u,0) for u in summary['initial']))
    ck(label+' no negative or added person',all(z['quantity']>=0 and (not z['actor'].startswith('liv:') or z['actor'] in orig['people_ids']) for z in log))
    data.append({'scenario':s,'regional_season':season,'regional_population_candidate':pop,'regional_food_served_fraction':mf,'regional_life_water_served_fraction':wf,
                 'local_external_meal_cap':local['meal_source_cap'],'local_pipe_water_cap_l':local['water_source_cap_l'],
                 'planned_meal_ok':sum(z['meal_planned_ok'] for z in days),'planned_meal_blocked':sum(z['planned_meal_blocked'] for z in days),
                 'supplemental_meal_budget_ok_days':sum(z['supplemental_ok'] for z in days),'meal_units_consumed':summary['consumed'].get('meal_equiv',0),'water_units_consumed_l':summary['consumed'].get('water',0),
                 'unfulfilled_orders':len(summary['unfulfilled_orders']),'water_blocked_l':sum(z['water_blocked'] for z in days),
                 'actual_district_country_id':None,'actual_supply_capacity':None})
    daily.extend(days)
# explicit degenerate quota verifies stock and demand not manufactured
log,days,summary=dist.execute('negative_zero_source',{'meal_source_cap':0,'water_source_cap_l':0})
ck('zero-source negative meals and water rejected',sum(z['planned_meal_blocked'] for z in days)>0 and sum(z['water_blocked'] for z in days)>0)
out={'scope':'conditional severity mapping not actual geography or resource allocation','source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [fpath,sum_path,dpath,dresult]},
     'regional_country_reference':'P147 only; local district not assigned to any country','scenario_season_count':len(data),
     'world_clock':clock,'people_ids':orig['people_ids'],'normal_local_caps':cfgs,'rows':data,'checks':checks,'passed':len(checks),
     'limits':['each season separately resets same local initial stocks; not continuous 56-day replay','regional served fractions are conditional LP output, not actual delivery allocations','caps = floor of baseline artificial source capacity times served fraction; no population-based scaling or actual site claimed','14 world days local and regional hypothesis have common clock, not validated climate calendar','meal units not nutrition or mass, L water vs m³ conversion explicit for demand denominator','district game/physical transport/facility/real supply not verified']}
(P/'regional-district-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
for name,arr in [('regional-district-quota.csv',data),('regional-district-daily.csv',daily)]:
 with open(P/name,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(arr[0]));w.writeheader();w.writerows(arr)
print(len(data),'scenario seasons',len(checks),'checks')
for q in data:print(q['scenario'],q['regional_season'],q['local_external_meal_cap'],q['local_pipe_water_cap_l'],q['planned_meal_ok'],q['water_blocked_l'])
