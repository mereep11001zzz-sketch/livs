"""WORLD131 design-input boundary; no authoritative runtime conversion or allocation."""
import argparse,csv,hashlib,json,copy,re,subprocess
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
BASE='ee9915224f9f28dfdd195f54ce4dc89c84675bfe'
PATHS={
 'native':'engine/src/world.cpp',
 'native_header':'engine/src/world.hpp',
 'district':'docs/design/world-production-inputs-r01/w130-root/district-fixture.json',
 'ledger':'docs/design/world-177-natural-review-r01/ledger/country-ledger-177.csv',
 'namespace':'docs/design/world-177-natural-review-r01/ledger/numeric-namespace-contract.json',
 'raster':'docs/design/world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz',
 'country':'docs/design/world-production-inputs-r01/w130-country/country-177.csv',
 'clock':'docs/design/world-production-inputs-r01/w130-contract/README.md',
 'clock_schema':'docs/design/world-data-contract-r01/world-contract.schema.json',
}
ORIGIN=[100,0,80]
FRAME='W131-district-centered-EX01-ENU-native-candidate-v1'
NS='W108'
def need(x,msg):
 if not x: raise ValueError(msg)
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def sources(repo,cache):
 sources={}; data={}
 for k,path in PATHS.items():
  expected=subprocess.check_output(['git','-C',str(repo),'rev-parse',BASE+':'+path],text=True).strip()
  local=cache/path.replace('/','__')
  b=local.read_bytes() if local.exists() else b''
  if gitsha(b)!=expected:b=subprocess.check_output(['git','-C',str(repo),'show',BASE+':'+path])
  need(gitsha(b)==expected,'source mismatch '+k);sources[k]=dict(path=path,blob=expected,sha256=hashlib.sha256(b).hexdigest());data[k]=b
 return data,sources
def readcsv(b):return list(csv.DictReader(b.decode('utf-8-sig').splitlines()))
def dec(s):
 need(type(s)==str and bool(re.fullmatch(r'0|[1-9][0-9]*',s)),'noncanonical decimal')
 return int(s)
def ex01_to_enu(xyz,origin=ORIGIN):
 x,y,z=(a-b for a,b in zip(xyz,origin));return [x,z,y]
def enu_to_native(enu):
 e,n,u=enu;return [e,u,-n]
def native_to_ex01(native,origin=ORIGIN):
 x,y,z=native;return [x+origin[0],y+origin[1],-z+origin[2]]
def point(xyz):
 enu=ex01_to_enu(xyz);native=enu_to_native(enu)
 return dict(ex01_m=xyz,enu_m=enu,native_m=native,native_horizontal_mm=[native[0]*1000,native[2]*1000])
