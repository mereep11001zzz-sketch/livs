"""Cross-lane data-only check. Run after peer files finalized; no location adoption."""
import csv,json,hashlib,importlib.util,gzip,io
from pathlib import Path
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('bridge',P/'bridge.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
files={k:P.parent/v for k,v in {
 'district':'w131-district/district-input.json','life':'w131-life/fixture.json','save':'w131-life/snapshot-normal.json','assets':'w131-assets/fixtures.json','country':'w131-country/country-177-conditions.csv'
}.items()}
src={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in files.items()}
d,l,s,a=[json.loads(files[k].read_text()) for k in ('district','life','save','assets')]
c=list(csv.DictReader(files['country'].open()))
r=list(csv.DictReader((P/'raster-summary.csv').open()))
test=[]
def check(name,cond):
 b.need(cond,name);test.append(name)
def rejected(name,fn):
 try:fn()
 except ValueError as e:test.append(name)
 else:raise AssertionError(name)
places={x['id']:x for x in d['buildings']};people={x['id']:x for x in l['people']}
check('district 8 place IDs and entries exactly life fixture',l['places']=={k:x['entry'] for k,x in places.items()})
check('save scoped same world and branch',s['world_id']==l['world_id'] and s['branch_id']==l['branch_id'])
check('actual eight life IDs persisted',set(s['state'])==set(people) and len(people)==8)
check('actual saved location IDs valid',all(x['place'] in places for x in s['state'].values()))
check('save actual canonical world microseconds',b.dec(s['world_time_us'])==720*60_000_000)
check('actual clock ratio 12 and year56',l['clock']['day_minutes']*60//l['clock']['real_seconds_per_game_day']==12 and l['clock']['days_per_month']*l['clock']['months_per_year']==56)
households={x['household_id'] for x in people.values() if x.get('household_id')}
check('saved object owners actual household or person',set(s['owner'].values())<=set(people)|households)
asset_ids={x['id'] for x in a['fixtures']}
check('life design links exist',set(l['asset_links'].values())<=asset_ids)
rows=[]
for id,x in places.items():
 entry=d['nodes'][x['entry']];q=b.point([entry[0],0,entry[1]]);b.validatepoint(q);rows.append(dict(place_id=id,entry_id=x['entry'],entry_anchor=q,scope='door anchor, not actual body position'))
check('all 8 district entries exact bridge',len(rows)==8 and all(b.native_to_ex01(x['entry_anchor']['native_m'])==x['entry_anchor']['ex01_m'] for x in rows))
persons=[]
for id,x in s['state'].items():
 row=next(v for v in rows if v['place_id']==x['place']);persons.append(dict(entity_id=id,world_id=s['world_id'],branch_id=s['branch_id'],saved_place_id=x['place'],entry_anchor=row['entry_anchor'],actual_xyz=None))
mapping={x['country_id']:int(x['code']) for x in r if x['country_id']}
check('177 country candidate ID raster namespace exact',len(c)==len(mapping)==177 and {x['country_id']:int(x['stable_grid_index']) for x in c}==mapping)
check('177 actual population/capacity still unknown',all(not x['actual_population'] and not x['actual_capacity'] for x in c))
check('177 land count agrees actual raster',all(int(x['total_design_land_cells'])==int(next(y for y in r if y['country_id']==x['country_id'])['land_cells']) for x in c))
rejected('unknown place ID rejected',lambda:b.need('D-UNKNOWN' in places,'unknown place'))
rejected('unknown asset ID rejected',lambda:b.need('FX-FAKE' in asset_ids,'unknown design'))
rejected('detached code cannot be person country',lambda:b.need(209 in mapping.values(),'not country'))
out=dict(status='design-only',file_sha256=src,tests=test,passed=len(test),entry_anchors=rows,person_projection=persons,unassigned=['Actual body coordinates','district national site','native runtime save adapter','physical frame origin at selected geographical site'])
(P/'cross-lane-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(len(test),'/',len(test))
