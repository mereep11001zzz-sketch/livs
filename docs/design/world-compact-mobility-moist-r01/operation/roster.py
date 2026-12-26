#!/usr/bin/env python3
"""Scenario-only roster + utility gates. Exact source population; no observed qualification or utility data."""
from pathlib import Path
import argparse, collections as C, json, math, hashlib, sys
P=Path(__file__).resolve().parent.parent
OUT=Path(__file__).resolve().parent
DF='w123-demand/pilot-demand.json'; BASE='w123-transport/additional-Hstrict-summary.json'
HUBS=('N18-U04','N21-U05')
PRIO={'CLINIC':0,'SCHOOL':1,'WORK':2,'SHOP':3}
LICENSED={'teachers','licensed_clinicians','clinical_assistants'}

def load(f):return json.loads((P/f).read_text())
def sha(f):return hashlib.sha256((P/f).read_bytes()).hexdigest()
def blocks(opening):
    r=[]
    for a,b in opening:
        n=math.ceil((b-a)/390)
        for i in range(n):r.append([a+(b-a)*i//n,a+(b-a)*(i+1)//n])
    return r

def jobs_for_facility(f):
    """One worker per primary or relief job block; no cross-site reuse; relief same skill.
    Every primary duty span <=390min, break 30min if >240. Relief group <=3.
    """
    out=[]
    for bi,(a,b) in enumerate(blocks(f['opening_min'])):
        for sk,n in sorted(f['staff_by_role'].items()):
            for j in range(n):
                if b-a>240:
                    c=a+150+30*(j%3); work=[[a,c],[c+30,b]]
                    assert c+30<=b
                else: work=[[a,b]]
                out.append({'facility_id':f['facility_id'],'skill':sk,'block':bi,'duty_span_min':[a,b],'work_min':work,'job_kind':'primary'})
            if b-a>240:
                for i in range(math.ceil(n/3)):
                    c=a+150; end=c+30*min(3,n-3*i)
                    out.append({'facility_id':f['facility_id'],'skill':sk,'block':bi,'duty_span_min':[c,end],'work_min':[[c,end]],'job_kind':'break_relief'})
    return out

def workers_by_hub():
    d={r['hub_id']:r for r in load(DF)['pilots']}; out={}
    for hub in HUBS:
        p=d[hub]; g=p['base_activity_ledger']['groups_by_zone']; workers=sum(x['local_workers'] for x in g.values()); ext=sum(x['external_workers'] for x in g.values())
        ids=[]
        for e in p['base_activity_ledger']['episodes']:
            if e['resident_cohort']=='local_worker' and e['role']=='WORK':
                ids.extend({'worker_id':e['cohort_id']+'#%03d'%(i+1),'source_cohort_id':e['cohort_id'],'origin_zone':e['origin_zone'],'old_work_departure_hour':e['departure_hour'],'old_work_return_hour':e['return_departure_hour']} for i in range(e['persons']))
        assert len(ids)==workers and len({x['worker_id'] for x in ids})==workers
        out[hub]={'workers':workers,'external_workers_excluded':ext,'workers_exact':ids}
    return out

def data(ff,af=None):
    fi=load(ff); old={r['hub_id']:r['facility_allocations'] for r in load(BASE)}
    sys.path.insert(0,str(P/'w124-facilities'))
    from build import layout as proxy_layout
    out=[]
    original={(r['hub_id'],r['facility_id']):r for r in fi.get('original_roles_staffing',[])}
    for r in fi['facilities']:
        if r['hub_id'] not in HUBS: continue
        req=r['service_requirements']; st=req.get('staff_by_role') or r['layout']['staff_by_role']
        assert sum(st.values())==req['staff_required_simultaneous']
        out.append(dict(hub_id=r['hub_id'],facility_id=r['facility_id'],role=r['role'],node=r['node_id'],source='additional_candidate_design',geometry_eligible=bool(r['geometry_screen_pass']),persons_h=r['persons_h'],concurrent=r['concurrent'],opening_min=r['opening_min'],staff_by_role=st,kw=float(req['peak_connected_electric_kw_design']),water_l_day=float(req['potable_water_l_day_sizing']),utility_design_basis='W125 facility candidate design; no verified service'))
    # Preserve exact original budgets; sizing proxy only to form scenario comparisons.
    for h in HUBS:
        for r in old[h]:
            if '@' in r['id']:continue
            k=(h,r['id']);o=original.get(k,{}); st=o.get('staff_by_role')
            if r['role']=='TRANSIT':
                out.append(dict(hub_id=h,facility_id=r['id'],role='TRANSIT',node=r['node'],geometry_eligible=None,persons_h=r['persons_h'],concurrent=None,opening_min=r['opening_min'],staff_by_role=None,kw=None,water_l_day=None,source='prior station-reach proxy only',utility_design_basis='external transit staffing and operation unknown; not counted as operation'))
                continue
            if not r['persons_h'] or not r['concurrent']:
                out.append(dict(hub_id=h,facility_id=r['id'],role=r['role'],node=r['node'],geometry_eligible=False,persons_h=0,concurrent=0,opening_min=r['opening_min'],staff_by_role={},kw=0,water_l_day=0,source='original zero allocation',utility_design_basis='zero original capacity'))
                continue
            lay=proxy_layout(r['role'],r['concurrent'],r['persons_h']); st=st if st else lay['staff_by_role']; staff=sum(st.values())
            out.append(dict(hub_id=h,facility_id=r['id'],role=r['role'],node=r['node'],source='original capacity retained; geometry not checked',geometry_eligible=True,persons_h=r['persons_h'],concurrent=r['concurrent'],opening_min=r['opening_min'],staff_by_role=st,kw=round(lay['gross_area_m2']*.055+(3 if r['role']=='CLINIC' else 0),2),water_l_day=(r['concurrent']+staff)*25+(r['persons_h']*5 if r['role']=='CLINIC' else 0),utility_design_basis='W124 identical sizing rule applied to unverified original geometry as scenario proxy'))
    assert len(out)==len({(r['hub_id'],r['facility_id']) for r in out})
    assert len([r for r in out if r['source']=='additional_candidate_design'])==17
    lift=[]
    if af:
        ad=load(af)
        for pilot in ad.get('pilots',[]):
            if pilot.get('terrain')!='Hstrict':continue
            for e in pilot.get('added_edges',[]):
                if not e.get('geometry_pass',True) or 'lift' not in e.get('kind','').lower() and 'elevator' not in e.get('kind','').lower():continue
                # Use explicitly identified power from access design or a conservative flagged proxy.
                params=e.get('parameters') or {}
                kw=params.get('hypothetical_total_peak_power_kW',e.get('peak_connected_power_kw',params.get('peak_connected_power_kw',e.get('design_power_kw',params.get('design_power_kw',None)))))
                basis='access candidate declared connected load'
                if kw is None: kw=15.;basis='assumed 15kW connected peak per selected device; not motor sizing or verified'
                lift.append({'hub_id':pilot['hub_id'],'edge_id':e['id'],'kw':float(kw),'basis':basis,'operating_min':e.get('operating_min',[e.get('cycle',{}).get('opening_minutes',[300,1380])]),'actual_power_verified':False,'actual_inspection_and_maintenance_verified':False})
    return out,lift

def proportional(n, needs):
    """Largest remainder; one hypothetical skill per worker, based on required shifts."""
    if not needs:return {}
    total=sum(needs.values()); q={k:n*v/total for k,v in needs.items()}
    a={k:math.floor(x) for k,x in q.items()}
    for k in sorted(q,key=lambda k:(-(q[k]-a[k]),k))[:n-sum(a.values())]:a[k]+=1
    assert sum(a.values())==n
    return a

def job_audit(jobs_by_worker, facilities):
    counts=C.defaultdict(C.Counter)
    for w,j in jobs_by_worker.items():
        assert len(j['work_min'])<=2
        a,b=j['duty_span_min'];assert 0<b-a<=390
        tt=sum(z-y for y,z in j['work_min']); assert tt<=480
        for x,y in j['work_min']:
            assert a<=x<y<=b and y-x<=240
            for m in range(x,y):counts[j['facility_id'],m][j['skill']]+=1
    for f in facilities:
        for a,b in f['staffed_open_min']:
            for m in range(a,b):
                assert dict(counts[f['facility_id'],m])==f['staff_by_role'],(f['facility_id'],m,counts[f['facility_id'],m],f['staff_by_role'])
    return sum(j['duty_span_min'][1]-j['duty_span_min'][0] for j in jobs_by_worker.values())/60

SCENARIOS=[
 ('unknown_supply_gate',0,0,0,False,False,'No qualified workforce or utility connection demonstrated; no certified operation. Not evidence of actual outages.'),
 ('candidate_25pct',.25,1,1,True,False,'25% local workforce hypothetically available and program-matched skills; full modeled utilities.'),
 ('candidate_50pct',.5,1,1,True,False,'50% available and program-matched skills; full modeled utilities.'),
 ('candidate_75pct',.75,1,1,True,False,'75% available and program-matched skills; full modeled utilities.'),
 ('candidate_100pct_upper',1,1,1,True,False,'All local workers offered; theoretical upper only, ordinary economy displaced.'),
 ('targeted_25pct_upper',.25,1,1,True,False,'25% workforce and hypothetical exact skills planned per selected role; critical-role priority, no actual qualifications.'),
 ('targeted_50pct_upper',.5,1,1,True,False,'50% workforce and hypothetical exact skills planned per selected role; critical-role priority, no actual qualifications.'),
 ('targeted_75pct_upper',.75,1,1,True,False,'75% workforce and hypothetical exact skills planned per selected role; critical-role priority, no actual qualifications.'),
 ('targeted_100pct_upper',1,1,1,True,False,'All local workers and hypothetical exact skills planned per selected role; critical-role priority, no actual qualifications.'),
 ('qualified_shortage_75pct',.75,1,1,True,True,'75% available but licensed/education skill assumptions set to 50% of required quota.'),
 ('utility75_75pct',.75,.75,.75,True,False,'75% workforce with 75% of design peak connected power and potable supply, lifts reserve first.'),
 ('power_outage',.75,0,1,True,False,'Explicit synthetic outage; no backup assumed.'),
 ('water_outage',.75,1,0,True,False,'Explicit synthetic supply outage; no backup assumed.'),
]

def simulate(h,src,lifts,workers,sc):
    name,frac,pfrac,wfrac,assume,short,note=sc
    targeted=name.startswith('targeted_')
    fis=[dict(r) for r in src if r['hub_id']==h]; valid=[f for f in fis if f['geometry_eligible'] and f['persons_h']>0 and f['concurrent']>0]
    joblist={f['facility_id']:jobs_for_facility(f) for f in valid}
    needs=C.Counter(j['skill'] for v in joblist.values() for j in v)
    by=C.Counter(); pool_budget=math.floor(frac*workers['workers'])
    skillquota=proportional(pool_budget,needs)
    if short:
        for k in skillquota:
            if k in LICENSED:skillquota[k]=min(skillquota[k],needs[k]//2)
    # Frozen order tied to cohort, not random personal identity; availability is scenario only.
    avail={};i=0
    for sk,n in sorted(skillquota.items()):
        avail[sk]=workers['workers_exact'][i:i+n];i+=n
    assert i<=pool_budget<=workers['workers']
    target_pool=workers['workers_exact'][:pool_budget]
    if targeted: skillquota={}
    liftlist=[x for x in lifts if x['hub_id']==h]
    # Connected peak is sum of loads; no claim coincident actual demand.
    peak_full=sum(f['kw'] for f in valid)+sum(x['kw'] for x in liftlist)
    water_full=sum(f['water_l_day'] for f in valid)
    peak_limit=pfrac*peak_full;water_limit=wfrac*water_full
    lift_open=[];lift_kw=0
    for x in sorted(liftlist,key=lambda x:x['edge_id']):
        yes=assume and lift_kw+x['kw']<=peak_limit+1e-8 and peak_limit>0
        if yes:lift_kw+=x['kw']
        lift_open.append(dict(x,power_scenario_eligible=yes,operator_maintenance_verified=False,conditional_edge_enabled=yes))
    capacity_kw=lift_kw;water=0;assigned={};selected=set();reason={}
    # Full-day facility allocation atomic; no partial windows or phantom open-on-one-shift.
    # Critical services before ordinary sites, deterministic within same role. Policy sensitivity only.
    for f in sorted(valid,key=lambda f:(PRIO[f['role']],0 if f['source'].startswith('original') else 1,f['facility_id'])):
        id=f['facility_id']; bs=joblist[id]; tmpneeds=C.Counter(j['skill'] for j in bs)
        why=[]
        if not assume:why.append('actual_qualification_and_supply_unverified')
        if (len(target_pool)<len(bs) if targeted else any(len(avail.get(sk,[]))<n for sk,n in tmpneeds.items())):why.append('hypothetical_skill_roster_shortage')
        if capacity_kw+f['kw']>peak_limit+1e-8 or peak_limit<=0:why.append('connected_power_budget_shortage')
        if water+f['water_l_day']>water_limit+1e-8 or water_limit<=0:why.append('water_budget_shortage')
        if why:reason[id]=why;continue
        # atomic enrollment, one slot per worker; no separate ordinary-worker double count
        for j in bs:
            w=(target_pool.pop(0) if targeted else avail[j['skill']].pop(0)); wid=w['worker_id']
            if targeted: skillquota[j['skill']]=skillquota.get(j['skill'],0)+1
            assert wid not in assigned
            assigned[wid]=dict(j,worker_id=wid,source_cohort_id=w['source_cohort_id'],origin_zone=w['origin_zone'],actual_skill_verified=False)
        capacity_kw+=f['kw'];water+=f['water_l_day'];selected.add(id)
    for f in fis:
        id=f['facility_id']
        if f['role']=='TRANSIT':
            f.update(staffed_open_min=[],conditional_persons_h=None,conditional_concurrent=None,opening_min_for_replay=f['opening_min'],persons_h_for_replay=f['persons_h'],concurrent_for_replay=None,operating_status='station_reach_proxy_only_external_unknown',conditional_open=None,reasons=['external_transit_operation_not_modeled'])
        else:
            isopen=id in selected
            f.update(staffed_open_min=f['opening_min'] if isopen else [],conditional_persons_h=f['persons_h'] if isopen else 0,conditional_concurrent=f['concurrent'] if isopen else 0,opening_min_for_replay=f['opening_min'],persons_h_for_replay=f['persons_h'] if isopen else 0,concurrent_for_replay=f['concurrent'] if isopen else 0,operating_status='conditional_full_day_gate' if isopen else 'not_open_under_scenario',conditional_open=isopen,reasons=reason.get(id,[] if isopen else ['geometry_or_prior_capacity_unavailable']))
        f['actual_operating_verified']=False
    hours=job_audit(assigned,fis)
    assert len(assigned)<=pool_budget and capacity_kw<=peak_limit+1e-8 and water<=water_limit+1e-8
    # Staff removed from ordinary-job roster in this candidate allocation, not extra people.
    # W123 demand replay has same trip destinations; staff job travel and old ordinary-job substitution are not thereby proven.
    sourced={x['worker_id'] for x in workers['workers_exact']}
    assert set(assigned)<=sourced
    ordinary=sorted(sourced-set(assigned))
    assert len(assigned)+len(ordinary)==workers['workers']
    return {'scenario':name,'hub_id':h,'hypothesis':note,'local_worker_count_exact':workers['workers'],'excluded_external_workers':workers['external_workers_excluded'],'staff_candidate_budget':pool_budget,'hypothetical_skill_quota':skillquota,'skill_allocation_policy':'targeted hypothetically qualified selected roster' if targeted else 'fixed proportional hypothetical skill pool','required_staff_slots_with_breaks':sum(needs.values()),'required_staff_slots_by_skill':dict(needs),'assigned_staff_count':len(assigned),'remaining_worker_count':len(ordinary),'assigned_staff':list(assigned.values()),'ordinary_unassigned_worker_ids':ordinary,'total_rostered_duty_hours':hours,'design_peak_kw_full':peak_full,'scenario_peak_kw_limit':peak_limit,'allocated_connected_kw':capacity_kw,'design_water_l_day_full':water_full,'scenario_water_l_limit':water_limit,'allocated_water_l':water,'lift_power_reserved_kw':lift_kw,'lift_power_rows':lift_open,'count_geometry_eligible_with_positive_prior_capacity':len(valid),'conditional_open_sites':len(selected),'facilities':fis,'staffed_return_travel_not_proven':True,'actual_qualification_supply_verified':False}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--facility-source',default='w125-facilities/facility-candidates.json');ap.add_argument('--access-source',default='w125-access/compact-network.json');ap.add_argument('--provisional',action='store_true');ap.add_argument('--tag',default='');args=ap.parse_args()
    ff=args.facility_source;af=args.access_source if (P/args.access_source).exists() else None
    src,lifts=data(ff,af); workers=workers_by_hub()
    rows=[simulate(h,src,lifts,workers[h],sc) for sc in SCENARIOS for h in HUBS]
    other_lifts=[]
    for name,frac,pfrac,wfrac,assume,short,note in SCENARIOS:
        for hub in sorted({x['hub_id'] for x in lifts}-set(HUBS)):
            ls=[e for e in lifts if e['hub_id']==hub]; full=sum(e['kw'] for e in ls); left=pfrac*full
            edge_rows=[]
            for e in sorted(ls,key=lambda x:x['edge_id']):
                ok=assume and left+1e-9>=e['kw'] and pfrac>0
                if ok:left-=e['kw']
                edge_rows.append(dict(e,conditional_edge_enabled=ok,operator_maintenance_verified=False))
            other_lifts.append({'scenario':name,'hub_id':hub,'scope':'Lift design-load-only outside N18/N21 facility scope; no facility or regional utility capacity proven.','lift_edges':edge_rows,'peak_kw_full':full,'peak_kw_scenario_limit':pfrac*full})
    out={'other_hub_lift_power_only':other_lifts,'scope':'Conditional full-day facility gate/roster budget, not actual worker identities, construction, access, qualifications, supply, actual lift inspection/maintenance or exterior transit service. Candidate staff partitioned from existing local WORK cohorts; daily replay gates do not verify commute reassignment. Worker jobs not duplicated as ordinary facility staff. Original facility utilities sized only with W124 design proxy. Lift connected power reserved, but staffing/utility and certified operation distinct. All fractions hypothetical.','provisional':args.provisional,'source_sha256':{f:sha(f) for f in [DF,BASE,ff,'w124-facilities/build.py']+([af] if af else [])},'counter_scope':HUBS,'results':rows}
    (OUT/(args.tag+'operation-scenarios.json')).write_text(json.dumps(out,indent=1)+'\n')
    summary=[]
    for r in rows:
        summary.append({k:r[k] for k in ['scenario','hub_id','local_worker_count_exact','staff_candidate_budget','required_staff_slots_with_breaks','assigned_staff_count','remaining_worker_count','design_peak_kw_full','scenario_peak_kw_limit','allocated_connected_kw','design_water_l_day_full','scenario_water_l_limit','allocated_water_l','lift_power_reserved_kw','count_geometry_eligible_with_positive_prior_capacity','conditional_open_sites']})
    (OUT/(args.tag+'operation-summary.json')).write_text(json.dumps({'provisional':args.provisional,'source_sha256':out['source_sha256'],'rows':summary},indent=2)+'\n')
    # Adapter rows as explicit gate-only replay input. TRANSIT remains original reach proxy and not operation.
    replay={name:{'facility_rows':[],'disabled_power_edge_refs':[]} for name,*_ in SCENARIOS}
    for r in rows:
        outrow=replay[r['scenario']]
        outrow['facility_rows'] += [dict(hub_id=f['hub_id'],facility_id=f['facility_id'],node=f['node'],persons_h=f['persons_h_for_replay'],concurrent=f['concurrent_for_replay'],opening_min=f['opening_min_for_replay'],conditional_open=f['conditional_open'],actual_operating_verified=False,reason=f['reasons']) for f in r['facilities'] if f['role']!='TRANSIT']
        outrow['disabled_power_edge_refs'] += [dict(hub_id=r['hub_id'],edge_id=e['edge_id']) for e in r['lift_power_rows'] if not e['conditional_edge_enabled']]
    for r in other_lifts:
        replay[r['scenario']]['disabled_power_edge_refs'] += [dict(hub_id=r['hub_id'],edge_id=e['edge_id']) for e in r['lift_edges'] if not e['conditional_edge_enabled']]
    (OUT/(args.tag+'operation-adapter.json')).write_text(json.dumps({'scope':'Gate-only comparison. Staffing job/commute reassignment not re-simulated; TRANSIT unchanged station reach proxy; disabled power edges not actual failure observations.', 'provisional':args.provisional,'scenarios':replay},indent=2)+'\n')
    for r in summary:print(r['scenario'],r['hub_id'],'open',r['conditional_open_sites'],'/',r['count_geometry_eligible_with_positive_prior_capacity'],'staff',r['assigned_staff_count'],'/',r['staff_candidate_budget'],'required',r['required_staff_slots_with_breaks'])
if __name__=='__main__':main()
