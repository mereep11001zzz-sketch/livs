"""Independent WORLD133 design QA. No game / visual adoption."""
import csv,gzip,io,json,hashlib,subprocess,collections,math,itertools,argparse
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent);p.add_argument('--repo',type=Path);p.add_argument('--baseline-only',action='store_true');a=p.parse_args()
root=a.root.resolve(); repo=(a.repo or root/'livs-geo-cache').resolve(); out=Path(__file__).resolve().parent
BASE='13570f7789ed55360dfeb62757e8e902b6f1938a'; G2='016a599d8882dd12ab385d0799194a40fc4fdd41'
results=[]
def check(name,ok,detail=None):results.append(dict(test=name,result='PASS' if bool(ok) else 'FAIL',detail=detail))
def pending(name,detail):results.append(dict(test=name,result='NOT_VERIFIED',detail=detail))
def sha(d):return hashlib.sha256(d).hexdigest()
def blob(d):return hashlib.sha1(b'blob '+str(len(d)).encode()+b'\0'+d).hexdigest()
w131='docs/design/world-district-country-conditions-r01/'
w130='docs/design/world-production-inputs-r01/'
w132='docs/design/world-reference-production-evidence-r01/'
def source(path,ref=BASE,local=None):
 if local is None and path.startswith((w132,w131,w130)):
  local=root/path.split('/',3)[-1]
 if local and Path(local).exists():data=Path(local).read_bytes()
 else:data=subprocess.check_output(['git','-C',str(repo),'show',ref+':'+path])
 tree=subprocess.check_output(['git','-C',str(repo),'ls-tree',ref,path]).decode().split()
 check('source '+path, len(tree)>2 and blob(data)==tree[2],blob(data));return data
