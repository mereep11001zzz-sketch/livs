"""Cross-lane W133 district candidate fit joins the W131 06:30 reservation.
Family hypothetical mapping only. Separate layout variants; no actual person body data."""
import json,hashlib,copy
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
root=json.load(open(P/'breakfast-claims-results.json'))
dpath=W/'w133-district/results.json'; d=json.load(open(dpath))
profiles={'liv:w131-aya':'P1700','liv:w131-ren':'P1800','liv:w131-mio':'C10-hypothetical'}
actor_by_profile={v:k for k,v in profiles.items()}
checks=[]
def ck(name,v):checks.append({'id':name,'pass':bool(v)});assert v,name
def verify(x):
    assert x['world_id']==root['world_id'] and x['branch_id']==root['branch_id']
    assert x['world_time_minutes']==[390,405]
    assert x['world_time_us']==['23400000000','24300000000']
    assert x['actual_body_position'] is None and x['actual_pose_pass'] is False
    assert len(x['assignments'])==3 and set(z['actor_id'] for z in x['assignments'])==set(profiles)
    f=next(y for y in d['family'] if y['layout']==x['layout'] and y['mode']==x['mode'])
    assert x['conditional_group_fit']==f['fit']
    assert len(set(z['seat_id'] for z in x['assignments']))==3
    for z,p,s in zip(x['assignments'],f['profile_ids'],f['seat_ids']):
        assert z['hypothetical_profile_id']==p and profiles[z['actor_id']]==p
        assert z['seat_id']==s
    if f['fit']:
        assert len(f['settings'])==3 and all(z['settings']==setting and setting['pass_individual'] for z,setting in zip(x['assignments'],f['settings']))
        assert all(z['status']=='hypothetical_fit_claim' for z in x['assignments'])
    else:
        assert all(z['status']=='not_group_fit' and z['settings'] is None for z in x['assignments'])
    return True
rows=[]
for f in d['family']:
    claims=[]
    for i,(p,s) in enumerate(zip(f['profile_ids'],f['seat_ids'])):
        claims.append({'actor_id':actor_by_profile[p],'hypothetical_profile_id':p,'seat_id':s,
        'status':'hypothetical_fit_claim' if f['fit'] else 'not_group_fit','settings':f['settings'][i] if f['fit'] else None})
    x={'layout':f['layout'],'mode':f['mode'],'world_id':root['world_id'],'branch_id':root['branch_id'],'world_time_minutes':[390,405],'world_time_us':['23400000000','24300000000'],'conditional_group_fit':f['fit'],'actual_pose_pass':False,'actual_body_position':None,'assignments':claims,'reason':f['reasons']}
    ck(f['layout']+' '+f['mode']+' exact candidate',verify(x))
    rows.append(x)
ck('same 3 original actor slots',set(root['meal_actor_ids'])==set(profiles))
ck('same original clock, group alternative only',all(x['world_time_minutes']==[390,405] for x in rows))
ck('hypothetical child fixed seat rejected',all(not x['conditional_group_fit'] for x in rows if x['mode']=='fixed'))
ck('adjustable conditional fit both candidate layouts',all(x['conditional_group_fit'] for x in rows if x['mode']=='adaptive'))
sample=next(x for x in rows if x['mode']=='adaptive')
def reject(name,fn):
    x=copy.deepcopy(sample);fn(x)
    try:verify(x)
    except AssertionError:checks.append({'id':name,'pass':True,'negative':True})
    else:raise AssertionError(name)
reject('same chair reserved twice',lambda x:x['assignments'][1].update(seat_id=x['assignments'][0]['seat_id']))
reject('adult parameters forced onto child',lambda x:x['assignments'][2].update(hypothetical_profile_id='P1700'))
reject('moved meal to accommodate fit',lambda x:x.update(world_time_minutes=[400,415]))
reject('made physical acceptance true without evidence',lambda x:x.update(actual_pose_pass=True))
reject('changed exact fixture setting without verification',lambda x:x['assignments'][0]['settings'].update(width=2.0))
out={'scope':'candidate fit plus seat reservation only','source_sha256':{'district':hashlib.sha256(dpath.read_bytes()).hexdigest(),'breakfast':hashlib.sha256((P/'breakfast-claims-results.json').read_bytes()).hexdigest()},'hypothetical_profiles_not_actual_people':profiles,'rows':rows,'passed':len(checks),'checks':checks,'actual_game_pass':False,'original_life_snapshot_unmodified':True}
(P/'adaptive-breakfast-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('checks',len(checks),'group',[(x['layout'],x['mode'],x['conditional_group_fit']) for x in rows])
