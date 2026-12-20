"""Replay the Win64 camera frames from final skin and full skinning transforms."""
import numpy as np, sys, csv, hashlib, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from enclosure import parts,hand_bones,posed,test
from inspect_mesh import overlap
from live import topology,inside_block

def matrices(actor,fk,m,options):
 names=[n for n,_,_ in m['bones']]
 rest=np.array([v for n,p,v in m['bones']])*1000
 for k,weight in options.items():
  for b,v in m['segments'].get(k,{}).items():rest[names.index(b)]+=np.array(v)*1000*weight
 def xyz(j):return rest[j]@fk[j,:3]+fk[j,3]*1000
 peaks=[]
 angles=[]
 for side in 'LR':
  for i in range(5):
   chain=['Hand'+side]+[b+str(i)+side for b in (['Digit','Mcp','Tip'] if not i else ['Digit','Tip','Dip'])]
   row=[]
   for c,d in zip(chain,chain[1:]):
    j=names.index(c);k=names.index(d)
    assert m['bones'][k][1]==c
    peaks.append(abs(np.linalg.norm(xyz(j)-xyz(k))-np.linalg.norm(rest[j]-rest[k])))
    row.append(np.degrees(np.arccos(np.clip((np.trace(fk[k,:3]@fk[j,:3].T)-1)*.5,-1.,1.))))
   angles.append(row)
 for n,v in actor['pivots'].items():
  assert np.linalg.norm(xyz(names.index(n))-np.array(v)*1000)<.005
 bends=[]
 def bend(u,v):
  return np.degrees(np.arctan2(np.linalg.norm(np.cross(u,v)),u@v))
 for side in 'LR':
  ids=[names.index(k+'0'+side) for k in ['Digit','Mcp','Tip']]
  before=rest[ids]
  final=np.array([xyz(k) for k in ids])
  bends.extend([bend(*np.diff(points,axis=0)) for points in [before,final]])
 return max(peaks),np.array(angles),bends
def run(stage,folder,out):
 thumb='--thumb' in sys.argv
 archive=None if folder.is_dir() else np.load(folder)
 log=folder/'run.jsonl' if archive is None else folder.parent/'digits-run.jsonl'
 retained={}
 def get(row,ext):
  h=row[ext+'_sha256']
  v=(folder/f"{row['n']:04d}.{ext}").read_bytes() if archive is None else archive[h].tobytes()
  assert hashlib.sha256(v).hexdigest()==h
  if '--pack' in sys.argv:retained[h]=np.frombuffer(v,'u1')
  return v
 info=dict(topology(stage))
 meshes={s:parts(stage/(s+'.bin')) for s in 'MF'}
 bones={s:hand_bones(m,l[2]) for s,(m,l) in meshes.items()}
 cache={}
 with out.open('w',newline='') as file:
  w=csv.writer(file)
  w.writerow('frame stage actor skin_pairs bone_skin bone_bone hit_skin hit_bone length_error_mm readout_error_deg surface internal'.split()+('L_rest L_bend R_rest R_bend bend_error'.split() if thumb else [])+[side+str(i)+'_'+str(j) for side in 'LR' for i in range(5) for j in range(3)])
  for row in map(json.loads,log.read_bytes().splitlines()):
   if row['event']!='frame':continue
   coord=get(row,'surface')
   transforms=get(row,'fk')
   off=cur=0
   for i,a in enumerate(row['models']):
    if not a['visible']:continue
    sex=a['sex'];tag=sex+str(a['lod'])
    inputs=row['config']['models'][i]
    m,l=meshes[sex]
    ids,mask,groups=info[tag]
    assert len(ids)==a['distal'] and len(m['bones'])==a['bones']
    pos=np.frombuffer(coord,'<f',count=3*len(ids),offset=off).reshape(-1,3).astype(float)*1000
    off+=12*len(ids)
    fk=np.frombuffer(transforms,'<f',count=12*a['bones'],offset=cur).reshape(-1,4,3).astype(float)
    cur+=48*a['bones']
    delta,angles,bends=matrices(a,fk,m,inputs)
    mismatch=np.max(np.abs(angles[:5]-np.array(row['angles'][i])))
    v,tr,fields,seg,names=bones[sex]
    bind=v.copy()
    for k,weight in inputs.items():
     if k in fields:bind+=fields[k]*weight
    b=posed(bind,fk,seg)
    key=(tag,row['surface_sha256'],row['fk_sha256'])
    if key not in cache:
     pairs=overlap(pos,groups[1].tolist())
     cache[key]=(len(pairs),*test(pos,groups[1].tolist(),b,tr.tolist(),seg,names))
    count,s,t,surface,internal=cache[key]
    target=np.array(row['piece'])*1000
    hits=[inside_block(verts-target,faces) if row['grip'] else 0 for verts,faces in [(pos,groups[1]),(b,tr)]]
    extra=[*np.round(bends,5),round(abs(row['thumb_bend'][i]-bends[1]),6)] if thumb else []
    w.writerow([row['n'],row['stage'],tag,count,s,t,*hits,round(delta,5),round(mismatch,4),surface,internal,*extra,*angles.ravel().round(3)])
   assert cur==len(transforms) and off==len(coord)
 if retained:np.savez_compressed(out.parent/'hands.npz',**retained)
 print('distinct actor surfaces and poses',len(cache))
if __name__=='__main__':run(*map(Path,sys.argv[-3:]))