def jsrc(path,ref=BASE,local=None):return json.loads(source(path,ref,local))
def rsrc(path,ref=BASE,local=None):return list(csv.DictReader(source(path,ref,local).decode('utf-8-sig').splitlines()))
def rows(path):
 op=gzip.open if str(path).endswith('.gz') else open
 with op(path,'rt',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def read(path):return json.loads(Path(path).read_text())
def rect_contains(b,t):return b[0]<=t[0]<=t[2]<=b[2] and b[1]<=t[1]<=t[3]<=b[3]
def overlap(b,t):return min(b[2],t[2])-max(b[0],t[0])>1e-9 and min(b[3],t[3])-max(b[1],t[1])>1e-9
qa=jsrc(w131+'w131-qa/crosscheck.json')
unv=[x for x in qa['results'] if x['result']=='NOT_VERIFIED']
check('W131 exact QA tally',qa['summary']=={'PASS':6317,'FAIL':0,'NOT_VERIFIED':12})
check('W131 unresolved 9 placements + 3',len(unv)==12 and sum('asset not linked' in x['test'] for x in unv)==9)
fixed='docs/design/livs-skill-architecture-r01/g2a-r01/'
g2=source(fixed+'README.md',G2).decode()
g2rows=[line for line in g2.splitlines() if line.startswith('|') and len(line.split('|'))>4 and line.split('|')[1].isdigit()]
print('G2 gate rows',[(r.split('|')[1],r.split('|')[2]) for r in g2rows])
g2g=[r.split('|')[2] for r in g2rows if 1<=int(r.split('|')[1])<=12]
check('actual G2 gate tally remains',collections.Counter(g2g)=={'合格':5,'不合格':1,'未検証':6},collections.Counter(g2g))
visual=source(fixed+'stage1/review/matched-visual.md',G2).decode()
check('actual independent K/M visual reject', '## K　不合格' in visual and '## M　不合格' in visual)
hg=rsrc(w130+'w130-human/acceptance-r02.csv'); gates=rsrc(w130+'w130-chapters/chapter-acceptance.csv')
check('existing no game pass',len(hg)==115 and all(x['game_pass']=='False' for x in hg) and len(gates)==202 and all(x['game_status']=='UNTESTED' for x in gates))
country={r['country_id']:r for r in rsrc(w131+'w131-country/country-177-conditions.csv')}
check('baseline 177 country candidate',len(country)==177 and all(not x['actual_population'] and not x['actual_capacity'] for x in country.values()))
check('population budgets', [sum(int(r['migration_candidate_'+k]) for r in country.values()) for k in ('total','urban','rural')]==[500000000,350000000,150000000])
raw=source('docs/design/world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz',local=root/'w121-transport/inputs/territorial-allocation-candidate.npz')
rast=np.load(io.BytesIO(raw)); ix=rast['territorial_index_candidate']; land=rast['physical_land_candidate']; status=rast['allocation_status']
new={k:int(v['stable_grid_index']) for k,v in country.items() if k in ['P143','P144','P145','P146','P147']}
check('W108 exact detached 697 and 4043',np.count_nonzero((status==6)&land)==697 and np.count_nonzero((status==3)&land&np.isin(ix,list(new.values())))==4043)
district=jsrc(w131+'w131-district/district-input.json')
assets=jsrc(w131+'w131-assets/fixtures.json')
life=jsrc(w131+'w131-life/fixture.json')
pending('production actual recovery','G2 visual gate 12 failed; design inputs only. 0/115 runtime acceptance.')
pending('actual game shared save','Design only.')
def manifest(lane):
 d=root/lane; f=d/'integrity-sha256.txt'
 if not f.exists():pending(lane+' manifest','not frozen');return False
 for l in f.read_text().splitlines():
  h,fn=l.split(None,1); fn=fn.strip().lstrip('*'); q=d/fn
  check(lane+' manifest '+fn,q.is_file() and sha(q.read_bytes())==h,h)
 return True
def finish():
 summary=collections.Counter(x['result'] for x in results)
 (out/'crosscheck.json').write_text(json.dumps(dict(snapshot=BASE,scope='Independent design input QA only; no production, game, human visual or real capacity acceptance',summary=summary,results=results),ensure_ascii=False,indent=2)+'\n')
 print(dict(summary))

prior=jsrc(w132+'w132-qa/crosscheck.json')
check('W132 prior tally',prior['summary'].get('PASS')==703 and prior['summary'].get('FAIL',0)==0 and prior['summary'].get('NOT_VERIFIED')==10)
for k in ('w132-body/results.json','w132-contact/profiles.csv','w132-contact/dining-fit.csv','w132-district/design-candidate.json','w132-country/policy-inputs.json','w132-country/new-five-cell-policy.csv.gz','w132-country/water-catchment-boundary.csv','w132-country/new-five-policy-comparison.csv','w132-root/P147-housing-floor.json'):source(w132+k)
source_npz={}
for tag,mode in [('K','direct'),('M','field-local')]:
 raw=source(fixed+'stage1/'+mode+'/geometry.npz',G2,root/('w132-body/source/stage1__'+mode+'__geometry.npz'))
 source_npz[tag]=np.load(io.BytesIO(raw))
def metrics(v,f):
 t=v[f]; V=np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2]))/6
 vol=V.sum(); first=(V[:,None]*t.sum(axis=1)/4).sum(axis=0)
 # simplex second moments, includes origin vertex
 S=t.sum(axis=1); second=np.einsum('i,ij,ik->jk',V,S,S)+np.einsum('i,ilj,ilk->jk',V,t,t);second/=20
 return vol,first/vol,second
for tag,s in source_npz.items():
 v,f=s['exterior_v'],s['exterior_f'];V,C,M=metrics(v,f)
 check(tag+' exterior original volume',abs(abs(V)-.068118217)<1e-7,abs(V))
 check(tag+' original edge count',np.all(np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1),axis=0,return_counts=True)[1]==2))
if a.baseline_only:finish();raise SystemExit
def segments(v,f,h):
 t=v[f]; t=t[(t[:,:,2].min(1)<h)&(t[:,:,2].max(1)>h)]
 P=np.zeros((len(t),2,2)); A=np.zeros(len(t),int)
 for i,j in ((0,1),(1,2),(2,0)):
  s=(t[:,i,2]<h)!=(t[:,j,2]<h)
  u=t[s,i]; w=t[s,j]; p=u+(w-u)*((h-u[:,2])/(w[:,2]-u[:,2]))[:,None]
  P[s,A[s]]=p[:,:2];A[s]+=1
 return P
