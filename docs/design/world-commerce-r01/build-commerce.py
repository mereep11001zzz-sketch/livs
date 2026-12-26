import json,math,gzip,collections
from pathlib import Path
D=Path(__file__).parent
data=json.loads((D/'commerce-input.json').read_text())
cs={c['id']:c for c in data['countries']}; zs=data['zones']
cats=['grocery','diner','repair','clothes','leisure']
unit={'grocery':'食事換算','diner':'食事換算','repair':'修理依頼','clothes':'衣料需要単位','leisure':'余暇需要単位'}
points=dict(zip(cats,[1,6,80,20,30]))
scenarios={'base':(.25,.20,False),'staff':(.40,.35,False),'access_supply':(.25,.20,True),'both':(.40,.35,True)}
def split(total,weights):
    assert total>=0 and sum(weights)>0
    den=sum(weights); vals=[total*w//den for w in weights]
    remainder=total-sum(vals)
    for i in sorted(range(len(weights)),key=lambda i:(-(total*weights[i]%den),i))[:remainder]: vals[i]+=1
    assert sum(vals)==total
    return vals
assert len(cs)==172 and len(zs)==528 and len({z['id'] for z in zs})==528
assert collections.Counter(z['kind'] for z in zs)=={'urban':356,'rural':172}
assert sum(z['pop'] for z in zs if z['kind']=='urban')==350000000
assert sum(z['pop'] for z in zs if z['kind']=='rural')==150000000
assert len({b['id'] for b in data['brands']})==224
assert sum(z['households'] for z in zs)==236058650
for cid,c in cs.items():
    group=[z for z in zs if z['country']==cid]
    assert sum(z['pop'] for z in group)==c['population']
    assert sum(z['households'] for z in group)==c['housing_candidate_households']
    for z in group:z['demand']={k:z[k] for k in ('grocery','diner')}
    for k in ['repair','clothes','leisure']:
        # repair: household counts; clothes: population; leisure: population with urban weighting.
        w=[z['households'] if k=='repair' else z['pop']*(13 if k=='leisure' and z['kind']=='urban' else 10) for z in group]
        for z,x in zip(group,split(c['demand'][k],w)):z['demand'][k]=x
    for k in cats:assert sum(z['demand'][k] for z in group)==c['demand'][k]
def calc(z,s):
    sf,rf,improve=scenarios[s]
    d=z['demand']; urban=z['kind']=='urban'; connected=bool(z['domestic_routes'])
    # fictional point budget, not hours/headcount/real productivity.
    sb=math.floor(z['skill_S']*sf)*500; rb=math.floor(z['skill_R']*rf)*500
    general=[k for k in cats if k!='repair']
    weights=[d[k]*points[k] for k in general]
    a=split(min(sb,sum(weights)),weights) if sum(weights) else [0]*4
    allot=dict(zip(general,a));allot['repair']=min(rb,d['repair']*points['repair'])
    # independent synthetic stock/equipment and access ceilings; rural routing unresolved.
    supply=[.85,.70,.60,.70,.65] if urban else [.72,.52,.45,.52,.48]
    access=[.90,.88,.84,.86,.82] if urban else [.68,.62,.58,.60,.55]
    if urban and not connected: supply=[x-.08 for x in supply];access=[x-.07 for x in access]
    if improve:supply=[min(1,x+.15) for x in supply];access=[min(1,x+.18) for x in access]
    out={}
    for i,k in enumerate(cats):
        stock=math.floor(d[k]*supply[i]);reach=math.floor(d[k]*access[i])
        labor=allot[k]//points[k]
        served=min(d[k],stock,reach,labor)
        assert 0<=served<=d[k] and served<=stock and served<=reach and served<=labor
        out[k]={'demand':d[k],'point_allocation':allot[k],'labor_ceiling':labor,'supply_ceiling':stock,'access_ceiling':reach,'service_ceiling':served,'unmet':d[k]-served}
    assert sum(out[k]['point_allocation'] for k in general)<=sb and out['repair']['point_allocation']<=rb
    return out
for z in zs:
    z['scenarios']={s:calc(z,s) for s in scenarios}
    for k in cats:
        o=z['scenarios']; assert o['both'][k]['service_ceiling']>=max(o['staff'][k]['service_ceiling'],o['access_supply'][k]['service_ceiling'],o['base'][k]['service_ceiling'])
    z['directions']=['local daily retail','food and local services','repair intake','physical ordering/delivery']+(['specialist and leisure survey','mixed-use center survey'] if z['kind']=='urban' else ['cooperative or mobile service survey','rural location and route unresolved'])
    z['actual_provider_count']=None; z['actual_inventory']=None;z['actual_affordability']=None;z['actual_service_verified']=False
def agg(rows):
    return {s:{k:{field:sum(z['scenarios'][s][k][field] for z in rows) for field in ('demand','service_ceiling','unmet')} for k in cats} for s in scenarios}
tot=agg(zs)
review={'source_commit':data['source_commit'],'zones':len(zs),'countries':len(cs),'brands_preserved':len(data['brands']),'population':sum(z['pop'] for z in zs),'households':sum(z['households'] for z in zs),'units':unit,'point_weights':points,'scenarios':scenarios,'world':tot,'urban':agg([z for z in zs if z['kind']=='urban']),'rural':agg([z for z in zs if z['kind']=='rural']),'minashiro':agg([z for z in zs if z['country']=='N08']),'all_actual_supply_unknown':True}
def write_json(name,x): (D/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
write_json('commerce-review.json',review)
country_rows=[{'country_id':cid,'name':c['name'],'population':c['population'],'wage_index':c['wage_index'],'price_indices':c['price_indices'],'industry_context':c['industry_context'],'brand_ids':c['brand_ids'],'scenarios':agg([z for z in zs if z['country']==cid]),'actual_supply_verified':False} for cid,c in cs.items()]
(D/'country-commerce-review.json.gz').write_bytes(gzip.compress((json.dumps(country_rows,ensure_ascii=False,indent=2)+'\n').encode(),mtime=0))
(D/'zone-commerce-review.json.gz').write_bytes(gzip.compress(json.dumps(zs,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
# Independent checks: conservation against input demand, capacity bounds, and scenario monotonicity.
assert {k:tot['base'][k]['demand'] for k in cats}==dict(zip(cats,[17750000000,3250000000,20000000,45500000,81000000]))
print('GLOBAL:',json.dumps(tot,ensure_ascii=False))
print('N08:',json.dumps(review['minashiro'],ensure_ascii=False))
