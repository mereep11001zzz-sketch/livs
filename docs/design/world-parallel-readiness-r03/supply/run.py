import pathlib,hashlib,json,csv,subprocess,tempfile,heapq,math,collections
import numpy as np
D=pathlib.Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r02';Q=R/'parallel-r01'
def tsv(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,x): (D/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def write(n,rows):
 with (D/n).open('w') as h:
  w=csv.DictWriter(h,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
test=[]
def ck(n,x):test.append(dict(test=n,pass_=bool(x)));assert x,n
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for r in json.loads((D/'geo-lock.json').read_text()):ck('geometry source '+r['file'],h(D/r['file'])==r['sha256'] and (D/r['file']).stat().st_size==r['bytes'])
locks=[]
for root,files in [(P,['supply/hub-intake-crosswalk.tsv','supply/sources/livs-priority-protein-r01/trade-investment-target/priority-monthly-land-water-animal.tsv','supply/water-annual-sensitivity.tsv']), (Q,['climate/results/intake-month-handoff.tsv','climate/results/country-month-handoff.tsv','climate/route_check.cpp'])]:
 pub={r['path']:r for r in json.loads((root/'PUBLICATION-MANIFEST.json').read_text())['files']}
 for f in files:
  q=root/f;ck('prior SHA '+f,h(q)==pub[f]['sha256']);locks.append(dict(parent=root.name,path=f,sha256=h(q),bytes=q.stat().st_size))
ck('exact route oracle',h(D/'route_check.cpp')==h(Q/'climate/route_check.cpp'));dump('prior-lock.json',locks)
g=np.load(D/'sources/N08-geography-design-r02.npz');t=np.load(D/'sources/revised-drainage-topology.npz');c=np.load(D/'sources/BASE-monthly.npz')
Z=g['z'].ravel();land=g['land'].ravel();owner=g['territory'].ravel();sea=g['sea'].ravel();nx=t['next'].ravel();out=t['out'].ravel()
N=len(Z);W=3000;H=1500;A=4*math.pi*1250**2/N;Rkm=1250;lid=np.flatnonzero(land);co=(lid//W//10)*300+(lid%W//10);frac=c['land'].ravel()
hubs=[r for r in tsv(P/'supply/hub-intake-crosswalk.tsv') if r['country_id']=='N06'];old=[r for r in hubs if r['candidate_intake_cell']!='MISSING'];missing=[r for r in hubs if r['candidate_intake_cell']=='MISSING']
ck('two missing nine existing',len(missing)==2 and len(old)==9)
# candidate reach via same-country land, 4-neighbor, spherical true spacing, <=12% grade and <=30km. Selection is a proposed screen, not facility.
def adj(i):
 y,x=divmod(i,W);return [j for j in ((y*W+(x-1)%W),(y*W+(x+1)%W),i-W,i+W) if 0<=j<N]
def dist(i,j):
 yi,xi=divmod(i,W);yj,xj=divmod(j,W);a=math.asin(1-2*(yi+.5)/H);b=math.asin(1-2*(yj+.5)/H);dl=(xj-xi)*2*math.pi/W
 return Rkm*2*math.asin(min(1,math.sqrt(math.sin((b-a)/2)**2+math.cos(a)*math.cos(b)*math.sin(dl/2)**2)))
def reach(seed,grade=.12,cap=30):
 d={seed:0.};prev={};heap=[(0.,seed)]
 while heap:
  x,i=heapq.heappop(heap)
  if x!=d[i]:continue
  for j in adj(i):
   if not land[j] or owner[j]!=6:continue
   l=dist(i,j)
   if abs(int(Z[i])-int(Z[j]))>l*1000*grade:continue
   y=x+l
   if y<=cap and y<d.get(j,float('inf')):d[j]=y;prev[j]=i;heapq.heappush(heap,(y,j))
 return d,prev
def path(seed,cell,prev):
 a=[cell]
 while a[-1]!=seed:a.append(prev[a[-1]])
 return a[::-1]
reachsets={};paths={}
for x in missing:
 seed=int(x['reference_cell']);ck('reference land N06 '+x['hub_id'],land[seed] and owner[seed]==6)
 for grade,cap in [(.06,30),(.12,30),(.20,30),(.12,60),(.12,90)]:
  d,pr=reach(seed,grade,cap);reachsets[(x['hub_id'],grade,cap)]=d;paths[(x['hub_id'],grade,cap)]=pr
qids=sorted(set([int(r['candidate_intake_cell']) for r in old]+[int(r['reference_cell']) for r in missing]+[i for d in reachsets.values() for i in d]));qindex={i:j for j,i in enumerate(qids)}
# 12 actual diagnostic months; full geographic graph checked by independent R01 oracle. Store only interest points.
F=np.zeros((12,len(qids)));coarse=c['fields']
conserve=[]
with tempfile.TemporaryDirectory() as tmp:
 tmp=pathlib.Path(tmp);exe=tmp/'route';subprocess.run(['g++','-O2','-std=c++17',str(D/'route_check.cpp'),'-o',str(exe)],check=True)
 for m in range(12):
  a=coarse[m,5].ravel().astype(float);v=np.zeros(N);v[lid]=a[co]/frac[co]*A*1000
  with (tmp/'in').open('wb') as f:
   np.asarray([N,1],dtype='<i4').tofile(f);np.asarray(land,dtype='u1').tofile(f);np.asarray(nx,dtype='<i4').tofile(f);np.asarray(out,dtype='<i4').tofile(f);v.tofile(f)
  r=subprocess.run([str(exe),str(tmp/'in'),str(tmp/'out')],capture_output=True,text=True,check=True)
  raw=np.fromfile(tmp/'out',dtype='<f8');F[m]=raw[qids]
  src,term,delta=map(float,r.stdout.strip().splitlines()[-1].split()[2:]);ck(f'month {m+1} conservation',abs(delta)<max(1,src)*1e-9)
  conserve.append(dict(month=m+1,runoff_m3=src,terminal_m3=term,relative_residual=abs(delta)/max(1,src)))
 dump('route-conservation.json',conserve)
def flow(i):return F[:,qindex[i]]
olds=tsv(Q/'climate/results/intake-month-handoff.tsv')
rr=[r for r in olds if r['country_id']=='N06'];ck('old 108 rows',len(rr)==108)
for r in rr:ck('old flow '+r['hub_id']+' '+r['month'],abs(flow(int(r['intake_cell']))[int(r['month'])-1]-float(r['runoff_upstream_m3']))<.005)
# Choose strongest annual diagnostic yield, deterministic tie break; dry month sensitivity separate.
res=[];pathrows=[];selected=[];candrows=[]
for x in missing:
 hub=x['hub_id'];seed=int(x['reference_cell'])
 for grade,cap in [(.06,30),(.12,30),(.20,30),(.12,60),(.12,90)]:
  d=reachsets[hub,grade,cap];pr=paths[hub,grade,cap];choice=min(d,key=lambda i:(-float(flow(i).sum()),d[i],i));v=flow(choice);p=path(seed,choice,pr);ck('path valid '+hub+str(grade)+str(cap),p[0]==seed and p[-1]==choice and all(j in adj(i) and abs(int(Z[i])-int(Z[j]))<=dist(i,j)*1000*grade+1e-9 for i,j in zip(p,p[1:])))
  res.append(dict(hub=hub,grade=grade,search_km=cap,reachable_cells=len(d),cell=choice,basin=int(out[choice]),distance_km=round(d[choice],6),static_head_m=int(Z[seed])-int(Z[choice]),annual_diagnostic_m3=round(float(v.sum()),3),minimum_month_m3=round(float(v.min()),3),zero_months=int(sum(v==0)),screen_status='NO_POSITIVE_DIAGNOSTIC' if v.sum()==0 else 'POSITIVE_DIAGNOSTIC_NOT_QUALIFIED',qualification='DIAGNOSTIC_ONLY',actual_intake=False))
  for n,i in enumerate(p):pathrows.append(dict(hub=hub,grade=grade,search_km=cap,seq=n,cell=i,height_m=int(Z[i])))
  if grade==.12 and cap==30:selected.append((hub,choice))
 for i,distance in sorted(reachsets[hub,.12,30].items()):
  candrows.append(dict(hub=hub,cell=i,basin=int(out[i]),distance_km=round(distance,6),annual_diagnostic_m3=round(float(flow(i).sum()),3),minimum_month_m3=round(float(flow(i).min()),3)))
write('candidate-screen.tsv',res);write('candidate-paths.tsv',pathrows);write('reachable-cells.tsv',candrows)
# Identify exact catchment upstream sets from fixed directed graph; union excludes nested upstream gauge count.
# Reverse graph through CSR sorted downstream pointer; no cross-border or shared source ownership implied.
valid=lid[nx[lid]>=0];ix=np.argsort(nx[valid],kind='stable');pred=valid[ix];cnt=np.bincount(nx[valid],minlength=N);off=np.r_[0,cnt.cumsum()]
def catch(i):
 seen={i};stack=[i]
 while stack:
  a=stack.pop()
  for b in pred[off[a]:off[a+1]]:
   b=int(b)
   if b not in seen: seen.add(b);stack.append(b)
 return seen
points=[(r['hub_id'],int(r['candidate_intake_cell'])) for r in old]+selected
catchments={k:catch(i) for k,i in points};details=[];pair=[];monthly=[]
for k,i in points:
 cset=catchments[k];foreign=sum(owner[x]!=6 for x in cset)
 details.append(dict(hub_id=k,intake_cell=i,basin=int(out[i]),catchment_cells=len(cset),catchment_km2=round(len(cset)*A,6),not_N06_cells=foreign,foreign_or_unassigned_share=round(foreign/len(cset),9),actual_withdrawal=False))
 for m,v in enumerate(flow(i),1):
  monthly.append(dict(hub_id=k,intake_cell=i,month=m,runoff_upstream_m3=round(float(v),3),mean_m3_per_world_second=round(float(v)/([31,28,31,30,31,30,31,31,30,31,30,31][m-1]*86400),6),qualification='DIAGNOSTIC_ONLY',allow_as_supply=False,withdrawal_qualified=False))
for j,(k,i) in enumerate(points):
 for h,b in points[j+1:]:
  inter=catchments[k]&catchments[h]
  ck('drainage nested or disjoint '+k+h,not inter or inter==catchments[k] or inter==catchments[h])
  pair.append(dict(a=k,b=h,overlap_cells=len(inter),nested=bool(inter),same_basin=bool(out[i]==out[b])))
write('catchments.tsv',details);write('catchment-overlap.tsv',pair);write('intake-month-diagnostic.tsv',monthly)
# Use maximal disjoint catchments only, then diagnostic local same-country portion (not actual capacity).
uniq={};acc=[]
for k,i in points:
 if i not in uniq:uniq[i]=k
maximal=[(k,i) for i,k in uniq.items() if not any(catchments[k]<catchments[h] for h,j in points if h!=k)]
allset=set.union(*catchments.values());ck('catchment union exact',sum(len(catchments[k]) for k,i in maximal)==len(allset))
oldset=set.union(*(catchments[k] for k,i in points[:len(old)]));newset=allset-oldset
def volume(cset,m):
 ids=np.array(sorted(cset),dtype=int);idx=(ids//W//10)*300+(ids%W//10)
 return float((coarse[m,5].ravel()[idx].astype(float)/frac[idx]*A*1000).sum())
base=tsv(P/'supply/sources/livs-priority-protein-r01/trade-investment-target/priority-monthly-land-water-animal.tsv')
base=[r for r in base if r['country_id']=='N06' and r['case']=='TRADE25_TRAINING075'];base.sort(key=lambda r:int(r['month']));ck('12 N06 prior months',len(base)==12)
union=[]
for m,r in enumerate(base):
 gross=sum(float(flow(i)[m]) for k,i in maximal);u=volume(allset,m);local=volume({i for i in allset if owner[i]==6},m);increment=volume({i for i in newset if owner[i]==6},m)
 ck('union accumulation '+str(m+1),abs(gross-u)<max(1,u)*1e-10)
 union.append(dict(month=m+1,gross_union_m3=round(u,3),local_N06_runoff_m3=round(local,3),new_disjoint_local_diagnostic_m3=round(increment,3),prior_candidate_capture_m3=float(r['capture_m3']),actual_new_water_m3=0))
write('union-diagnostic.tsv',union)
# Hypothetical replacement screen only: no additive source. Test max use fractions of LOCAL unique runoff.
stress=[]
for f in [0,.05,.15,.30,1.]:
 s=0;totgap=0;domgap=0;ov=0
 for m,r in enumerate(base):
  cap=float(r['water_capacity_m3']);q=union[m]['local_N06_runoff_m3']*f;dom=float(r['domestic_industry_served_m3']);farm=float(r['human_herd_feed_water_m3']);avail=s+q;d=min(dom,avail);a=min(farm,max(0,avail-d));left=avail-d-a;spill=max(0,left-cap);end=left-spill
  ck('finite replacement balance '+str(f)+':'+str(m+1),abs(s+q-d-a-spill-end)<1e-5 and end>=-1e-5 and end<=cap+1e-5)
  totgap+=farm-a;domgap+=dom-d;ov+=spill;s=end
 stress.append(dict(assumed_local_fraction=f,domestic_gap_m3=round(domgap,3),farm_gap_m3=round(totgap,3),closing_storage_m3=round(s,3),overflow_m3=round(ov,3),actual_supply=False))
write('replacement-stress.tsv',stress)
ck('no qualified discharge',all(not x['allow_as_supply'] and not x['withdrawal_qualified'] for x in monthly));ck('no credited new water',all(x['actual_new_water_m3']==0 for x in union))

# Determine zero causes only within existing file: positive source cells in contributing catchments.
zeros=[]
for k,i in points:
 if k not in ['N06-U01','N06-U03']:continue
 ids=np.array(sorted(catchments[k]),dtype=int);idx=sorted(set((ids//W//10)*300+(ids%W//10)))
 for m in range(12):
  vv=coarse[m,5].ravel()[idx]
  ck('zero diagnostic input propagation '+k+str(m+1),not np.any(vv>0) and flow(i)[m]==0)
  zeros.append(dict(hub_id=k,month=m+1,upstream_fine_cells=len(ids),coarse_cells=len(idx),nonzero_coarse_runoff_cells=int(np.count_nonzero(vv)),maximum_coarse_runoff_mm=float(vv.max()),diagnostic_only=True,actual_zero_water=False))
write('zero-diagnostic-attribution.tsv',zeros)
# Candidate-only admission: exact identity, interval and lock check; promotion of any diagnostic record always rejected.
geo_sha=next(r['sha256'] for r in json.loads((D/'geo-lock.json').read_text()) if 'N08-geography' in r['file'])
drain_sha=next(r['sha256'] for r in json.loads((D/'geo-lock.json').read_text()) if 'drainage-topology' in r['file'])
source_sha=next(r['sha256'] for r in json.loads((D/'geo-lock.json').read_text()) if 'BASE-monthly' in r['file'])
bounds=np.r_[0,np.cumsum([31,28,31,30,31,30,31,31,30,31,30,31])*86400]
expected={(r['hub_id'],r['intake_cell'],r['month']):r['runoff_upstream_m3'] for r in monthly}
def admit(x):
 k=(x.get('hub_id'),x.get('intake_cell'),x.get('month'));m=x.get('month')
 return (k in expected and x.get('country_id')=='N06' and x.get('geo')==geo_sha and x.get('drain')==drain_sha and x.get('source')==source_sha and x.get('unit')=='m3/world_month' and 1<=m<=12 and x.get('start')==bounds[m-1] and x.get('end')==bounds[m] and x.get('runoff_upstream_m3')==expected[k] and x.get('qualification')=='DIAGNOSTIC_ONLY' and x.get('allow_as_supply') is False and x.get('withdrawal_qualified') is False)
a=[]
for x in monthly:
 m=x['month'];q=x|dict(country_id='N06',geo=geo_sha,drain=drain_sha,source=source_sha,unit='m3/world_month',start=int(bounds[m-1]),end=int(bounds[m]))
 ck('diagnostic admits '+x['hub_id']+str(m),admit(q));a.append(q)
for lab,patch in [('unknown-location',{'intake_cell':-1}),('wrong-hub',{'hub_id':'N06-UXX'}),('wrong-source',{'source':'x'}),('wrong-geography',{'geo':'x'}),('wrong-drainage',{'drain':'x'}),('wrong-world-clock',{'end':11100}),('wrong-unit',{'unit':'liter'}),('changed-runoff',{'runoff_upstream_m3':123.123}),('promote-supply',{'allow_as_supply':True}),('promote-qualification',{'withdrawal_qualified':True}),('actual-status',{'qualification':'ACTUAL'}),('wrong-country',{'country_id':'N03'})]:
 ck('reject '+lab,not admit(a[0]|patch))
write('diagnostic-handoff.tsv',a)
dump('audit-results.json',dict(checks=len(test),passed=sum(x['pass_'] for x in test),tests=test,actual_water=False,qualified_source_count=0,selected_sites=selected))
print('PASS',len(test),selected,res,stress)
