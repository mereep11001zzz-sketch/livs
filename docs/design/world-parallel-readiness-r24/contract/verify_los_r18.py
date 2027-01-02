#!/usr/bin/env python3
"""Independent geometric visibility oracle; raw grids, not planner internal state."""
import numpy as np
import pathlib,json,hashlib,sys
P=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P/'evidence/A-alt78'
src=P/'input/A-alt78-fixture.tsv'
lines=src.read_text().splitlines()
origin=list(map(int,lines[1].split()[3:]));worldroom=list(map(int,lines[2].split()[1:]))
room=(worldroom[0]-origin[0],worldroom[1]-origin[2],worldroom[2]-origin[0],worldroom[3]-origin[2])
solids=[]
for line in lines[4:]:
 t=line.split()
 if t[0]=='PART' and t[-1]=='SOLID':
  lo=np.array(list(map(float,t[2:5])));hi=np.array(list(map(float,t[5:8])));lo[0]+=5000;hi[0]+=5000;solids.append((lo,hi))
meta=json.loads((root/'grids/meta.json').read_text())
W,D=meta['width'],meta['depth'];ox,oz=meta['origin_x'],meta['origin_z']
# x/y/z rows; eye is the legacy sphere proxy, not an anatomic eye.
X,Z=np.meshgrid(ox+50*np.arange(W),oz+50*np.arange(D))
allxyz=np.column_stack((X.ravel(),np.full(W*D,700.),Z.ravel()))
def slab(a,b,lo,hi):
 # Independent vectorized segment entrance/exit using axis intervals.
 d=b-a;valid=np.ones(len(b),bool);t0=np.zeros(len(b));t1=np.ones(len(b))
 for j in range(3):
  nz=np.abs(d[:,j])>=1e-12;aa=np.broadcast_to(a[:,j] if a.ndim==2 else a[j],(len(b),))
  valid&=nz|((aa>=lo[j])&(aa<=hi[j]))
  q=np.zeros(len(b));r=np.zeros(len(b));q[nz]=(lo[j]-aa[nz])/d[nz,j];r[nz]=(hi[j]-aa[nz])/d[nz,j]
  t0[nz]=np.maximum(t0[nz],np.minimum(q[nz],r[nz]));t1[nz]=np.minimum(t1[nz],np.maximum(q[nz],r[nz]))
 return t0,t1,valid&(t0<=t1)
def local_door(p,ang,n):
 p=np.asarray(p);c=np.cos(np.deg2rad(ang));s=np.sin(np.deg2rad(ang));d=p[...,0]-3000*n
 return np.stack((c*d-s*p[...,2],p[...,1],s*d+c*p[...,2]),axis=-1)
def rotate_inverse(p,q):
 q=np.asarray(q);v=-q[:3];w=q[3];t=2*np.cross(v,p);return p+w*t+np.cross(v,t)
def local_body(p,h):
 h=np.array(h);return rotate_inverse(p-h[:3],h[3:])
def body_box(i):
 return (np.array([-150,-700,-150]),np.array([150,700,150])) if i==2 else (np.array([-250,-400,-250]),np.array([250,400,250]))
def box_dist2(p,lo,hi):
 q=np.maximum(np.maximum(lo-p,p-hi),0.);return np.sum(q*q,axis=-1)
