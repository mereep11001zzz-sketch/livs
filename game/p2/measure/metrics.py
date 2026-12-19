"""Independent rest measurements on actual skinned geometry emitted by Godot."""
import sys,json,csv,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
def cut(v,t,origin,axis,r=72):
 axis=axis/np.linalg.norm(axis)
 p=v-origin
 q=p@axis
 test=q[t]>0
 a=t[np.any(test,axis=1)&~np.all(test,axis=1)]
 x=a.ravel()
 y=np.roll(a,1,axis=1).ravel()
 k=(q[x]>0)!=(q[y]>0)
 x=x[k];y=y[k]
 hits=p[x]+(p[y]-p[x])*(q[x]/(q[x]-q[y]))[:,None]
 lines=hits.reshape(-1,2,3)
 lines=lines[np.linalg.norm(lines,axis=2).max(axis=1)<r]
 points,n=np.unique(np.round(lines.reshape(-1,3),3),axis=0,return_counts=True)
 return np.linalg.norm(lines[:,1]-lines[:,0],axis=1).sum(),len(lines),sum(n%2)
def summary(v,t,points):
 p={k:np.array(v)*1000 for k,v in points.items()}
 def dist(i,j):return np.linalg.norm(p[i]-p[j])
 def length(arm,last):return dist(arm+'L',last+'L')
 def girth(root,child,away):
  axis=p[root]-p[child]
  return cut(v,t,p[child]+axis/np.linalg.norm(axis)*away,axis)
 w=girth('ForeL','HandL',17.)
 a=girth('ShinL','FootL',20.)
 top=v[:,1].max()
 levels=np.array([p[n][1] for n in ['FootL','ShinL','ThighL','Spine','Ribs','Neck','Head']]+[top])
 values=[top,v[:,1].min(),*np.diff(levels),length('Arm','Fore'),length('Fore','Hand'),dist('ArmL','ArmR'),dist('ThighL','ThighR'),w[0],a[0],w[2]+a[2]]
 for low,hi in [(p['ThighL'][1]+5,p['ThighL'][1]+62),(p['Head'][1]+10,top)]:
  section=v[(v[:,1]>=low)&(v[:,1]<=hi)&(abs(v[:,0])<190)]
  values.extend([np.ptp(section[:,0]),np.ptp(section[:,2])])
 return [round(float(a),5) for a in values]
def intersections(v,t):
 faces=t.tolist()
 tree=BVHTree.FromPolygons(v.tolist(),faces,all_triangles=True)
 pairs=[(i,j) for i,j in tree.overlap(tree) if i<j and set(faces[i]).isdisjoint(faces[j])]
 first='-' if not pairs else ' '.join(str(round(float(x),1)) for x in v[t[pairs[0][0]]].mean(0))
 return len(pairs),first
if __name__=='__main__':
 stage,folder,output=map(Path,sys.argv[-3:])
 records=list(map(json.loads,(folder/'sample.jsonl').read_bytes().splitlines()))
 with output.open('w',newline='') as f:
  out=csv.writer(f)
  out.writerow('model lod name height floor shin femur pelvis trunk thorax neck head upper fore shoulders hips wrist_c ankle_c open pelvis_x pelvis_z head_x head_z hand_drift toe_drift pairs first_xyz matrix_mm gap_mm patch_mm2 hit unheld slack_mm wrist_error'.split())
  for tag in dict.fromkeys(x['model'] for x in records):
   meta,layers=parts(stage/(tag+'.bin'))
   orig={}
   with (folder/(tag+'.raw')).open('rb') as raw:
    for row in records:
     if row['model']!=tag:continue
     lod=row['lod'];name=row['name']
     base,t,_,ids,w=layers[lod]
     v=np.frombuffer(raw.read(12*len(base)),'<f').reshape(-1,3).astype(float)*1000.
     if name=='base':orig[lod]=v
     diff=np.linalg.norm(v-orig[lod],axis=1)
     tips=[i for i,(key,_,_) in enumerate(meta['bones']) if key.startswith("Tip")]
     hand=diff[np.isin(ids[:,0],tips)].max()
     toes=diff[(base[:,1]<32)&(base[:,2]>70)].max()
     out.writerow([tag,lod,name,*summary(v,t,row['points']),round(hand,5),round(toes,5),*intersections(v,t),round(row['bind_error']*1000,6),round(row['gap'],5),round(row['area'],5),row['hit'],int(row['unheld']),round(row['reach_mm'],4),round(row['wrist_mm'],5)])
    assert not raw.read(1)
   f.flush()
   print(tag,len(records))
