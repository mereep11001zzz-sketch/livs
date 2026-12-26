import json, math, copy, pathlib
from collections import Counter
P=pathlib.Path(__file__).parent
D=json.loads((P/'fixtures.json').read_text()); F={f['id']:f for f in D['fixtures']}
EPS=1e-7
checks=[]
def check(name,condition,detail=''):
    checks.append(dict(case=name,passed=bool(condition),detail=detail))
def overlap(a,b):
    return [min(a['origin'][k]+a['size'][k],b['origin'][k]+b['size'][k])-max(a['origin'][k],b['origin'][k]) for k in range(3)]
def contacts(a,b):
    ov=overlap(a,b)
    return sum(abs(x)<=EPS for x in ov)==1 and sum(x>EPS for x in ov)==2
def support_ok(f):
    by={p['id']:p for p in f['parts']}
    for p in by.values():
        if p['support']=='ground':
            if abs(p['origin'][2])>EPS:return False
        else:
            for sid in p.get('supports',[p['support']]):
                if sid not in by or not contacts(p,by[sid]):return False
    for p in by.values():
        seen=set()
        while p['support']!='ground':
            if p['id'] in seen:return False
            seen.add(p['id']);p=by[p['support']]
    return True
def clash_free(f):
    return all(not all(x>EPS for x in overlap(a,b)) for k,a in enumerate(f['parts']) for b in f['parts'][k+1:])
def load_ok(f,kg,anchor=True):
    limit=next((v for k,v in f['capacity'].items() if k in ('mass_limit_kg','top_load_kg','payload_kg')),None)
    return kg>=0 and limit is not None and kg<=limit and (not f.get('required_anchor') or anchor)
def slot_fits(f,dim,mass,anchor=True):
    cap=f['capacity'];inside=cap['slot_inner_m']
    return all(x>0 and x<=y+EPS for x,y in zip(dim,inside)) and 0<=mass<=cap['slot_load_kg'] and anchor
def door_clear(f,width,height,angle,blocked=False,locked=False):
    # clear opening design margin .06m + .04m leaf thickness at 90 deg; reduced by projected leaf span below 90
    remaining=1-.06-.04-f['swing_radius_m']*math.cos(math.radians(angle))
    return 0<=angle<=90 and not blocked and not locked and width<=remaining+EPS and height<=f['capacity']['clear_height_m']
def contain(f,ml,closed=True):
    c=f['inner_cylinder'];physical=math.pi*(c['diameter_m']/2)**2*c['usable_height_m']*1e6
    return closed and 0<=ml<=f['capacity']['nominal_liquid_ml']<=physical,physical
def draw_water(f,stored,seconds,inlet=True,drain=True):
    return min(stored, f['capacity']['nominal_l_per_min']*seconds/60) if inlet and drain and stored>=0 and seconds>=0 else 0
def checkout(balance,price,stock,n,power=True,staff=True):
    if not (power and staff and n>0 and stock>=n and balance>=price*n):return None
    return balance-price*n,stock-n,{'paid':price*n,'count':n}
for f in F.values():
    i=f['id'];parts=f['parts']
    check(i+'/positive_dimensions',all(all(v>0 for v in p['size']) for p in parts))
    check(i+'/bounds',all(abs(max(p['origin'][k]+p['size'][k] for p in parts)-f['dimensions_m'][k])<EPS for k in range(3)))
    check(i+'/support_contact',support_ok(f))
    check(i+'/no_solid_overlap',clash_free(f))
    check(i+'/positive_mass',f['nominal_mass_kg']>0)
    check(i+'/unadopted',f['status']=='design_fixture_not_production' and f['runtime_status']=='UNTESTED')
    check(i+'/reference_ids',all(x['id'] in f['reference_ids'] for x in f['references']))
check('all_districts',set(x for f in F.values() for x in f['places'])=={'D-HOME','D-STORE','D-WORK','D-SCHOOL','D-CLINIC','D-SERVICE','D-SPORT','D-NATURE'})
for fid,kg in [('FX02',85),('FX03',15),('FX05',100),('FX06',20),('FX07',10),('FX08',60),('FX09',100),('FX11',180),('FX12',180),('FX15',8)]:
    f=F[fid];check(fid+'/load_positive',load_ok(f,kg));check(fid+'/reject_overload',not load_ok(f,999))
check('FX12/reject_unanchored',not load_ok(F['FX12'],90,False))
x=copy.deepcopy(F['FX02']); x['parts'][4]['origin'][2]+=.01
check('negative_floating_top',not support_ok(x))
x=copy.deepcopy(F['FX03']);x['parts'][0]['size'][2]+=.01
check('negative_penetration',not clash_free(x))
x=copy.deepcopy(F['FX04']);x['parts'][3]['support']='missing';x['parts'][3].pop('supports',None)
check('negative_missing_support',not support_ok(x))
check('door/open',door_clear(F['FX01'],.9,2.0,90))
for nm,a in [('too_wide',(.96,2,90)),('too_tall',(.7,2.1,90)),('half_open',(.8,2,45)),('sweep_blocked',(.7,2,90,True)),('locked',(.7,2,90,False,True))]:
    check('door/reject_'+nm,not door_clear(F['FX01'],*a))
check('slot/positive',slot_fits(F['FX04'],[.4,.3,.25],12))
check('slot/reject_tall',not slot_fits(F['FX04'],[.4,.3,.4],4))
check('slot/reject_overload',not slot_fits(F['FX04'],[.4,.3,.25],16))
check('slot/reject_unanchored',not slot_fits(F['FX04'],[.4,.3,.25],5,False))
ok,vol=contain(F['FX13'],500)
check('bottle/500ml',ok,f'{vol:.3f}mL internal cylindrical capacity; useful 500mL')
check('bottle/reject_overfill',not contain(F['FX13'],501)[0])
check('bottle/reject_sealed_transport_open',not contain(F['FX13'],300,False)[0])
check('water/basin_volume', math.prod(F['FX14']['capacity']['basin_inner_m'])*1000>=F['FX14']['capacity']['basin_l'])
check('water/draw_30s',draw_water(F['FX14'],10,30)==2)
check('water/no_supply',draw_water(F['FX14'],10,30,False)==0)
check('water/no_drain',draw_water(F['FX14'],10,30,True,False)==0)
check('water/stock_conserve',draw_water(F['FX14'],1,30)==1)
check('checkout/positive',checkout(1000,150,4,2)==(700,2,{'paid':300,'count':2}))
check('checkout/reject_stock',checkout(1000,150,1,2) is None)
check('checkout/reject_short_funds',checkout(100,150,3,1) is None)
check('checkout/reject_outage',checkout(1000,150,4,2,False) is None)
check('checkout/reject_no_staff',checkout(1000,150,4,2,True,False) is None)
result={'scope':'design geometry and nominal state constraints; not structural engineering/runtime/body physics','count':len(checks),'passed':sum(c['passed'] for c in checks),'failed':[c for c in checks if not c['passed']],'checks':checks}
(P/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(result['count'],result['passed'],result['failed'])
assert not result['failed']
