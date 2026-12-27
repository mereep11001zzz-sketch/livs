"""WORLD136 independent QA. Evidence-only, no adoption."""
import numpy as np, hashlib, collections, csv, gzip, json, subprocess, math, io, argparse
from pathlib import Path
P=Path(__file__).resolve().parent; ROOT=P.parent; REPO=ROOT/'livs-geo-cache'
BASE='e4be438e4eb3d927fdfd96f58a1dc3d82614053e'; OLD='45781b1303f221d1689632aa636aaeecbb51374d'; G2='016a599d8882dd12ab385d0799194a40fc4fdd41'
PREFIX='docs/design/world-reference-body-and-world-r01/'
R=[]
def ck(name,ok,detail=None): R.append(dict(test=name,result='PASS' if bool(ok) else 'FAIL',detail=detail))
def pending(name,detail):R.append(dict(test=name,result='NOT_VERIFIED',detail=detail))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(x):return hashlib.sha1(b'blob '+str(len(x)).encode()+b'\0'+x).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(REPO),*args])
def tree(ref):
 return {p.split('\t')[1]:p.split('\t')[0].split()[2] for p in git('ls-tree','-r',ref).decode().splitlines()}
T=tree(BASE)
def fixed(local,repo=None,ref=BASE):
 p=Path(local);b=p.read_bytes(); path=repo or PREFIX+str(p.relative_to(ROOT));bt=T[path] if ref==BASE else git('ls-tree',ref,path).decode().split()[2]
 ck('fixed '+path,blob(b)==bt,{'blob':bt,'sha256':hashlib.sha256(b).hexdigest()});return b
def rows(p):
 p=Path(p);op=gzip.open if p.suffix=='.gz' else open
 with op(p,'rt',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def read(p):return json.loads(Path(p).read_text())
def manifest(lane,pinned=False):
 d=ROOT/lane; p=d/'integrity-sha256.txt'
 if not p.exists(): pending(lane+' manifest','unfrozen');return
 if pinned:fixed(p)
 for l in p.read_text().splitlines():
  h,path=l.split(maxsplit=1);f=d/path.strip().lstrip('*')
  ck(lane+' manifest '+path, f.is_file() and sha(f)==h)
  if pinned and f.is_file():fixed(f)
ck('fixed tree',git('show','-s','--format=%T',BASE).decode().strip()=='7432f3408a376c87904c828f38eacdd1cdc4baba')
for path,h in T.items():
 if path.startswith(PREFIX):
  name=path[len(PREFIX):];f=P/'w135-fixed-readme.md' if name=='README.md' else ROOT/name
  ck('W135 pinned '+name,f.is_file() and blob(f.read_bytes())==h,{'blob':h,'sha256':sha(f) if f.is_file() else None})
ck('old entire pinned path count',sum(path.startswith(PREFIX) for path in T)==91)
fixed(ROOT/'w135-design-index.md','docs/design/README.md')
for lane in ['w135-body','w135-reference','w135-hydro','w135-food','w135-district','w135-root','w135-qa']:manifest(lane)
q=read(ROOT/'w135-qa/crosscheck.json');ck('W135 independent QA tally preserved',q['summary']=={'PASS':9959,'NOT_VERIFIED':10,'FAIL':2})
oldpref='docs/design/world-district-country-conditions-r01/'
cp=ROOT/'w131-country/country-177-conditions.csv';fixed(cp,oldpref+'w131-country/country-177-conditions.csv',OLD)
country=rows(cp);ck('177 countries fixed count',len(country)==177 and len({r['country_id'] for r in country})==177)
ck('500M 350M 150M population candidate totals',[sum(int(x['migration_candidate_'+k]) for x in country) for k in ['total','urban','rural']]==[500000000,350000000,150000000])
ck('actual national capacities remain null',all(not r['actual_population'] and not r['actual_capacity'] for r in country))
country={x['country_id']:x for x in country}
gates=ROOT/'w130-human/acceptance-r02.csv';ch=ROOT/'w130-chapters/chapter-acceptance.csv';oldpre='docs/design/world-production-inputs-r01/'
fixed(gates,oldpre+'w130-human/acceptance-r02.csv',OLD);fixed(ch,oldpre+'w130-chapters/chapter-acceptance.csv',OLD)
ck('no runtime acceptance (0/115,202 untested)',len(rows(gates))==115 and all(r['game_pass']=='False' for r in rows(gates)) and len(rows(ch))==202 and all(r['game_status']=='UNTESTED' for r in rows(ch)))
# Source old G2 remains untouched; W135 candidate must be measured from arrays
meshpath=ROOT/'w132-body/source/stage1__field-local__geometry.npz';fixed(meshpath,'docs/design/livs-skill-architecture-r01/g2a-r01/stage1/field-local/geometry.npz',G2)
M=np.load(meshpath)
def solid(v,f):
 tri=v[f];vol=np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2]))/6
 S=tri.sum(1)
 C=np.sum(vol[:,None]*S/4,axis=0)/sum(vol)
 Q=(np.einsum('i,ij,ik->jk',vol,S,S)+np.einsum('i,ilj,ilk->jk',vol,tri,tri))/20
 return float(sum(vol)),C,Q
def ring_angles(v,f,zlev):
 tri=v[f];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-99)
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1);fi=np.tile(np.arange(len(f)),3);k=np.lexsort(e.T[::-1]);e=e[k];fi=fi[k];i=np.where(np.all(e[:-1]==e[1:],axis=1))[0]
 d=np.rad2deg(np.arccos(np.clip(np.sum(n[fi[i]]*n[fi[i+1]],axis=1),-1,1)))
 return [float(d[np.all(np.isclose(v[e[i],2],z,rtol=0,atol=1e-10),axis=1)].max(initial=0)) for z in zlev]