def outside(inner,outer):
 pts=np.vstack((inner[:,0],inner[:,1],inner.mean(axis=1)))
 x,y=pts.T; a,b=outer[:,0],outer[:,1]
 # Classic ray parity, avoiding horizontal lines.
 dy=b[:,1]-a[:,1]
 active=(a[:,1]>y[:,None])!=(b[:,1]>y[:,None])
 tx=a[:,0]+(y[:,None]-a[:,1])*(b[:,0]-a[:,0])/np.where(dy!=0,dy,1)
 inside=(np.sum(active&(tx>x[:,None]),axis=1)%2)==1
 # boundary tolerance 1 micron
 d=b-a; mag=(d*d).sum(axis=1);p=pts[:,None,:]-a
 t=np.clip(np.sum(p*d,axis=2)/np.where(mag>0,mag,1),0,1)
 gap=np.linalg.norm(p-t[:,:,None]*d,axis=2).min(axis=1)
 return int(np.count_nonzero(~inside&(gap>1e-6))),float(gap[~inside].max(initial=0))
def mesh():
 d=root/'w133-mesh';manifest('w133-mesh')
 if not (d/'results.json').exists():return
 s=source_npz['M'];v=s['pelvis_3_v'];f=np.vstack((s['pelvis_3_f'],s['pelvis_3_cap']));ext=s['exterior_v']
 for fn in sorted(d.glob('candidate-*.npz')):
  m=fn.stem; q=np.load(fn);u=q['pelvis_3_v'];i=q['exterior_changed_indices'];e=q['exterior_changed_v'];anchor=np.any(np.isclose(v[:,2,None],[.95,1.015,1.08],rtol=0,atol=1e-9),axis=1)
  check(m+' fixed anchors',np.array_equal(v[anchor],u[anchor]))
  check(m+' all z invariant',np.array_equal(v[:,2],u[:,2]))
  check(m+' valid delta indices',len(i)==len(set(i))==len(e) and np.all(i>=0) and np.all(i<len(ext)))
  from scipy.spatial import cKDTree
  dist,idx=cKDTree(v).query(ext[i]);check(m+' matched exterior to pelvis',(dist<1e-10).all() and np.array_equal(e,u[idx]))
  check(m+' no other exterior change by construction', np.all((ext[i,2]>.95)&(ext[i,2]<1.08)))
  V,C,M=metrics(v,f);V2,C2,M2=metrics(u,f)
  check(m+' volume fixed',abs(V-V2)*1e6<.001,abs(V-V2)*1e6)
  # closure topology unchanged; independent moments of affected shell with rho=920.
  dm=920*(V2-V);comdelta=920*(V2*C2-V*C)
  report=read(d/'results.json')['results'].get(m.split('-')[-1])
  if report is None and m.endswith('-C') and (d/'C-results.json').exists():report=read(d/'C-results.json')
  if report is None:pending(m+' report unavailable','Candidate new report not frozen');continue
  om=report['old'];nm=report['new'];cg=(np.array(om['com_mm'])/1000*om['mass_kg']+comdelta)/(om['mass_kg']+dm)
  check(m+' independent signed mass & COM (old report baseline)',np.allclose(cg*1000,nm['com_mm'],atol=1e-7) and abs(nm['mass_kg']-om['mass_kg']-dm)<1e-8)
  oldcenter=np.array(om['com_mm'])/1000; oldI=np.array(om['inertia_kg_m2']); oldQ=np.eye(3)*np.trace(oldI)/2-oldI+om['mass_kg']*np.outer(oldcenter,oldcenter); newQ=oldQ+920*(M2-M); centered=newQ-nm['mass_kg']*np.outer(cg,cg); newI=np.trace(centered)*np.eye(3)-centered;check(m+' independent inertia update',np.allclose(newI,nm['inertia_kg_m2'],rtol=0,atol=1e-8))
  # section intersection with inner muscle shell; negative counts separately from numerical checks.
  inner=s['pelvis_2_v']; fi=s['pelvis_2_f']; fo=s['pelvis_3_f']; oldout=[];newout=[];section_err=[]; tag=m.split('-')[-1]; profile={float(t['z_mm']):t for t in rows(d/('C-profiles.csv' if tag=='C' else 'profiles.csv')) if t['candidate']==tag}
  for h in np.arange(.9505,1.08,.004):
   r=segments(inner,fi,h);p0=segments(v,fo,h);p1=segments(u,fo,h);oldout.append(outside(r,p0));newout.append(outside(r,p1));row=profile[round(h*1000,1)];section_err.append(max(abs(np.ptp(p0[:,:,0])*1000-float(row['old_width_mm'])),abs(np.ptp(p1[:,:,0])*1000-float(row['width_mm']))))
  check(m+' independent sampled width profile',max(section_err)<1e-6,max(section_err))
  flags=[(n,o) for n,o in zip(newout,oldout) if n[0]>o[0]]
  if flags:pending(m+' sampled muscle containment',{'new_worse_sections':len(flags),'max_outside_m':max(a[1] for a,b in flags),'old_bad':sum(x[0]>0 for x in oldout),'new_bad':sum(x[0]>0 for x in newout)})
  else:check(m+' sampled muscle containment nonregression', True,{'old_bad':sum(x[0]>0 for x in oldout),'new_bad':sum(x[0]>0 for x in newout)})
  pending(m+' exact self intersection and anatomy','Section samples not continuous intersection certificate or visual acceptance.')
