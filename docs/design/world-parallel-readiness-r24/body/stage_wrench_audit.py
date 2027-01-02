import pathlib,json,ast,hashlib,numpy as np
D=pathlib.Path(__file__).parent;P=D.parents[1]/'parallel-r23';f=P/'body/geometry-source.log';sha=hashlib.sha256(f.read_bytes()).hexdigest()
assert sha==next(x['sha256'] for x in json.load(open(P/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/geometry-source.log')
pts=[]
for label,a,b in ast.literal_eval(f.read_text().splitlines()[-1]):
 if label.startswith('table/leg'):
  c=(np.array(a)+b)/2;pts.append([.72+(c[0]-.7)*.71/.8,0.,-.65+(c[2]+.7)*1.3/1.4])
pts=np.array(pts);result=[]
for n in (120,240,480):
 for c in ('move','overload','withdrawal'):
  pa=D/f'R24-{c}-{n}.json';pe=D/f'ENERGY-{c}-{n}.json'
  if not pa.exists() or not pe.exists():continue
  r=json.load(open(pa));e=json.load(open(pe));checks=0;worst={};fail=[]
  def ck(key,x,lim):
   global checks
   z=float(x);checks+=1;worst[key]=max(worst.get(key,0.),z)
   if z>lim:fail.append([key,z,lim])
  for p,ep in zip(r['phases'],e['phases']):
   assert p['name']==ep['phase']
   for h,j in zip(p['history'],ep['rows']):
    F=np.array(h['corner_forces']);P0=np.array(h['corner_points']);dx=h['table_dx_m'];C=np.array([1.075+dx,.45,0.]);Pa=pts+[dx,0,0];A=np.array([j['actuator_N'],0,0]);G=np.array([0,-20*9.81,0]);MA=np.array([20*h['table_accel_m_s2'],0,0])
    if j['ground_force_N'] is None:ck('ground solution exists',1,0);continue
    S=np.array(j['ground_force_N']);PF=F[8:].sum(0)
    ck('stage direct force',max(abs(S.sum(0)+A+G-PF-MA)),1e-7)
    ck('stage direct moment about COM',max(abs(np.cross(Pa-C,S).sum(0)-np.cross(P0[8:]-C,F[8:]).sum(0))),1e-7)
    ck('stage nonnegative normal',max(0,-S[:,1].min()),1e-8)
    ck('stage tangential friction',max(0,np.max(abs(S[:,[0,2]]).sum(1)-.4*S[:,1])),1e-7)
    ck('stage guide longitudinal zero support',max(abs(S[:,0])),1e-8)
    ck('combined body and stage force',max(abs(F[:8].sum(0)+S.sum(0)+A+G-np.array(h['net_force'])-MA)),1e-5)
    ck('combined body and stage moment',max(abs(np.cross(P0[:8],F[:8]).sum(0)+np.cross(Pa,S).sum(0)+np.cross(C,A+G)-np.array(h['net_moment'])-np.cross(C,MA))),1e-5)
  result.append(dict(n=n,case=c,checks=checks,passes=checks-len(fail),failures=fail,worst=worst,source_sha256=sha))
(D/'STAGE-WRENCH-AUDIT.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
