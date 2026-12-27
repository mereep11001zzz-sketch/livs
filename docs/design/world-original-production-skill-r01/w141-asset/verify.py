from pathlib import Path
import json,sys
import numpy as np
import r1
from r1 import C,require,err,points,read_accessor,load
G=json.loads(Path(__file__).with_name('contract.json').read_text())
def signed_matrix(n):
 if 'matrix' in n:
  M=np.array(n['matrix'],float).reshape(4,4,order='F');require(not any(k in n for k in ('translation','rotation','scale')),'mixed matrix/TRS')
 else:
  s=np.array(n.get('scale',[1,1,1]),float);require(s.shape==(3,) and np.all(np.isfinite(s)) and np.all(abs(s)>1e-6),'invalid scale')
  pos=dict(n);pos['scale']=abs(s).tolist();M=r1.matrix(pos);M[:3,:3]=M[:3,:3]@np.diag(np.sign(s))
 require(M.shape==(4,4) and np.all(np.isfinite(M)) and err(M[3],np.array([0,0,0,1]))<1e-8 and abs(np.linalg.det(M[:3,:3]))>G['det_min_abs'],'invalid matrix')
 return M
def verify(path,truth_path):
 j,bins=load(path);truth=json.loads(Path(truth_path).read_text());tn=truth['nodes'];require(truth['unit']=='m','truth unit')
 nodes=j['nodes'];ids=[n.get('extras',{}).get('assetId') for n in nodes];require(len(ids)==len(set(ids)) and set(ids)==set(tn),'IDs')
 seen={}; records={}; stats=dict(local=0,world=0,matrix=0,normal=0,material=0,orientation=1);nt=0
 def visit(i,parent,W):
  nonlocal nt
  require(type(i)==int and 0<=i<len(nodes) and i not in seen,'node tree')
  n=nodes[i];id=ids[i];t=tn[id];ex=n['extras'];require(ex['unit']=='m' and type(ex['mirrorIntent'])==int and ex['mirrorIntent'] in (0,1) and ex['mirrorIntent']==t['mirrorIntent'],'metadata/mirror authorization')
  require(parent==t['parent'],'parent')
  M=signed_matrix(n);dlocal=np.linalg.det(M[:3,:3]);require(dlocal>0 or ex['mirrorIntent']==1,'accidental reflection')
  W=W@M;dw=np.linalg.det(W[:3,:3]);target=C@np.array(t['world'])@C.T;loc=C@np.array(t['local'])@C.T
  stats['matrix']=max(stats['matrix'],err(W,target),err(M,loc));require(stats['matrix']<=G['matrix'],'matrix axis/scale mismatch')
  seen[i]=W;records[id]={'local_det':float(dlocal),'global_det':float(dw),'front_winding':'CCW' if dw>0 else 'CW','position':W[:3,3].tolist()}
  expected=t.get('triangles',[])
  require(bool(expected)==('mesh' in n),'mesh presence')
  rem=list(expected)
  if expected:
   mi=n['mesh'];require(type(mi)==int and 0<=mi<len(j['meshes']),'mesh index')
   for p in j['meshes'][mi]['primitives']:
    require(p.get('mode',4)==4,'primitive mode'); idx=read_accessor(j,bins,p['indices']);require(idx.dtype.kind=='u' and idx.shape[1]==1 and len(idx)%3==0,'index type/count')
    at=p['attributes'];require(set(at)=={'POSITION','NORMAL'},'attributes')
    xyz=read_accessor(j,bins,at['POSITION']);norm=read_accessor(j,bins,at['NORMAL']);require(xyz.shape==norm.shape and xyz.shape[1]==3 and xyz.dtype==np.float32 and norm.dtype==np.float32 and idx.max()<len(xyz),'bounds/dtype')
    require(np.max(abs(np.linalg.norm(norm,axis=1)-1))<1e-5,'unit normals')
    matid=p['material'];require(type(matid)==int and 0<=matid<len(j['materials']),'material index');mat=j['materials'][matid];mt=t['material'];require(mat['name']==mt['name'],'material ID')
    for k in ('baseColorFactor','metallicFactor','roughnessFactor'):
     default=[1,1,1,1] if k=='baseColorFactor' else 1
     e=err(np.asarray(mat['pbrMetallicRoughness'].get(k,default)),np.asarray(mt[k]));stats['material']=max(stats['material'],e);require(e<=G['material'],'material value')
    for ii in idx.reshape(-1,3):
     v=xyz[ii];nv=norm[ii];best=None
     for k,e in enumerate(rem):
      x=points(np.array(e['xyz']),C)
      for shift in range(3):
       residual=err(v,np.roll(x,shift,axis=0))
       if best is None or residual<best[0]:best=(residual,k,shift)
     require(best is not None and best[0]<=G['position_local_m'],'oriented triangle geometry')
     e0,k,shift=best;ref=rem.pop(k);targetworld=points(np.roll(points(np.array(ref['xyz']),C),shift,axis=0),target);w=points(v,W);we=err(w,targetworld);require(we<=G['position_world_m'],'world position')
     nr=np.array(ref['normal'])@C[:3,:3].T;ne=err(nv,nr);require(ne<=G['normal'],'corner normal')
     corrected=np.cross(w[1]-w[0],w[2]-w[0])*np.sign(dw);corrected/=np.linalg.norm(corrected)
     nw=nv@np.linalg.inv(W[:3,:3]);nw/=np.linalg.norm(nw,axis=1)[:,None];dot=float(np.min(nw@corrected));require(dot>=G['normal_orientation_min_dot'],'world determinant winding vs transformed normal')
     stats['local']=max(stats['local'],e0);stats['world']=max(stats['world'],we);stats['normal']=max(stats['normal'],ne);stats['orientation']=min(stats['orientation'],dot);nt+=1
  require(not rem,'missing triangles')
  for child in n.get('children',[]):visit(child,id,W)
 for i in j['scenes'][j.get('scene',0)]['nodes']:visit(i,None,np.eye(4))
 require(len(seen)==len(nodes),'unreachable node')
 if truth['case']=='FX01':
  for branch,expected in [('A',[.95,1,0]),('B',[0,1,-.95])]:
   hinge=np.array(records['FX01-'+branch+'-hinge']['position']);latch=np.array(records['FX01-'+branch+'-latch']['position']);require(err(latch-hinge,np.array(expected))<=G['latch_m'],'hinge latch orientation')
  a,b=[tn['FX01-'+x+'-leaf']['triangles'] for x in 'AB'];require(a==b,'FX01 shape identity')
 return {'pass':True,'case':truth['case'],'triangles':nt,'records':records,'max_errors':stats}
if __name__=='__main__':
 try:print(json.dumps(verify(sys.argv[1],sys.argv[2]),indent=2))
 except (ValueError,KeyError,IndexError,TypeError,OverflowError) as e:print(json.dumps({'pass':False,'reason':str(e)}));sys.exit(1)