def cross(v,f,z):
 t=v[f]; t=t[(t[:,:,2].min(1)<z)&(t[:,:,2].max(1)>z)];n=len(t);P=np.zeros((n,2,2));A=np.zeros(n,int)
 for i,j in ((0,1),(1,2),(2,0)):
  s=(t[:,i,2]<z)!=(t[:,j,2]<z);a=t[s,i];b=t[s,j];P[s,A[s]]=(a+(b-a)*((z-a[:,2])/(b[:,2]-a[:,2]))[:,None])[:,:2];A[s]+=1
 return P
def inside(pts,poly):
 x,y=pts.T;a,b=poly[:,0],poly[:,1];dy=b[:,1]-a[:,1]
 active=(a[:,1]>y[:,None])!=(b[:,1]>y[:,None]);tx=a[:,0]+(y[:,None]-a[:,1])*(b[:,0]-a[:,0])/np.where(dy!=0,dy,1)
 parity=(np.sum(active&(tx>x[:,None]),axis=1)%2)==1
 d=b-a;v=pts[:,None]-a;t=np.clip(np.sum(v*d,axis=2)/np.maximum(np.sum(d*d,axis=1),1e-99),0,1)
 distance=np.linalg.norm(v-t[:,:,None]*d,axis=2).min(axis=1)
 return parity|(distance<1e-6)
def finish(name='crosscheck.json'):
 tally=collections.Counter(r['result'] for r in R)
 (P/name).write_text(json.dumps(dict(fixed_parent=BASE,scope='independent design evidence, not game/actual world adoption',summary=dict(tally),results=R),ensure_ascii=False,indent=2)+'\n');print(tally)
if '--baseline' in __import__('sys').argv:finish('baseline.json');raise SystemExit
# W136 root boundary diagnostic: independently rebuild annual precip multipliers from fixed W109 source
R0=ROOT/'w136-root'
if (R0/'calibration-proxy-results.json').exists():
 j=read(R0/'calibration-proxy-results.json')
 for p,h in j['sources'].items():ck('root calibration source '+p,sha(ROOT/p)==h)
 a=np.load(ROOT/'w121-recovered/ecology-source/territorial-allocation-candidate.npz');L=np.fromfile(ROOT/'w121-recovered/terrain-base/Hstrict-land.bin','u1').reshape(1500,3000).astype(bool);own=a['territorial_index_candidate'].copy();own[(a['allocation_status']==6)&L]=0
 x=np.load(ROOT/'w134-hydro/source/seasonal-water.npz')
 u=np.divide(x['land_P'].sum(0),x['land_fraction'],out=np.zeros((300,600)),where=x['land_fraction']>0)
 u=np.repeat(np.repeat(u,5,axis=0),5,axis=1)
 refs={int(r['country_id'][1:])+32:float(r['FAO_2008_reference_long_term_annual_P_mm']) for r in rows(ROOT/'w135-hydro/five-country-reference-depths.csv')}
 mask=np.isin(own,np.arange(175,180))&L;ck('reference five exact cells',int(mask.sum())==4043)
 ar=j['window'];sl=(slice(ar[0],ar[1]),slice(ar[2],ar[3]));l=L[sl];o=own[sl];u=u[sl];m=mask[sl];log=np.zeros(u.shape)
 for k,v in refs.items():
  c=(o==k)&l;log[c]=np.log(v/np.mean(u[c]))
 from scipy.ndimage import gaussian_filter
 for name,z in [('old_L',np.zeros_like(log)),('national_step',log),('smooth_8_cells',gaussian_filter(log,8,mode='constant')),('smooth_24_cells',gaussian_filter(log,24,mode='constant'))]:
  b=next(r for r in j['boundaries'] if r['scenario']==name);jump=[]
  for ax in (0,1):
   p0=np.take(z,range(z.shape[ax]-1),axis=ax);p1=np.take(z,range(1,z.shape[ax]),axis=ax)
   l0=np.take(l,range(z.shape[ax]-1),axis=ax);l1=np.take(l,range(1,z.shape[ax]),axis=ax)
   o0=np.take(o,range(z.shape[ax]-1),axis=ax);o1=np.take(o,range(1,z.shape[ax]),axis=ax)
   m0=np.take(m,range(z.shape[ax]-1),axis=ax);m1=np.take(m,range(1,z.shape[ax]),axis=ax)
   jump.append(abs(p1-p0)[l0&l1&(o0!=o1)&(m0|m1)])
  jmp=np.concatenate(jump);fac=np.exp(z);out=l&~m
  ck('root '+name+' independent boundaries',len(jmp)==b['shared_border_edges'] and abs(jmp.max()-b['max_factor_log_jump'])<1e-10 and abs(jmp.mean()-b['mean_factor_log_jump'])<1e-10 and np.count_nonzero(out&(abs(fac-1)>.01))==b['outside_five_affected_cells_above_1percent'] and abs((sum((u*fac)[out])/sum(u[out])-1)*100-b['outside_five_P_change_percent'])<1e-8)
  for k,ref in refs.items():
   sel=l&(o==k);rec=next(r for r in j['country'] if r['scenario']==name and r['country']==f'P{k-32}')
   ck('root '+name+' annual target '+str(k),abs(np.mean((u*fac)[sel])-rec['proxy_P_mm'])<1e-9 and rec['actual_capacity'] is None)
 pending('root precipitation multiplier actual climate','synthetic annual multiplier diagnostic, not observations or coupled water.')
for part in ['hydro-check.py','food-check.py','district-check.py']:
 exec((P/part).read_text())
for lane in ['w136-body','w136-reference','w136-hydro','w136-food','w136-district','w136-root']:manifest(lane)
finish('lanes.json')