def validatepoint(v):
 need(v==point(v['ex01_m']),'coordinate mismatch')
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def checksum(x):return hashlib.sha256(canonical(x)).hexdigest()
def statecheck(s):
 need(s['frame']==FRAME and s['namespace']==NS,'frame or namespace mismatch')
 need(s['world_id']=='world:w131-design-fixture' and s['branch_id']=='branch:main','wrong save scope')
 need(dec(s['world_time_us'])//60_000_000==dec(s['world_min']),'clock unit mismatch')
 dec(s['tick_id']);dec(s['bio_time_us']);dec(s['commit_seq'])
 need(s['action_seconds']>=0,'negative action time')
 need(len({x['entity_id'] for x in s['entities']})==len(s['entities']),'duplicate entity')
 for e in s['entities']:
  validatepoint(e['location'])
  need(e['world_id']==s['world_id'] and e['branch_id']==s['branch_id'],'wrong entity scope')
  need(e['entity_id'] in {'liv:w131-fixture-a','obj:w131-fixture-cup'},'unknown entity')
  if e['owner_id'] is not None:need(e['owner_id'] in {x['entity_id'] for x in s['entities']},'missing owner')
def replay(s,seconds):
 s=copy.deepcopy(s);statecheck(s)
 s['world_time_us']=str(dec(s['world_time_us'])+seconds*12_000_000)
 s['world_min']=str(dec(s['world_time_us'])//60_000_000)
 s['tick_id']=str(dec(s['tick_id'])+1)
 s['commit_seq']=str(dec(s['commit_seq'])+1)
 s['action_seconds']+=seconds
 # Bio time is independent. Fixture does not specify aging rate or recovery magnitude.
 statecheck(s);return s
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,default=P.parent/'livs-geo-cache');ap.add_argument('--cache',type=Path,default=P/'source');args=ap.parse_args()
 data,proof=sources(args.repo,args.cache);tests=[]
 def check(name,fn):fn();tests.append(dict(name=name,pass_=True))
 def neg(name,fn,match):
  try:fn()
  except ValueError as e:need(match in str(e),f'{name}: wrong reason {e}');tests.append(dict(name=name,pass_=True,observed=str(e)))
  else:raise AssertionError(name+' unexpectedly accepted')
 district=json.loads(data['district']);ledger=readcsv(data['ledger']);ns=json.loads(data['namespace']);country=readcsv(data['country'])
 idmap={int(r['stable_grid_index']):r['country_id'] for r in ledger}
 detached={r['W108_current_detached_numeric_code']:r for r in ns['W108_active_detached_preserved']}
 def decode(code,version):
  need(version==NS,'namespace mismatch')
  if code in idmap:return ('country_candidate',idmap[code])
  if code in detached:return ('detached_pending',None)
  if code in (173,174):return ('reserved_special',None)
  if code==0:return ('water_or_unassigned',None)
  raise ValueError('unknown raster code')
 def require_country(code,version):
  status,id=decode(code,version);need(status=='country_candidate','not allocatable country');return id
 import io
 with np.load(io.BytesIO(data['raster'])) as ar:
  raster=ar['territorial_index_candidate'];land=ar['physical_land_candidate'];alloc=ar['allocation_status']
 values,counts=np.unique(raster,return_counts=True)
 rows=[];samples={}
 for code,count in zip(values,counts):
  code=int(code);status,cid=decode(code,NS)
  mask=raster==code;rc=np.argwhere(mask)[0].tolist()
  rows.append(dict(code=code,status=status,country_id=cid,cells=int(count),land_cells=int(np.count_nonzero(mask&land)),new_candidate_cells=int(np.count_nonzero(mask&(alloc==3))),detached_cells=int(np.count_nonzero(mask&(alloc==6)))))
  if code in (0,173,174,175,176,177,178,179,209):samples[str(code)]=dict(row_col=rc,status=status,country_id=cid)
 check('actual source native -Z north',lambda:need('north edge' in data['native'].decode() and 'base.step(0, -1)' in data['native'].decode(),'north assertion missing'))
 check('ledger all 177 exact',lambda:need(len(idmap)==177 and idmap=={int(r['stable_grid_index']):r['country_id'] for r in country},'ledger mismatch'))
 check('actual raster every cell recognized',lambda:need(sum(r['cells'] for r in rows)==4_500_000,'raster total mismatch'))
 check('actual detached 697 all code+mask match',lambda:need(sum(r['detached_cells'] for r in rows)==697 and all(r['cells']==r['detached_cells']==detached[r['code']]['cells'] for r in rows if r['status']=='detached_pending'),'detached mismatch'))
 check('actual 4043 new allocation cells match',lambda:need(sum(r['new_candidate_cells'] for r in rows)==4043 and all(r['cells']==r['new_candidate_cells'] for r in rows if 175<=r['code']<=179),'new cell mismatch'))
 check('P143 Oman sample W108',lambda:need(require_country(175,NS)=='P143','decode mismatch'))
 for c in [0,173,174,209]:neg('no country for code '+str(c),lambda c=c:require_country(c,NS),'not allocatable country')
 neg('W106 namespace cannot decode 175',lambda:decode(175,'W106'),'namespace mismatch')
 neg('unknown code',lambda:decode(999,NS),'unknown raster code')
 marker=point([101,3,82]);door=point([district['nodes']['H'][0],0,district['nodes']['H'][1]])
 inward=point([door['ex01_m'][0],0,door['ex01_m'][2]+1.2]);outside=point([door['ex01_m'][0],0,door['ex01_m'][2]-1.2])
 check('asymmetric marker orientation absolute',lambda:need(marker['enu_m']==[1,2,3] and marker['native_m']==[1,3,-2] and marker['native_horizontal_mm']==[1000,-2000],'marker mismatch'))
 check('actual south door inside north',lambda:need(inward['enu_m'][1]>door['enu_m'][1]>outside['enu_m'][1] and inward['native_m'][2]<door['native_m'][2]<outside['native_m'][2],'door direction mismatch'))
 check('door inside footprint actual',lambda:need(district['buildings'][0]['zmin']<inward['ex01_m'][2]<district['buildings'][0]['zmax'] and outside['ex01_m'][2]<district['buildings'][0]['zmin'],'door geometry'))
 check('actual native horizontal mm and meter length',lambda:need(door['native_horizontal_mm']==[-76000,-28000] and abs(np.linalg.norm(marker['enu_m'])-np.linalg.norm(marker['native_m']))<1e-12,'unit/length mismatch'))
 check('handedness EX01->ENU reflection, ENU->native proper rotation',lambda:need(round(np.linalg.det([[1,0,0],[0,0,1],[0,1,0]]))==-1 and round(np.linalg.det([[1,0,0],[0,0,1],[0,-1,0]]))==1,'handedness mismatch'))
 check('marker inverse',lambda:need(native_to_ex01(marker['native_m'])==marker['ex01_m'],'inverse mismatch'))
 for name,mut in [('wrong north sign',lambda v:v['native_m'].__setitem__(2,2)),('wrong unit',lambda v:v.__setitem__('native_horizontal_mm',[1,-2])),('wrong axis order',lambda v:v.__setitem__('enu_m',[1,3,2]))]:
  q=copy.deepcopy(marker);mut(q);neg(name,lambda:validatepoint(q),'coordinate mismatch')
 state=dict(world_id='world:w131-design-fixture',branch_id='branch:main',frame=FRAME,namespace=NS,world_time_us='9007199254740993',world_min=str(9007199254740993//60_000_000),tick_id='9007199254740993',commit_seq='9007199254740993',bio_time_us='0',action_seconds=0,entities=[dict(entity_id='liv:w131-fixture-a',world_id='world:w131-design-fixture',branch_id='branch:main',owner_id=None,location=door),dict(entity_id='obj:w131-fixture-cup',world_id='world:w131-design-fixture',branch_id='branch:main',owner_id='liv:w131-fixture-a',location=door)])
 clock_schema=json.loads(data['clock_schema'])['$defs'];check('W101 actual schema Counter and TimeRef',lambda:need(clock_schema['Counter']['type']=='string' and clock_schema['Counter']['pattern']=='^(0|[1-9][0-9]*)$' and set(clock_schema['TimeRef']['required'])=={'world_time_us','world_min','tick_id'},'W101 schema mismatch'))
 check('decimal strings beyond JS safe integer',lambda:need(dec(state['tick_id'])==9007199254740993,'precision loss'))
 restored_path=P/'save-fixture.json';restored_path.write_text(json.dumps(dict(state=state,sha256=checksum(state)),ensure_ascii=False,indent=2)+'\n')
 raw=json.loads(restored_path.read_text());loaded=raw['state']
 check('disk save identity and digest',lambda:need(checksum(loaded)==raw['sha256'] and loaded==state,'save mismatch'))
 statecheck(loaded)
 check('save preserves actual door native+world ids',lambda:need(loaded['entities'][0]['location']==door and loaded['entities'][1]['owner_id']==loaded['entities'][0]['entity_id'],'identity mismatch'))
 after=replay(loaded,60)
 check('rest 60 real seconds no skip; 12x elapsed and tick distinct',lambda:need(dec(after['world_time_us'])-dec(state['world_time_us'])==720_000_000 and dec(after['tick_id'])-dec(state['tick_id'])==1 and after['bio_time_us']==state['bio_time_us'],'rest clock mismatch'))
 check('120 real min equals 24 world h',lambda:need(dec(replay(state,7200)['world_time_us'])-dec(state['world_time_us'])==86_400_000_000,'day mismatch'))
 for name,mut,msg in [('seconds as world us',lambda s:s.update(world_time_us='60'),'clock unit mismatch'),('numeric tick',lambda s:s.update(tick_id=9007199254740993),'noncanonical decimal'),('leading zero',lambda s:s.update(tick_id='01'),'noncanonical decimal'),('old frame',lambda s:s.update(frame='old'),'frame or namespace mismatch'),('old branch',lambda s:s.update(branch_id='branch:old'),'wrong save scope'),('entity wrong branch',lambda s:s['entities'][0].update(branch_id='branch:old'),'wrong entity scope'),('duplicate identity',lambda s:s['entities'].append(copy.deepcopy(s['entities'][0])),'duplicate entity'),('owner lost',lambda s:s['entities'][1].update(owner_id='missing'),'missing owner')]:
  q=copy.deepcopy(state);mut(q);neg(name,lambda:statecheck(q),msg)
 # Demonstrate preview limit separately; no glTF/engine adapter applied.
 fixture=dict(status='design_only_not_runtime',base=BASE,frame=FRAME,origin_ex01_m=ORIGIN,marker=marker,door=door,inward=inward,outside=outside,raster_namespace=NS,raster_samples=samples,clock=dict(before=state,after_rest=after,real_to_world_ratio=12,world_year_days=56,bioclock_rate=None),raster_shape=list(raster.shape),native_preview_scope='horizontal integer mm only, uint32 preview simulation tick distinct from world time; district coords outside preview limit; no native runtime support claim')
 (P/'bridge-fixture.json').write_text(json.dumps(fixture,ensure_ascii=False,indent=2)+'\n')
 (P/'bridge-results.json').write_text(json.dumps(dict(status='design_only',tests=tests,passed=len(tests),source_provenance=proof),ensure_ascii=False,indent=2)+'\n')
 with (P/'raster-summary.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 print(len(tests),'/',len(tests), 'samples',samples)
if __name__=='__main__':main()