mesh()
def district133():
 d=root/'w133-district';manifest(d.name)
 if not (d/'results.json').exists():return
 q=read(d/'results.json'); r=rows(d/'adult-triplets.csv')
 check('district no runtime',q['scope']=='design_only_no_actual_body_or_game')
 for n,x in q['sources'].items():
  raw=source(x['path'],x['commit'],root/n);check('district source hash '+n,sha(raw)==x['sha256'] and blob(raw)==x['blob'])
 old=rows(root/'w132-contact/dining-fit.csv')
 keyed={(x['layout'],x['west_profile'],x['east_profile'],x['north_profile']):x['conditional_fit'] for x in old}
 check('864 distinct adult layouts/modes',len(r)==len({(x['layout'],x['mode'],x['west'],x['east'],x['north']) for x in r})==864)
 check('all matched old 432 comparisons',all(x['old_fit']==keyed[(x['layout'],x['west'],x['east'],x['north'])] for x in r))
 for x in q['summary']:
  rr=[a for a in r if a['layout']==x['layout'] and a['mode']==x['mode']]
  check('district '+x['layout']+' '+x['mode']+' aggregate',len(rr)==x['n']==216 and sum(a['fit']=='True' for a in rr)==x['fit'] and sum(a['old_fit']=='True' for a in rr)==27)
 for fam in q['family']:
  check('family hypothetical '+fam['layout']+' '+fam['mode'],fam['profile_ids']==['P1700','P1800','C10-hypothetical'] and len(set(fam['seat_ids']))==3)
  if fam['fit']:
   cc=fam['settings'];check('family common adjustable height '+fam['layout'],len(cc)==3 and len(set(a['table_height'] for a in cc))==1 and all(.70<=a['table_height']<=.85 and .35<=a['seat']<=.62 and 0<=a['footrest']<=.3 for a in cc))
 pending('real child, simultaneous seated use and mechanisms','Candidate task-specific hypothetical dimensions, not measured child or actual physical interaction.')
