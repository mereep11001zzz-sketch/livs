"""Design-only assignment test on original W131 06:30 group meal.
Use frozen W133 candidate compatibility table when available; no actual individual profile adoption."""
import csv,json,itertools,hashlib,copy
from pathlib import Path
P=Path(__file__).resolve().parent; W=P.parent
prior=W
if not (prior/'w131-life').exists():prior=W.parent/'world-district-country-conditions-r01'
prior132=W
if not (prior132/'w132-contact').exists():prior132=W.parent/'world-reference-production-evidence-r01'
sources={'event':prior/'w131-life/room-action-bridge.csv','life':prior/'w131-life/fixture.json','save':prior/'w131-life/snapshot-normal.json','candidate132':prior132/'w132-district/design-candidate.json','fit132':prior132/'w132-contact/dining-fit.csv'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
src_hash={k:sha(v) for k,v in sources.items()}
life=json.load(open(sources['life']))
save=json.load(open(sources['save']))
event=list(csv.DictReader(open(sources['event'])))
meals=[x for x in event if x['scenario']=='normal' and x['action']=='meal' and x['start_min']=='390']
assert len(meals)==3 and set(x['end_min'] for x in meals)=={'405'}
people={x['id']:x for x in life['people']}
actors=sorted(x['actor_id'] for x in meals)
world=life['world_id'];branch=life['branch_id']
assert save['world_id']==world and save['branch_id']==branch
assert life['clock']['real_seconds_per_game_day']==7200
def fit_match(ids,seats,can):
    # maximum-cardinality matched allocation, stable ties by lexical order
    options=[None]+sorted(seats)
    results=[]
    for a in itertools.product(options,repeat=len(ids)):
        used=[s for s in a if s is not None]
        if len(used)!=len(set(used)):continue
        if any(s is not None and not can(p,s) for p,s in zip(ids,a)):continue
        results.append((len(used),tuple(s or '' for s in a),a))
    best=max(results,key=lambda x:(x[0],tuple(reversed(x[1]))))
    return dict(zip(ids,best[2]))
def claims(mapping,variant):
    return [{'actor_id':p,'seat_id':seat,'world_id':world,'branch_id':branch,'variant':variant,'start_min':390,'end_min':405,'start_world_us':str(390*60_000_000),'end_world_us':str(405*60_000_000),'status':'reserved_design_only' if seat else 'unassigned'} for p,seat in mapping.items()]
def verify(c,variant,allowed):
    seen=set()
    assert set(x['actor_id'] for x in c)==set(actors) and len(c)==len(actors)
    for x in c:
        assert x['world_id']==world and x['branch_id']==branch
        assert x['variant']==variant
        assert x['start_min']==390 and x['end_min']==405
        assert x['start_world_us']=='23400000000' and x['end_world_us']=='24300000000'
        if x['seat_id']:
            assert x['seat_id'] in allowed and x['seat_id'] not in seen
            seen.add(x['seat_id'])
        assert x['status']==('reserved_design_only' if x['seat_id'] else 'unassigned')
    return len(seen)
tests=[]
def ck(name,value):tests.append({'id':name,'pass':bool(value)});assert value,name
def reject(name,c,variant,allowed,change):
    q=copy.deepcopy(c);change(q)
    try:verify(q,variant,allowed)
    except AssertionError:tests.append({'id':name,'pass':True,'negative':True})
    else:raise AssertionError(name)
# Original old one-chair case: place reservation only, explicitly no body fit even for one.
oldseat='W131:D-HOME:F1:living_kitchen:generic-chair-1'
o=claims(fit_match(actors,[oldseat],lambda p,s:True),'W131-old-capacity-only')
ck('old one chair cannot reserve three',verify(o,'W131-old-capacity-only',[oldseat])==1)
layouts=json.load(open(sources['candidate132']))['dining_candidates']
fit=list(csv.DictReader(open(sources['fit132'])))
res=[{'variant':'W131-old-capacity-only','reservation_count':1,'actual_pose_pass':False,'dimension_fit_for_named_family':None,'claims':o}]
for layout in layouts:
    tag=layout['tag'];ids=[c['seat_id'] for c in layout['chairs']]
    m=fit_match(actors,ids,lambda p,s:True);c=claims(m,tag)
    ck(tag+' three distinct capacity slots',verify(c,tag,ids)==3)
    # original W132 adult synthetic table contains no child profile; do not assign a real named child.
    ck(tag+' prior 216 adult tuples only',len([r for r in fit if r['layout']==tag])==216)
    ck(tag+' prior adult fit 27',len([r for r in fit if r['layout']==tag and r['conditional_fit']=='True'])==27)
    res.append({'variant':tag,'reservation_count':3,'actual_pose_pass':False,'dimension_fit_for_named_family':None,'claims':c,'scope':'capacity only; child-specific input absent in W132'})
    reject(tag+' duplicate chair',c,tag,ids,lambda r:r[1].update(seat_id=r[0]['seat_id']))
    reject(tag+' wrong world',c,tag,ids,lambda r:r[1].update(world_id='world:w131-design-fixture'))
    reject(tag+' wrong branch',c,tag,ids,lambda r:r[1].update(branch_id='branch:other'))
    reject(tag+' wrong layout',c,tag,ids,lambda r:r[1].update(variant='other_layout'))
    reject(tag+' altered meal minutes',c,tag,ids,lambda r:r[1].update(start_min=391))
    reject(tag+' fake seat',c,tag,ids,lambda r:r[1].update(seat_id='seat:unknown'))
ck('no change to original snapshot inventory or clock',sha(sources['save'])==src_hash['save'])
out={'status':'design_resource_claim_only','fixed_base':'13570f7789ed55360dfeb62757e8e902b6f1938a','source_sha256':src_hash,'world_id':world,'branch_id':branch,'meal_actor_ids':actors,'world_minutes':[390,405],'results':res,'tests':tests,'passed':len(tests),'physical_occupancy_pass':False,'original_game_event_not_modified':True}
(P/'breakfast-claims-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(len(tests),'checks', [(x['variant'],x['reservation_count']) for x in res])
