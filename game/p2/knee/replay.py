"""Rebuild knee tissue positions from the saved armature, skin and baked meshes."""
import sys,hashlib,json,csv
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from previous import Knee,tree,internal,sculpt,enclosed

class Trial(Knee):
 def __init__(self,stage,s):
  super().__init__(stage,s)
  self.cache={}
 def anatomy(self,side,opt):
  token=(side,str(opt))
  if token not in self.cache:
   slots=[]
   for kind,i in [('Structure',2),('Muscle',3)]:
    v=sculpt(self.layers[i],opt)
    base,t,sh,ix,w=self.layers[i]
    for n,d,lo,hi in self.meta['knee'][kind]:
     if d!=side:continue
     p=t[(t[:,0]>=lo)&(t[:,0]<hi)]
     mask=abs(base[p,1]-self.bind['Shin'+d][1])<142
     tri=p[mask.all(1)]
     assert len(tri)>0 and tri.min()>=lo and tri.max()<hi
     slots.append((n,v[lo:hi],tri-lo,ix[lo:hi],w[lo:hi]))
   # The distal ring is outside the radial expansion region.
   lo=self.meta['knee']['bellies'][side]+60
   slots.append(('Belly',v[lo:lo+10],None,ix[lo:lo+10],w[lo:lo+10]))
   self.cache[token]=slots
  return self.cache[token]

 def check(self,e,raw):
  lod=int(e['subject'][-1])
  opt=e['options']
  v,m=self.decode(raw,e['count'])
  ids,faces=self.skin[lod]
  assert len(ids)==len(v)
  rest=self.rest(opt)
  tr=np.array(list(m.values()))
  mesh=tree(v,faces)
  overlaps=[(i,j)for i,j in mesh.overlap(mesh)if i<j and not set(faces[i])&set(faces[j])]
  for side,d in zip('LR',[1,-1]):
   model,r,angle=self.local(v,m,side,opt)
   upper=m['Thigh'+side]
   lower=m['Shin'+side]
   cap=m['Patella'+side]
   knee=rest['Shin'+side]
   pivot=knee@upper[:3]+upper[3]
   inv=np.linalg.inv(upper[:3])
   mirror=np.array([d,1,1])
   capR=(cap[:3]@inv)*mirror*mirror[:,None]
   # Compare the entire relative rotation, not the sagittal projection.
   skew=(r-r.T)*.5
   sine=np.linalg.norm(skew)/np.sqrt(2)
   cosine=(np.trace(r)-1.)*.5
   u=np.arctan2(sine,cosine)*.66
   axis=skew/max(sine,1e-12)
   target=np.eye(3)+np.sin(u)*axis+(1.-np.cos(u))*(axis@axis)
   residual=np.linalg.norm(target-capR)
   assert residual<.0001,(e['n'],side,residual)
   pat=rest['Patella'+side]
   center=pat@cap[:3]+cap[3]
   flex=np.arctan2(capR[1,2],capR[1,1])
   rel=(center-pivot)@inv*mirror
   error=np.linalg.norm(pivot-(knee@lower[:3]+lower[3]))
   spec=self.meta['knee']
   tip=pat+np.array([0,-spec['height']*1000,-2])
   tub=knee+np.array(spec['tubercle'])*1000*mirror
   start=tub@lower[:3]+lower[3]
   end=tip@cap[:3]+cap[3]
   length=np.linalg.norm(end-start)
   diff=abs(length-np.linalg.norm(tip-tub))
   bits=[];parts={}
   for n,p,t,ix,w in self.anatomy(side,opt):
    out=np.einsum('ij,ijk->ik',np.column_stack([p,np.ones(len(p))]),(tr[ix]*w[:,:,None,None]).sum(1))
    if t is not None:bits.append((n,out,t))
    parts[n]=out
   lig=parts['Ligament'];quad=parts['QuadricepsTendon']
   attach=max(np.linalg.norm(quad[-1]-parts['Belly'].mean(0)),np.linalg.norm(lig[-2]-start),np.linalg.norm(lig[-1]-end),np.linalg.norm(quad[-2]-parts['Cap'][-1]))
   ob,labels,pairs=internal(bits)
   hits=[labels[i]for i,j in ob.overlap(mesh)]
   depth=min(mesh.find_nearest(x)[3]for x in parts['Cap'])
   inside=enclosed(tree(model,faces),rel)
   # Whole bilateral window; count each pair on the side of its first face.
   count=sum((self.layers[lod][0][ids[faces[i,0]],0]>0)==(d>0) for i,j in overlaps)
   issues=set(hits+['+'.join(pair)for pair in pairs])
   if not inside:issues.add('outside')
   if count:issues.add('fold')
   yield [e['n'],e['subject'],side,e['stage'],*np.round([np.degrees(angle),np.degrees(flex),*rel,error,length,diff,attach,depth],5),round(residual,9),int(inside),len(pairs),len(hits),count,' '.join(sorted(issues))]

HEADER='n subject side stage knee_deg cap_deg lateral up forward joint_error tether_mm tether_error attachment_mm cap_vertex_gap rotation_error inside internal skin fold issue'.split()
def probe(stage,folder,dest):
 bodies={s:Trial(stage,s)for s in 'MF'}
 with dest.open('w',newline='') as f:
  rows=csv.writer(f);rows.writerow(HEADER)
  for e in map(json.loads,(folder/'steps.jsonl').read_bytes().splitlines()):
   raw=(folder/('%04d.bin'%e['n'])).read_bytes()
   rows.writerows(bodies[e['subject'][0]].check(e,raw))
def package(run,out):
 payload={}
 for event in map(json.loads,(run/'run.jsonl').read_bytes().splitlines()):
  if event['event']!='frame':continue
  data=(run/('%04d.surface'%event['n'])).read_bytes()
  key=hashlib.sha256(data).hexdigest()
  assert key==event['surface_sha256']
  payload[key]=np.frombuffer(data,'u1')
 np.savez_compressed(out,**payload)

def live(stage,log,archive,dest):
 bodies={s:Trial(stage,s)for s in 'MF'}
 seen={}
 with np.load(archive,allow_pickle=False) as ar,dest.open('w',newline='')as f:
  rows=csv.writer(f);rows.writerow(HEADER)
  for event in map(json.loads,log.read_bytes().splitlines()):
   if event['event']!='frame':continue
   key=event['surface_sha256']
   buf=ar[key].tobytes()
   assert hashlib.sha256(buf).hexdigest()==key
   for e in event['knees']:
    assert e['n']==event['n'] and e['stage']==event['stage']
    size=(e['count']+4*e['bodies'])*12
    raw,buf=buf[:size],buf[size:]
    token=(key,e['subject'],str(e['options']))
    if token not in seen:seen[token]=list(bodies[e['subject'][0]].check(e,raw))
    for row in seen[token]:
     a,b,c=e['left' if row[2]=='L' else 'right']
     assert abs(row[4]-a)<.001 and abs(row[5]-b)<.001 and abs(row[10]-c)<.001,(e['n'],row,[a,b,c])
     rows.writerow([e['n'],*row[1:3],e['stage'],*row[4:]])
   assert not buf
 print(len(seen),'distinct poses')
if __name__=='__main__':
 args=list(map(Path,sys.argv[sys.argv.index('--')+1:]))
 {2:package,3:probe,4:live}[len(args)](*args)