def water133():
 d=root/'w133-water';manifest(d.name)
 if not (d/'validation.json').exists():return
 m=read(d/'source-manifest.json')
 for x in m['git_sources']:
  raw=source(x['repo'],local=root/x['local']);check('water fixed source '+x['repo'],sha(raw)==x['sha256'] and blob(raw)==x['git_blob'])
 rawarrays={}
 for name,h in m['W121_replayed_Hstrict_sha256'].items():
  raw=(root/f'w121-recovered/terrain-base/Hstrict-{name}.bin').read_bytes();check('Hstrict raw '+name,sha(raw)==h)
  rawarrays[name]=np.frombuffer(raw,dtype={'land':'u1','z':'<i2'}.get(name,'<i4'))
 own=ix.ravel();l=land.ravel();nxt=rawarrays['next']; outs=rawarrays['out']; idx0=np.flatnonzero(l&(nxt>=0));dest=own[nxt[idx0]]
 for x in rows(d/'Hstrict-boundary-comparison.csv'):
  code=int(x['current_code']); mask=own==code; o=np.unique(outs[mask]); sea=o[(o>0)&(o<=len(own))];inland=o[o>len(own)]; assoc=l&np.isin(outs,o)
  check('water raw topology '+x['country_id'],[len(sea),len(inland),int((own[sea-1]!=code).sum()),int(assoc.sum()),int((assoc&~mask).sum()),int(((own[idx0]!=code)&(dest==code)).sum()),int(((own[idx0]==code)&(dest!=code)).sum())]==[int(x[k]) for k in ('Hstrict_sea_outlets','Hstrict_inland_outlets','Hstrict_sea_outlets_outside','Hstrict_associated_catchment_cells','Hstrict_associated_outside_cells','Hstrict_cross_ownership_import_edges','Hstrict_cross_ownership_export_edges')])
  check('water country and exact land '+x['country_id'],int(x['current_code'])==new[x['country_id']] and int(x['land_cells'])==np.sum((ix==int(x['current_code']))&(status==3)&land) and not x['actual_supply_m3_day'] and not x['actual_water_rights'])
 for x in rows(d/'seasonal-requirement-bounds.csv'):
  c=country[x['country_id']]; net=(int(c['migration_candidate_urban'])*120+int(c['migration_candidate_rural'])*80)/1000*float(x['days']);runoff=float(x['W109_C_runoff_potential_m3'])
  check('season '+x['country_id']+' '+x['time_mapping']+' '+x['season'],math.isclose(net,float(x['net_demand_m3']),abs_tol=.000001) and math.isclose(net/.75,float(x['gross_demand_m3']),abs_tol=.000001) and abs(max(0,net/.75-runoff)-float(x['minimum_external_m3_if_all_runoff']))<1e-5 and not x['actual_capacity'])
 for x in rows(d/'storage-outage-14d.csv'):
  f={k:float(v) for k,v in x.items() if k not in ['country_id','condition','actual_capacity']}
  balance=f['initial_gross_storage_m3']+f['conditional_source_input_m3']-f['end_gross_storage_m3']-f['delivered_m3']-f['domestic_and_transmission_losses_m3']-f['spill_m3']
  check('storage conservation '+str((x['country_id'],x['local_share'],x['storage_initial_days'],x['condition'])),abs(balance)<1e-5 and abs(f['total_net_demand_m3']-f['delivered_m3']-f['failed_net_m3'])<1e-5 and not x['actual_capacity'])
 pending('real water capacity and water rights','Hydrology/runoff proxies and hypothetical supply/outage only.')
def transport133():
 d=root/'w133-transport';manifest(d.name)
 if not (d/'results.json').exists():return
 m=read(d/'source-manifest.json')
 for x in m:
  raw=(root/x['local']).read_bytes();check('transport source hash '+x['local'],sha(raw)==x['sha256'])
  if 'path' in x:check('transport source blob '+x['path'],blob(source(x['path'],local=root/x['local']))==x['git_blob'])
 q=read(d/'results.json');check('transport no false allocation',q['cell_count']==4043 and q['detached_excluded']==697 and q['world_population']==500000000 and q['actual_capacity'] is None)
 pp=rows(d/'corridor-paths.csv');cc=rows(d/'corridor-screen.csv')
 z=np.fromfile(root/'w121-recovered/terrain-base/Hstrict-z.bin',dtype=np.int16).reshape(ix.shape)
 H,W=ix.shape; lat=np.arcsin(1-2*(np.arange(H)+.5)/H);dx=2*1250*np.arcsin(np.cos(lat)*np.sin(np.pi/W));dy=1250*np.abs(np.diff(lat))
 for x in cc:
  p=sorted([a for a in pp if a['route_id']==x['route_id']],key=lambda a:int(a['order']))
  if not p:check(x['route_id']+' no path no capacity',not x['nearest_hub'] and not x['actual_capacity']);continue
  coords=[(int(a['row']),int(a['col'])) for a in p]
  valid=all(int(a['cell_id'])==y*W+c and land[y,c] and status[y,c]!=6 and int(a['height_m'])==z[y,c] for a,(y,c) in zip(p,coords))
  grades=[];length=0
  for (y,c),(yy,ccol) in zip(coords,coords[1:]):
   if abs(y-yy)+min(abs(c-ccol),W-abs(c-ccol))!=1:valid=False;break
   km=dx[y] if y==yy else dy[min(y,yy)]
   length+=km;grades.append(abs(int(z[y,c])-int(z[yy,ccol]))/(km*10))
  check(x['route_id']+' independent path adjacency/terrain/grade',valid and len(coords)-1==int(x['edge_count']) and abs(length-float(x['distance_km']))<.001 and max(grades,default=0)<=float(x['threshold_pct'])+1e-7 and abs(max(grades,default=0)-float(x['max_edge_grade_pct']))<1e-5 and not x['actual_capacity'] and not x['boundary_permission'])
 for x in rows(d/'housing-land-sensitivity.csv'):
  c=country[x['country_id']];n=int(c['migration_candidate_total']);u=int(x['urban_placed']);r=int(x['rural_placed'])
  check('housing '+x['country_id']+' '+x['domain']+' '+x['mode']+' '+x['housing_fraction'],u+r+int(x['unplaced'])==n and abs(sum(float(x[k]) for k in ('housing_fraction','food_fraction','industry_fraction','protected_fraction'))-1)<1e-8 and not x['actual_capacity'])
 pending('real corridor engineering, border permission and carrying capacity','Screened path cells are geography-only.')
