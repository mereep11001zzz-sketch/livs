"""One actual W131 synthetic snapshot, one ID/clock, attached candidate door coordinates.
Design proof only, not runtime save / no actual body positions; never overwrite originals."""
from pathlib import Path
import json,copy,hashlib,re
P=Path(__file__).resolve().parent
base='cdf73059c0fbf1bc4726bc79205ace9c0397a695'
W=P.parent
if not (W/'w131-life').exists():W=W.parent/'world-district-country-conditions-r01'
src={k:W/v for k,v in {'snapshot':'w131-life/snapshot-normal.json','life':'w131-life/fixture.json','bridge':'w131-bridge/cross-lane-results.json','old_separate_probe':'w131-bridge/save-fixture.json','district':'w131-district/district-input.json'}.items()}
raw={k:p.read_bytes() for k,p in src.items()}
data={k:json.loads(v) for k,v in raw.items()}
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda s:json.dumps(s,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
digest=lambda s:sha(canon(s))
source_sha={k:sha(v) for k,v in raw.items()}
snapshot=data['snapshot'];world=snapshot['world_id'];branch=snapshot['branch_id']
anchors={x['place_id']:x['entry_anchor'] for x in data['bridge']['entry_anchors']}
actual_people={x['id']:x for x in data['life']['people']}
owners=set(actual_people)|{p['household_id'] for p in actual_people.values()}
placements=[{'person_id':k,'world_id':world,'branch_id':branch,'place_id':v['place'],'door_anchor':anchors[v['place']],'body_position_m':None} for k,v in sorted(snapshot['state'].items())]
bundle={'scope':'synthetic_design_save_not_runtime','version':'W132-SYNTH-1',
'original_source_sha256':source_sha,'source_commit':base,
'world_id':world,'branch_id':branch,'world_time_us':snapshot['world_time_us'],
'tick_id':None,'bio_time_us':None,'country_id':None,'actual_district_site':None,
'frame':'W131-district-centered-EX01-ENU-native-candidate-v1','snapshot_digest':digest(snapshot),
'snapshot':snapshot,'placements':placements}
def encode(s):return {'payload_sha256':digest(s),'payload':s}
def need(x,msg):
 if not x:raise ValueError(msg)
def verify(w):
 s=w['payload']; q=s['snapshot']
 need(w['payload_sha256']==digest(s),'payload digest')
 need(s['scope']=='synthetic_design_save_not_runtime' and s['version']=='W132-SYNTH-1','scope')
 need(s['source_commit']==base and s['original_source_sha256']==source_sha,'source version')
 need(s['world_id']==q['world_id']==world and s['branch_id']==q['branch_id']==branch,'world branch')
 need(s['world_id']!=data['old_separate_probe']['state']['world_id'],'old artificial save distinct')
 need(isinstance(s['world_time_us'],str) and re.fullmatch(r'0|[1-9][0-9]*',s['world_time_us']) and s['world_time_us']==q['world_time_us']==snapshot['world_time_us'],'decimal clock')
 need(s['tick_id'] is None and s['bio_time_us'] is None,'do not invent absent ticks')
 need(s['country_id'] is None and s['actual_district_site'] is None,'do not invent location')
 need(s['snapshot_digest']==digest(snapshot)==digest(q),'original snapshot unchanged')
 need(set(q['owner'].values())<=owners,'owner')
 need(len(s['placements'])==len(actual_people)==8,'eight persons')
 ids=set(x['person_id'] for x in s['placements'])
 need(ids==set(actual_people)==set(q['state']),'person ID')
 for x in s['placements']:
  need(x['world_id']==world and x['branch_id']==branch,'entity world branch')
  need(x['place_id']==q['state'][x['person_id']]['place'] and x['place_id'] in anchors,'place')
  need(x['door_anchor']==anchors[x['place_id']] and x['body_position_m'] is None,'absolute anchor vs unknown position')
 return s
tests=[]
def ok(name,v):
 tests.append({'name':name,'pass':bool(v)}); assert v,name
wrapped=encode(bundle)
(P/'same-save-fixture.json').write_text(json.dumps(wrapped,ensure_ascii=False,indent=2)+'\n')
reloaded=json.loads((P/'same-save-fixture.json').read_text())
ok('same immutable life snapshot reloaded',verify(reloaded)==bundle)
ok('8 person IDs exact',len(placements)==8)
ok('clock 720 min',int(bundle['world_time_us'])==720*60_000_000)
ok('origin unknown rather than false country',bundle['actual_district_site'] is None)
ok('no invented body position',all(x['body_position_m'] is None for x in placements))
ok('original money and inventory retained',reloaded['payload']['snapshot']['balances']==snapshot['balances'] and reloaded['payload']['snapshot']['inv']==snapshot['inv'])
ok('original transaction/owner/claims retained',all(reloaded['payload']['snapshot'][k]==snapshot[k] for k in ('transactions','owner','claims')))
def reject(name,change,rehash=True):
 w=copy.deepcopy(wrapped); change(w['payload'])
 if rehash:w['payload_sha256']=digest(w['payload'])
 try:verify(w)
 except ValueError as e:tests.append({'name':name,'pass':True,'rejected':str(e)})
 else:raise AssertionError(name)
reject('corrupt bytes without new hash',lambda s:s.update(world_time_us='1'),False)
reject('different synthetic world',lambda s:s.update(world_id=data['old_separate_probe']['state']['world_id']))
reject('wrong branch',lambda s:s.update(branch_id='branch:other'))
reject('clock numeric instead of canonical string',lambda s:s.update(world_time_us=int(s['world_time_us'])))
reject('minute skipped independently',lambda s:s.update(world_time_us=str(int(s['world_time_us'])+60_000_000)))
reject('invent missing tick',lambda s:s.update(tick_id='1'))
reject('inject country despite no site',lambda s:s.update(country_id='P143'))
reject('duplicate saved person',lambda s:s['placements'].__setitem__(1,s['placements'][0]))
reject('mismatched room/entry',lambda s:s['placements'][0].update(place_id='D-UNKNOWN'))
reject('north sign flipped',lambda s:s['placements'][0]['door_anchor']['native_m'].__setitem__(2,-s['placements'][0]['door_anchor']['native_m'][2]))
reject('fake body position',lambda s:s['placements'][0].update(body_position_m=[0,0,0]))
reject('changed balances with recomputed hash',lambda s:s['snapshot']['balances'].__setitem__('liv:w131-aya',0))
out={'status':'synthetic_same_save_design_candidate_only','fixed_parent':base,'source_sha256':source_sha,'world_id':world,'branch_id':branch,'person_count':len(actual_people),'world_time_us':snapshot['world_time_us'],'passed':len(tests),'tests':tests,'old_artificial_save_distinct':True,'actual_runtime_test':False,'actual_body_position':None,'actual_country':None}
(P/'same-save-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out['passed'], 'checks', out['world_id'],out['world_time_us'])
