"""Independently integrate oriented triangle cuts on captured Win64 coordinates."""
from pathlib import Path
import bpy,csv,json,numpy as np,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intersections import load,topo

def area(pos,faces,h,z,f,skin=False):
 axis=z-h
 origin=h+axis*f
 axis/=np.linalg.norm(axis)
 d=(pos-origin)@axis
 u=faces.ravel()
 v=faces[:,[1,2,0]].ravel()
 hits=np.flatnonzero((d[u]<0)!=(d[v]<0))
 i,j=u[hits],v[hits]
 dots=pos[i]+(pos[j]-pos[i])*(d[i]/(d[i]-d[j]))[:,None]-origin
 # One entry and one exit per oriented triangle. No display polygons.
 left=dots[d[i]<0]
 right=dots[d[i]>=0]
 term=np.cross(left,right)@axis
 if skin:
  # Separate disconnected limbs by connected component of intersected edges.
  keys=(np.minimum(i,j).astype(np.int64)<<32)+np.maximum(i,j)
  edge=keys[d[i]<0]
  end=keys[d[i]>=0]
  links={a:(b,k) for k,(a,b) in enumerate(zip(edge,end))}
  assert len(links)==len(edge)
  a=edge[np.argmin(np.linalg.norm(left,axis=1))]
  chain=[]
  while a in links:
   a,k=links.pop(a)
   chain.append(k)
  assert a==edge[chain[0]]
  term=term[chain]
 return abs(term.sum())*5000

folder,out=map(Path,sys.argv[sys.argv.index('--')+1:])
events={q['n']:q for q in map(json.loads,(folder/'run.jsonl').read_bytes().splitlines()) if 'section' in q}
models=list(map(json.loads,(folder/'models.jsonl').read_bytes().splitlines()))
bases={}
with out.open('w',newline='') as f:
 log=csv.writer(f)
 log.writerow('frame,rig,side,station,part,screen_cm2,integral_cm2,abs_error_cm2,skin_changed,skin_peak_mm,outside_thigh'.split(','))
 for row in models:
  if row['step'] not in events:continue
  data=events[row['step']]['section']
  s,lod=row['rig']
  ref,ps=load(folder,row['stem'])
  ts=topo(folder,row['rig'])
  ref=ref.astype(float)
  ps=[p.astype(float) for p in ps]
  side=data['side'];index=0 if side=='L' else 1
  h,z,w=ref.reshape(2,3,3)[index]
  arm=bpy.data.objects['Drive.'+s]
  muscle=json.loads(arm['thigh'])
  bones=json.loads(arm['knee'])
  blocks=[(1,bones['Structure']),(2,muscle['Muscle']),(3,muscle['Support'])]
  values={'Skin':area(ps[0],ts[0],h,z,data['fraction'],True)}
  for k,paths in blocks:
   # P2.47 captures the entire skeleton, including the pelvic girdle.
   start=0 if k==1 and len(ps[k])==len(bpy.data.objects['Structure'+s].data.vertices) else paths[0][2]
   for part,leg,lo,hi in paths:
    if side!=leg or (k==1 and part!='Femur'):continue
    tri=ts[k]
    region=tri[(tri[:,0]>=lo-start)&(tri[:,0]<hi-start)]
    values['Support' if k==3 else part]=area(ps[k],region,h,z,data['fraction'])
  tag=row['rig']
  if row['profile'].endswith('-base'):bases[tag]=ps[0]
  change=np.linalg.norm(ps[0]-bases[tag],axis=1)*1000.
  mask=np.zeros(len(change),bool)
  for hip,knee,_ in ref.reshape(2,3,3):
   v=knee-hip
   p=bases[tag]-hip
   t=(p@v)/(v@v)
   mask|=(t>.164)&(t<.874)&(np.linalg.norm(p-t[:,None]*v,axis=1)<.127)
  for key,x in values.items():
   y=data['areas_cm2']['MF'.index(s)][key]
   log.writerow([row['step'],tag,side,data['fraction'],key,round(y,6),round(x,6),round(abs(x-y),6),int((change>.001).sum()),round(change.max(),5),int(((change>.001)&~mask).sum())])