def root133():
 d=root/'w133-root'
 p=d/'breakfast-claims-results.json';r=read(p)
 check('breakfast exact three IDs/time',set(r['meal_actor_ids'])=={'liv:w131-aya','liv:w131-mio','liv:w131-ren'} and r['world_minutes']==[390,405])
 for row in r['results']:
  claims=[x['seat_id'] for x in row['claims'] if x['seat_id']];check('breakfast '+row['variant'],len(claims)==len(set(claims))==row['reservation_count'] and not row['actual_pose_pass'] and row['dimension_fit_for_named_family'] is None)
 p1=d/'adaptive-breakfast-results.json'
 if p1.exists():
  q=read(p1);check('adaptive exact current source sha',q['source_sha256']['district']==sha((root/'w133-district/results.json').read_bytes()) and q['source_sha256']['breakfast']==sha(p.read_bytes()))
  for row in q['rows']:
   check('adaptive '+row['layout']+' '+row['mode'],len(set(x['seat_id'] for x in row['assignments']))==3 and row['world_time_minutes']==[390,405] and not row['actual_pose_pass'] and row['actual_body_position'] is None)
def joint133():
 d=root/'w133-root';p=d/'joint-delivery-results.json'
 if not p.exists():return
 q=read(p);refs={'water':'w133-water/annual-other-source-bounds.csv','corridors':'w133-transport/corridor-screen.csv','food':'w133-transport/imports-throughput.csv','storage':'w133-water/storage-outage-14d.csv'}
 for k,v in refs.items():check('joint source '+k,sha((root/v).read_bytes())==q['source_sha256'][k])
 for r in q['results']:
  n=math.ceil(r['food_equivalents_per_day']/5000)+math.ceil(r['road_water_m3_day']/20)
  check('joint slots '+r['country_id']+' '+r['scenario'],n==r['combined_delivery_slots'] and all(r[k] is None for k in ('actual_capacity','actual_road','actual_source')) and abs(r['illustrative_roundtrip_slot_km']-2*n*r['one_way_coarse_km'])<.011)
def visual133():
 d=root/'w133-visual';manifest(d.name)
 files=[d/n for n in ('candidate-map.json','third-map.json')]
 basev=read(d/'baseline-map.json');candidate_hash={sha(p.read_bytes()) for p in (root/'w133-mesh').glob('candidate-*.npz')}
 for f in files:
  if not f.exists():continue
  q=read(f);check(f.name+' exact camera and shading',all(q[k]==basev[k] for k in ('views','center','scale_px_per_m','size','shading')))
  for a in q['mapping']:
   check(a['label']+' render and diagnostic source hashed',a['source_sha256'] in candidate_hash and sha((d/(a['label']+'.png')).read_bytes())==a['render_sha256'])
 pending('independent visual does not adopt human','New local diagnostic review separate from gate12 official rejected.')
district133();water133();transport133();root133();joint133();visual133()
finish()