def grid_for(row,prev):
 route=row['route'];x,y,z=route['eye'];fx,fz=route['heading'];a=np.array([x,y,z])
 mask=(np.hypot(allxyz[:,0]-x,allxyz[:,2]-z)<=1200)&((allxyz[:,0]-x)*fx+(allxyz[:,2]-z)*fz>=0)
 idx=np.flatnonzero(mask);b=allxyz[idx];dist=np.hypot(b[:,0]-x,b[:,2]-z);lim=np.maximum(0.,1.-25./np.maximum(dist,1e-12))
 # room union segment coverage via independently sorted valid intervals
 old=slab(a,b,[-1500,-100000,-2000],[5000,100000,2500]);new=slab(a,b,[5000,-100000,room[1]],[5000+room[2],100000,room[3]])
 covered=np.full(len(b),-1.);covered=np.where(old[2]&(old[0]<=1e-12),old[1],covered);covered=np.where(new[2]&(new[0]<=1e-12),np.maximum(covered,new[1]),covered)
 covered=np.where(old[2]&(old[0]<=covered+1e-12),np.maximum(covered,old[1]),covered);covered=np.where(new[2]&(new[0]<=covered+1e-12),np.maximum(covered,new[1]),covered)
 visible=covered>=lim-1e-12
 def hide(aa,bb,lo,hi):
  t=slab(aa,bb,lo,hi);return t[2]&(t[0]<lim-1e-12)
 for n,k in enumerate(('A','B')):
  visible&=~hide(local_door(a,prev[k]['angle'],n),local_door(b,prev[k]['angle'],n),[0,0,-20],[950,2050,20])
 for lo,hi in solids:
  if lo[1]<=700<=hi[1]:visible&=~hide(a,b,lo,hi)
 for i,body in enumerate(prev['bodies']):
  if i==2:continue
  lo,hi=body_box(i);visible&=~hide(local_body(a,body['pose']),local_body(b,body['pose']),lo,hi)
 visible|=dist<=1e-9
 occ=np.full(W*D,2,np.uint8);idx=idx[visible];p=b[visible];rad=175.1
 xx,zz=p[:,0],p[:,2]
 block=(xx-rad<-1500)|(xx+rad>5000+room[2])|((xx-rad<5000)&((zz-rad<-2000)|(zz+rad>2500)))|((xx+rad>5000)&((zz-rad<room[1])|(zz+rad>room[3])))
 for n,k in enumerate(('A','B')):block|=box_dist2(local_door(p,prev[k]['angle'],n),np.array([0,0,-20]),np.array([950,2050,20]))<=(rad+1e-8)**2
 for lo,hi in solids:block|=box_dist2(p,lo,hi)<=(rad+1e-8)**2
 for i,body in enumerate(prev['bodies']):
  if i==2:continue
  q=local_body(p,body['pose'])
  if i==2:block|=(q[:,0]**2+np.maximum(np.abs(q[:,1])-550.,0.)**2+q[:,2]**2)<=(rad+150+1e-8)**2
  else:
   lo,hi=body_box(i);block|=box_dist2(q,lo,hi)<=(rad+1e-8)**2
 occ[idx]=block.astype(np.uint8);occ[(int(round(z/50))*50-oz)//50*W+(int(round(x/50))*50-ox)//50]=0
 return occ, int(np.count_nonzero(mask)-len(idx))
rows=[json.loads(x) for x in (root/'trace.jsonl').read_text().splitlines()]
prev=None;heading=(1,0);checked=[];mism=[];leaks=0;obs_mismatch=0
for row in rows:
 a=row['route']
 if a and a['decision']:
  assert prev is not None
  if a['eye']!=prev['bodies'][2]['pose'][:3] or tuple(a['heading'])!=heading:obs_mismatch+=1
  expect,occluded=grid_for(row,prev);p=root/'grids'/(a['grid_hash']+'.bin');data=p.read_bytes();got=np.frombuffer(data,dtype=np.uint8)
  leakage=int(np.count_nonzero((expect==2)&(got!=2)));bad=int(np.count_nonzero(got!=expect));leaks+=leakage
  if bad or hashlib.sha256(data).hexdigest()!=a['grid_hash'] or int(np.count_nonzero(got!=2))!=a['known'] or int(np.count_nonzero(got==2))!=a['unknown']:
   mism.append({'tick':row['tick'],'bad_cells':bad,'leaks':leakage})
  checked.append({'tick':row['tick'],'known':int(np.count_nonzero(got!=2)),'unknown':int(np.count_nonzero(got==2)),'occluded':occluded,'sha256':a['grid_hash']})
  if a['direction']!=[0,0]:heading=tuple(a['direction'])
  elif a['decision'] and a['direction']==[0,0]:heading=(-heading[1],heading[0])
 if row['action']=='look':heading=tuple(row['facing_after'])
 prev=row
out={'PASS':len(checked)-len(mism),'FAIL':len(mism)+obs_mismatch,'observations':len(checked),'unknown_truth_leak_cells':leaks,'observer_heading_mismatch':obs_mismatch,'mismatches':mism,'rows':checked}
(P/'evidence'/('los-'+root.name+'.json')).write_text(json.dumps(out,indent=2)+'\n')
print(out['PASS'],out['FAIL'],out['unknown_truth_leak_cells'])
sys.exit(bool(out['FAIL'] or leaks))
