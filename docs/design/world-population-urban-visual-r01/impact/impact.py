"""WORLD104 candidate-only population impact audit. Reads fixed baseline; outputs separate projections. No runtime."""
from pathlib import Path
import csv,json,gzip,sys,hashlib,os
from collections import defaultdict,Counter
P=Path(__file__).resolve().parent
BASE=Path(os.environ.get('W104_BASE_INPUTS','/tmp/livs-w100/inputs'))
SRC=Path(os.environ.get('W104_DESIGN_ROOT','/tmp/livs-w101-integration/country-source/docs/design'))
FILES={k:next(BASE.glob(f'world-{k}-r01__*zone*')) for k in 'utilities employment demography education health commerce culture digital safety-network housing food'.split()}
def load(f):return json.load(gzip.open(f) if f.suffix=='.gz' else f.open())
raw={k:load(f) for k,f in FILES.items()}
old={}
for k,rs in raw.items():old[k]={r.get('zone_id',r.get('id')):r for r in rs}
zids=list(old['utilities']); assert len(zids)==528
LEDGER=Path(os.environ.get('W104_LEDGER','/tmp/livs-w101-country/country-ledger.json.gz'))
ledger=load(LEDGER);countries={r['country_id']:r for r in ledger['rows']}
I={r['country_id']:r for r in load(SRC/'world-industry-r01/country-industry-review-candidates.json')}
def split(n,w,keys=None):
    den=sum(w)
    if not den:
        assert n==0
        return [0]*len(w)
    out=[n*x//den for x in w];rem=n-sum(out)
    for i in sorted(range(len(w)),key=lambda i:(-(n*w[i]%den), keys[i] if keys else i))[:rem]:out[i]+=1
    return out
def rp(n,p,d=100):return (n*p+d//2)//d
def keyed(names,vals):return dict(zip(names,vals))
def largest_remainder(nums,den,keys):
    out=[n//den for n in nums]; k=rp(sum(nums),1,den)-sum(out)
    for i in sorted(range(len(nums)),key=lambda i:(-(nums[i]%den),keys[i]))[:k]:out[i]+=1
    return out
byp=defaultdict(list)
for zid in zids:byp[old['utilities'][zid]['country_id']].append(zid)
def old_counts():
    return {k:(r['people']['population_candidate'],r['people']['urban_candidate']) for k,r in countries.items()}
def check_candidate(counts):
    assert set(counts)==set(countries)
    assert all(type(p)==int and type(u)==int and 0<=u<=p for p,u in counts.values())
    assert sum(p for p,u in counts.values())==500000000
    assert sum(u for p,u in counts.values())==350000000
def zones_for(counts):
    check_candidate(counts)
    out={}
    for cid,(pop,urban) in counts.items():
        uz=[z for z in byp[cid] if old['utilities'][z]['kind']=='urban_catchment'];rz=[z for z in byp[cid] if z not in uz];assert len(rz)==1
        # Explicit temporary projection only: keep old within-country relative weights; no spatial grid is created.
        parts=split(urban,[old['utilities'][z]['population'] for z in uz],uz)
        out.update(zip(uz,parts));out[rz[0]]=pop-urban
    return out
rates={'grocery':(34,39,1),'diner':(8,3,1),'transit':(10,3,1),'clinic':(10,10,100),'repair':(4,4,100),'clothes':(10,7,100),'leisure':(18,12,100)}
def compute(counts):
    zp=zones_for(counts)
    N={cid:{} for cid in countries}
    cids=list(countries)
    for k,(u,r,den) in rates.items():
        q=largest_remainder([counts[cid][1]*u+(counts[cid][0]-counts[cid][1])*r for cid in cids],den,cids)
        for cid,x in zip(cids,q):N[cid][k]=x
    Z={zid:{} for zid in zids}
    rolekeys=list('FMTCSHEDAR')
    demandbase={'urban':[6,14,10,10,20,10,8,8,8,6],'rural':[25,10,9,10,15,8,7,3,5,8]}
    supplybase={'urban':[7,11,10,9,22,8,8,7,10,8],'rural':[28,9,9,9,14,6,6,3,7,9]}
    roletags=[['B03'],['B01','B02','B04','B05','M01'],['B02'],['B05','B07'],['B03','B04'],['B06'],['B06','B08'],['B01','B08'],[],['R01']]
    agekeys=['0_17','18_29','30_64','65_plus']
    for zid in zids:
        pop=zp[zid];u=old['utilities'][zid];cid=u['country_id'];kind='urban' if u['kind']=='urban_catchment' else 'rural'
        z=Z[zid];z.update(zone_id=zid,country_id=cid,kind=kind,population=pop,urban_population=pop if kind=='urban' else 0)
        ages=split(pop,[21,17,45,17]);part=[rp(a,p) for a,p in zip(ages,[0,65,80,20])]
        z['age']=keyed(agekeys,ages);z['available_people']=sum(part);z['planned_slots']=rp(pop,46 if kind=='urban' else 37)
        i=I[cid];tags=set(i['sector_survey_ids']);weights=[w+(2 if set(t)&tags and r!='R' else 0) for w,t,r in zip(demandbase[kind],roletags,rolekeys)]
        adj=round((i['skill_capital_prior']['training']-.5)*6);sup=[max(1,w+(adj if r in 'HED' else 0)) for w,r in zip(supplybase[kind],rolekeys)]
        z['work_demand']=keyed(rolekeys,split(z['planned_slots'],weights));z['skill_interest']=keyed(rolekeys,split(z['available_people'],sup));z['group_match']={k:min(z['work_demand'][k],z['skill_interest'][k]) for k in rolekeys};z['group_match_ceiling']=sum(z['group_match'].values())
        g=(pop*(100 if kind=='urban' else 50)+5000)//10000
        alloc=split(pop-g,[21,31,22,16,7,3] if kind=='urban' else [14,25,24,20,11,6]);hh=[n//(j+1) for j,n in enumerate(alloc)];hh[0]+=pop-g-sum(n*(j+1) for j,n in enumerate(hh))
        z['household_sizes']=keyed(map(str,range(1,7)),hh);z['households']=sum(hh);z['group_residents']=g;z['stock_goal']=rp(sum(hh),105)
        z['water_l_14d']=pop*(120 if kind=='urban' else 80)*14;z['electricity_Wh_14d']=pop*(3500 if kind=='urban' else 2000)*14;z['wastewater_l_14d']=z['water_l_14d']*8//10
    for kind in ['urban','rural']:
        ids=[z for z in zids if Z[z]['kind']==kind];nums=[Z[z]['population']*(3 if kind=='urban' else 2) for z in ids]
        ans=[n//10 for n in nums];more=sum(nums)//10-sum(ans)
        for j in sorted(range(len(ids)),key=lambda j:(-(nums[j]%10),ids[j]))[:more]:ans[j]+=1
        for zid,x in zip(ids,ans):Z[zid]['connections']=x
    # W87 national grocery total split by exact share, diner residual. W96 repair/cloth/leisure weights by zone order.
    for cid,group in byp.items():
        rr=[Z[z] for z in group];pop=counts[cid][0]
        if pop:
            gro=split(N[cid]['grocery'],[z['population'] for z in rr],group)
        else:gro=[0]*len(rr)
        for z,g in zip(rr,gro):z['grocery']=g;z['diner']=42*z['population']-g
        for cat in ['repair','clothes','leisure']:
            ws=[z['households'] if cat=='repair' else z['population']*(13 if cat=='leisure' and z['kind']=='urban' else 10) for z in rr]
            for z,x in zip(rr,split(N[cid][cat],ws)):z[cat]=x
        # W94 finer W92 youth band counts are national split of uniform under-18 weights followed by zone remainders.
        total_y=sum(z['age']['0_17'] for z in rr);annual=split(total_y,[100]*18)
        remainder=[sum(annual[a:b]) for a,b in [(0,6),(6,12),(12,15),(15,18)]]
        for z in rr:
            youth=split(z['age']['0_17'],remainder);remainder=[a-b for a,b in zip(remainder,youth)]
            pol=old['education'][z['zone_id']]['education_policy_candidate'];voc=rp(youth[3],{'P':25,'M':35,'V':50}[pol])
            k=z['kind']; gap=z['planned_slots']-z['group_match_ceiling']
            d=[rp(youth[0],40 if k=='urban' else 30),youth[1],youth[2],youth[3]-voc,voc,rp(z['age']['18_29'],35 if k=='urban' else 22),rp(gap,20)]
            staff_need=[(n+c-1)//c for n,c in zip(d,[12,24,22,22,16,20,12])]
            qualified=rp(z['skill_interest']['E'],12);alloc=split(min(sum(staff_need),qualified),staff_need)
            ceilings=[min(n,rp(n,90 if k=='urban' else 75),a*c,rp(n,92 if k=='urban' else 80)) for n,a,c in zip(d,alloc,[12,24,22,22,16,20,12])]
            z['education_demand']=sum(d);z['education_ceiling']=sum(ceilings);z['education_stages']=d
        assert remainder==[0]*4
    rr=[Z[z] for z in zids]
    weights=[sum(z['age'][k]*w for k,w in zip(agekeys,[2,1,2,3])) for z in rr]
    clinic=split(50_000_000,weights);refs=split(10_000_000,clinic);em=split(1_000_000,[z['population'] for z in rr]);beds=split(5_000_000,weights);pharm=split(30_000_000,clinic);care=split(153_000_000,[z['age']['65_plus']*5+z['population']-z['age']['65_plus'] for z in rr])
    for j,z in enumerate(rr):
        d=[clinic[j]-refs[j],refs[j],em[j],beds[j],pharm[j],care[j]]
        req=[n*p for n,p in zip(d,[1,2,3,4,1,1])];avail=rp(z['skill_interest']['H'],12)*56;alloc=split(min(sum(req),avail),req)
        lim=[min(n,a//p,rp(n,90 if z['kind']=='urban' else 75)) for n,a,p in zip(d,alloc,[1,2,3,4,1,1])]
        z['health_demand']=keyed(['primary','specialist','emergency','inpatient','pharmacy','care'],d);z['health_ceiling']=keyed(['primary','specialist','emergency','inpatient','pharmacy','care'],lim)
        # W96 synthetic commercial baseline. Existing source uses W91 match ceilings as skill_S/R, confirm via replay.
        cats=['grocery','diner','repair','clothes','leisure'];points=[1,6,80,20,30];urban=z['kind']=='urban';connected=bool(old['commerce'][z['zone_id']]['domestic_routes'])
        w=[z[cats[i]]*points[i] for i in [0,1,3,4]];sb=(z['group_match']['S']//4)*500;rb=(z['group_match']['R']//5)*500
        alloc=split(min(sb,sum(w)),w);allot=[alloc[0],alloc[1],min(rb,z['repair']*80),alloc[2],alloc[3]]
        stock=[85,70,60,70,65] if urban else [72,52,45,52,48]
        access=[90,88,84,86,82] if urban else [68,62,58,60,55]
        if urban and not connected:stock=[x-8 for x in stock];access=[x-7 for x in access]
        z['commerce_ceiling']={k:min(z[k],int(z[k]*(s/100)),int(z[k]*(a/100)),b//p) for k,s,a,b,p in zip(cats,stock,access,allot,points)}
        n=z['connections'];local=n//4;remote=n-local;pool=min(n,n*85//100,n*(80 if urban else 65)//100);ls=n*30//100;trunk=n*(85 if urban else 60)//100
        a=min(local,ls,pool*local//n) if n else 0;b=min(remote,trunk,pool-a) if n else 0;a=min(local,ls,pool-b)
        z['digital_connected_normal']=a+b
        z['culture_leisure_demand']=z['leisure'];z['culture_leisure_ceiling']=z['commerce_ceiling']['leisure'];z['safety_emergency_demand']=d[2];z['safety_emergency_ceiling']=lim[2]
    return N,Z
def baseline_check(N,Z):
    issues=[];checks=0
    for id,z in Z.items():
        o=old
        pairs={
        'age':(z['age'],o['employment'][id]['age_cohorts']),
        'work':(z['work_demand'],o['employment'][id]['work_demand_envelope']),
        'skills':(z['skill_interest'],o['employment'][id]['skill_interest_envelope']),
        'match':(z['group_match'],o['employment'][id]['local_group_match_ceiling']),
        'household':(z['households'],o['demography'][id]['household_count_candidate']),
        'household_sizes':(z['household_sizes'],o['demography'][id]['cohabitation_household_size_counts']),
        'housing_goal':(z['stock_goal'],o['housing'][id]['stock_goal_candidate']),
        'water':(z['water_l_14d'],o['utilities'][id]['water_l_14d']),
        'electricity':(z['electricity_Wh_14d'],o['utilities'][id]['electricity_Wh_14d']),
        'wastewater':(z['wastewater_l_14d'],o['utilities'][id]['wastewater_potential_l_14d_if_full_water_delivered']),
        'connections':(z['connections'],o['utilities'][id]['simultaneous_connection_envelope']),
        'food_meals':(z['grocery']+z['diner'],o['food'][id]['total_meal_envelope_14d']),
        'education_demand':(z['education_demand'],sum(o['education'][id]['stage_demand_seats'].values())),
        'education_ceiling':(z['education_ceiling'],sum(o['education'][id]['stage_service_ceiling'].values())),
        'health_demand':(z['health_demand'],o['health'][id]['request_envelope']),
        'health_ceiling':(z['health_ceiling'],o['health'][id]['service_ceiling']),
        'commerce_ceiling':(z['commerce_ceiling'],{k:y['service_ceiling'] for k,y in o['commerce'][id]['scenarios']['base'].items()}),
        'commerce_demand':({k:z[k] for k in ['grocery','diner','repair','clothes','leisure']},o['commerce'][id]['demand']),
        'digital':(z['digital_connected_normal'],sum(o['digital'][id]['scenarios']['normal'][k] for k in ['local_connected','remote_connected'])),
        'culture':(z['culture_leisure_demand'],o['culture'][id]['demand_14d']),
        'culture_ceiling':(z['culture_leisure_ceiling'],o['culture'][id]['prior_W96_service_ceiling']),
        'safety':(z['safety_emergency_ceiling'],o['safety-network'][id]['medical_service_ceiling_W95'])
        }
        for k,(a,b) in pairs.items():
            checks+=1
            if a!=b:issues.append([id,k,a,b])
    oldnat={r['country_id']:r for r in csv.DictReader(next(BASE.glob('world-business*__national-demand*')).open(),delimiter='\t')}
    for cid,x in N.items():
        for k,val in x.items():
            checks+=1
            if val!=int(oldnat[cid][k]):issues.append([cid,k,val,oldnat[cid][k]])
    return {"checks":checks,"mismatch_count":len(issues),"examples":issues[:10]}
def metrics(z):
    out={k:z[k] for k in ['population','urban_population','available_people','planned_slots','group_match_ceiling','households','group_residents','stock_goal','water_l_14d','electricity_Wh_14d','wastewater_l_14d','connections','grocery','diner','repair','clothes','leisure','education_demand','education_ceiling','digital_connected_normal','culture_leisure_demand','culture_leisure_ceiling','safety_emergency_demand','safety_emergency_ceiling']}
    for k in 'age health_demand health_ceiling commerce_ceiling'.split():out.update({k+'_'+s:v for s,v in z[k].items()})
    out['meals_14d']=z['grocery']+z['diner']
    return out
def rowdelta(before,after):
    return {name:{'old':before[name],'new':after[name],'delta':after[name]-before[name]} for name in before}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def candidate_integrity(N,Z,counts):
    assert len(Z)==528 and len(N)==172
    tests=0
    for cid,zids0 in byp.items():
        rr=[Z[z] for z in zids0];p,u=counts[cid]
        assert sum(z['population'] for z in rr)==p and sum(z['urban_population'] for z in rr)==u;tests+=2
        for k in ('grocery','diner','repair','clothes','leisure'):
            assert sum(z[k] for z in rr)==N[cid][k];tests+=1
    for z in Z.values():
        assert sum(z['age'].values())==z['population'];tests+=1
        assert sum(int(k)*n for k,n in z['household_sizes'].items())+z['group_residents']==z['population'];tests+=1
        assert sum(z['work_demand'].values())==z['planned_slots'] and sum(z['skill_interest'].values())==z['available_people'];tests+=2
        assert all(0<=z['group_match'][k]<=min(z['work_demand'][k],z['skill_interest'][k]) for k in z['group_match']);tests+=1
        assert z['grocery']+z['diner']==42*z['population'];tests+=1
        assert z['education_ceiling']<=z['education_demand'];tests+=1
        assert all(z['health_ceiling'][k]<=v for k,v in z['health_demand'].items());tests+=1
        assert all(z['commerce_ceiling'][k]<=z[k] for k in z['commerce_ceiling']);tests+=1
        assert z['culture_leisure_demand']==z['leisure'] and z['culture_leisure_ceiling']==z['commerce_ceiling']['leisure'];tests+=2
        assert z['safety_emergency_demand']==z['health_demand']['emergency'] and z['safety_emergency_ceiling']==z['health_ceiling']['emergency'];tests+=2
        assert z['digital_connected_normal']<=z['connections'];tests+=1
    assert sum(z['water_l_14d'] for z in Z.values())==756_000_000_000;tests+=1
    assert sum(z['electricity_Wh_14d'] for z in Z.values())==21_350_000_000_000;tests+=1
    assert sum(z['connections'] for z in Z.values())==135_000_000;tests+=1
    assert sum(z['culture_leisure_demand'] for z in Z.values())==81_000_000;tests+=1
    assert sum(z['safety_emergency_demand'] for z in Z.values())==1_000_000;tests+=1
    return tests
def aggregate(ids,Z):
    out=Counter()
    for i in ids:out.update(metrics(Z[i]))
    return dict(out)
def run(candidate_path=None):
    oldN,oldZ=compute(old_counts());report=baseline_check(oldN,oldZ)
    assert report['mismatch_count']==0,report
    (P/'baseline-replay.json').write_text(json.dumps(report,indent=2)+"\n")
    source_manifest={k:{"input":f.name,"sha256":sha(f)} for k,f in FILES.items()}
    for k,f in {"national_demand":next(BASE.glob('world-business*__national-demand*')),"industry":SRC/'world-industry-r01/country-industry-review-candidates.json',"country_ledger":LEDGER}.items():
        source_manifest[k]={"input":f.name,"sha256":sha(f)}
    (P/'source-manifest.json').write_text(json.dumps({"fixed_design_source":"3f30b73","files":source_manifest},indent=2)+"\n")
    if not candidate_path:return report
    with Path(candidate_path).open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len(set(r['raw_id'] for r in rows))==172
    count={}
    for r in rows:
        cid=r['raw_id']
        base=old_counts()[cid]
        assert (int(r['baseline_population']),int(r['baseline_urban']))==base
        p,u=int(r['candidate_population']),int(r['candidate_urban']);assert int(r['candidate_rural'])==p-u
        count[cid]=(p,u)
    N,Z=compute(count)
    tests=candidate_integrity(N,Z,count)
    # Both country and zone use same computed allocations; candidate data never overwrites old ledger.
    zone_rows=[]
    for zid in zids:
        a,b=metrics(oldZ[zid]),metrics(Z[zid])
        zone_rows.append({'zone_id':zid,'country_id':Z[zid]['country_id'],'kind':Z[zid]['kind'],'population_projection_basis':'candidate country urban target apportioned to old hub shares; not spatial population grid','status':'candidate_not_adopted','metrics':rowdelta(a,b)})
    country_rows=[]
    for cid,ids in byp.items():
        a,b=aggregate(ids,oldZ),aggregate(ids,Z)
        a['transit_14d']=oldN[cid]['transit'];b['transit_14d']=N[cid]['transit']
        a['clinic_W79_14d']=oldN[cid]['clinic'];b['clinic_W79_14d']=N[cid]['clinic']
        country_rows.append({'country_id':cid,'status':'candidate_not_adopted','metrics':rowdelta(a,b)})
    for fn,data in [('zone-impact.json.gz',zone_rows),('country-impact.json.gz',country_rows)]:
        (P/fn).write_bytes(gzip.compress((json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode(),mtime=0))
    # Highly readable tabular exact old→new count fields incl relevant sectors. Others remain in detailed JSON.
    for fname,rows0,identifier in [('zone-impact.csv',zone_rows,'zone_id'),('country-impact.csv',country_rows,'country_id')]:
        fields=list(rows0[0]['metrics'])
        with (P/fname).open('w',newline='') as f:
            w=csv.writer(f);prefix=[identifier,'country_id','kind'] if identifier=='zone_id' else ['country_id','kind']
            w.writerow(prefix+[m+'_'+s for m in fields for s in ('old','new','delta')])
            for r in rows0:
                keys=[r[identifier],r['country_id'],r['kind']] if identifier=='zone_id' else [r['country_id'],'country']
                w.writerow(keys+[r['metrics'][m][s] for m in fields for s in ('old','new','delta')])
    totalsold=aggregate(zids,oldZ);totalsnew=aggregate(zids,Z);totalsold['transit_14d']=sum(x['transit'] for x in oldN.values());totalsnew['transit_14d']=sum(x['transit'] for x in N.values())
    report.update(candidate_sha256=sha(candidate_path),candidate_integrity_checks=tests,country_rows=len(country_rows),zone_rows=len(zone_rows),countries_pop_changed=sum(r['metrics']['population']['delta']!=0 for r in country_rows),zones_pop_changed=sum(r['metrics']['population']['delta']!=0 for r in zone_rows),scope='candidate arithmetic only; zone projection not geospatial/hub reassignment; full dependency migration not run',world_metrics=rowdelta(totalsold,totalsnew))
    (P/'candidate-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    return report
if __name__=='__main__':
    print(json.dumps({k:v for k,v in run(sys.argv[1] if len(sys.argv)>1 else None).items() if k!='world_metrics'},ensure_ascii=False))
